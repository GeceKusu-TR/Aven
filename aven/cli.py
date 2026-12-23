"""Terminal application for Aven 10.0."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Callable
import re
import webbrowser

from .answer import (
    compose_research_answer,
    compose_research_comparison,
    compose_research_paragraph,
)
from .android_tools import AndroidTools
from .audio_tools import AudioTools
from .commands import Command, parse_command
from .dialogue import DialogueEngine
from .device_profile import DeviceProfile, DeviceProfileStore
from .developer_mode import DeveloperWorkspace, DeveloperWorkspaceError
from .doctor import Doctor
from .guardrails import ContentAction, ContentGuard
from .incremental_learning import IncrementalLearner
from .link_identity import load_or_create
from .local_files import LocalFileIndex
from .local_generation import LocalGenerationResult, LocalSentenceEngine
from .memory import MemoryStore
from .module_contract import ModuleRouter
from .netops import NetOpsEngine
from .plugins import PluginError, PluginRegistry
from .profile import (
    PersonalResponseEngine,
    ProfileStore,
    UserProfile,
    normalize_trigger,
)
from .remote_profile import RemoteProfileState, RemoteProfileStore
from .reminders import parse_reminder
from .rebuild_mode import RebuildModeStore, file_safety_label
from .router import RouteKind, route_message
from .session import SessionState, Turn
from .settings import SettingsMenu, UpdateFunction
from .sources import NetworkError, WebSearchSource, normalize_text
from .tasks import TaskRunner


class AvenApp:
    def __init__(
        self,
        *,
        source: Any | None = None,
        memory: MemoryStore | None = None,
        memory_path: Path | None = None,
        profile: UserProfile | None = None,
        profile_path: Path | None = None,
        session: SessionState | None = None,
        open_url: Callable[[str], object] | None = None,
        task_runner: TaskRunner | None = None,
        settings_input: Callable[[str], str] | None = None,
        settings_output: Callable[[str], object] | None = None,
        update_runner: UpdateFunction | None = None,
        android_tools: AndroidTools | None = None,
        audio_tools: AudioTools | None = None,
        guard: ContentGuard | None = None,
        netops_engine: NetOpsEngine | None = None,
        file_index: LocalFileIndex | None = None,
        doctor: Doctor | None = None,
        plugin_registry: PluginRegistry | None = None,
        module_router: ModuleRouter | None = None,
        local_generator: LocalSentenceEngine | None = None,
        status_output: Callable[[str], object] | None = None,
        cache_age_seconds: int | None = None,
        device_profile: DeviceProfile | None = None,
        device_profile_path: Path | None = None,
        link_identity_path: Path | None = None,
        remote_profile_path: Path | None = None,
        rebuild_mode_path: Path | None = None,
        developer_workspace_path: Path | None = None,
    ) -> None:
        self.rebuild_mode_store = RebuildModeStore(
            rebuild_mode_path or Path.home() / ".aven" / "mode_state.json"
        )
        self.rebuild_mode_state = self.rebuild_mode_store.load()
        self.remote_profile_store = RemoteProfileStore(
            remote_profile_path or Path.home() / ".aven" / "remote_profile_state.json"
        )
        self.remote_profile_state = self.remote_profile_store.load()
        sync_result = self.remote_profile_store.sync_if_due()
        if sync_result is not None and sync_result.ok:
            self.remote_profile_state = sync_result.state
        self.device_profile_store = DeviceProfileStore(
            device_profile_path or Path.home() / ".aven" / "device_profile.json"
        )
        self.device_profile = device_profile or self.device_profile_store.load_or_create()
        self.link_identity_path = link_identity_path
        self.source = source or WebSearchSource(
            max_results=self.device_profile.search_max_results
        )
        self.memory = memory or MemoryStore(
            memory_path or Path.home() / ".aven" / "memory.db"
        )
        self.profile_store = ProfileStore(
            profile_path or Path.home() / ".aven" / "profile.json"
        )
        self.profile = profile or self.profile_store.load()
        self.developer_workspace = DeveloperWorkspace(developer_workspace_path)
        self.personal = PersonalResponseEngine(self.profile)
        self.dialogue = DialogueEngine(self.personal)
        self.session = session or SessionState()
        self._restore_conversation()
        self.open_url = open_url or webbrowser.open
        self.task_runner = task_runner or TaskRunner()
        self.settings = SettingsMenu(
            input_fn=settings_input or input,
            output_fn=settings_output or print,
            update_runner=update_runner,
            device_profile_store=self.device_profile_store,
        )
        self.android_tools = android_tools or AndroidTools()
        self.audio_tools = audio_tools or AudioTools()
        self.guard = guard or ContentGuard()
        self.netops_engine = netops_engine or NetOpsEngine()
        self.file_index = file_index or LocalFileIndex()
        self.doctor = doctor or Doctor(memory_path=self.memory.path)
        self.plugin_registry = plugin_registry or PluginRegistry(
            Path.home() / ".aven" / "plugins"
        )
        self.module_router = module_router or ModuleRouter()
        self.local_generator = local_generator or LocalSentenceEngine(
            learner=IncrementalLearner(self.memory.path)
        )
        self.last_local_generation: LocalGenerationResult | None = None
        self.status_output = status_output
        self.cache_age_seconds = max(
            0,
            int(
                self.device_profile.cache_age_seconds
                if cache_age_seconds is None
                else cache_age_seconds
            ),
        )
        self.should_exit = False

    @property
    def engine_name(self) -> str:
        """Return the local Rebuild override or the approved GitHub name."""

        if self.rebuild_mode_state.is_rebuild and self.profile.engine_name.strip():
            return self.profile.engine_name.strip()
        return self.remote_profile_state.active.engine_name

    @property
    def assistant_name(self) -> str:
        if self.rebuild_mode_state.is_rebuild and self.profile.assistant_label.strip():
            return self.profile.assistant_label.strip()
        return self.remote_profile_state.active.assistant_label

    @property
    def device_name(self) -> str:
        return self.android_tools.device_name()

    @property
    def user_name(self) -> str:
        return self.profile.name.strip() or "yerel"

    @property
    def mode(self) -> str:
        return self.rebuild_mode_state.mode

    @property
    def mode_label(self) -> str:
        return self.rebuild_mode_state.label

    @property
    def display_assistant_name(self) -> str:
        suffix = " [REBUILD]" if self.rebuild_mode_state.is_rebuild else ""
        return f"{self.assistant_name}{suffix}"

    def enter_rebuild_mode(self, *, confirmed: bool) -> str:
        self.rebuild_mode_state = self.rebuild_mode_store.enter_rebuild(
            confirmed=confirmed
        )
        return (
            "REBUILD MODE etkin. Deneysel değişiklikler yalnızca bu cihazda "
            "kalır; GitHub salt-okunur ve Aven Link kilitli. Yerel geliştirici "
            "alanı hazır."
        )

    def confirm_rebuild_mode(self) -> str:
        """Ask for a simple terminal confirmation before the one-way mode change."""

        if self.rebuild_mode_state.is_rebuild:
            return "REBUILD MODE zaten etkin."
        try:
            answer = self.settings.input_fn(
                "REBUILD MODE açılsın mı? [E/h] (Enter = Evet) > "
            )
        except (EOFError, KeyboardInterrupt):
            return "REBUILD MODE geçişi iptal edildi."
        if answer.strip().casefold() not in {
            "",
            "e",
            "evet",
            "y",
            "yes",
            "ok",
        }:
            return "REBUILD MODE geçişi iptal edildi."
        return self.enter_rebuild_mode(confirmed=True)

    def _apply_remote_profile_state(self, state: RemoteProfileState) -> None:
        self.remote_profile_state = state

    def refresh_remote_profile(self) -> None:
        """Refresh the approved declarative profile without touching runtime policy."""

        result = self.remote_profile_store.sync_if_due()
        if result is not None and result.ok:
            self._apply_remote_profile_state(result.state)

    def _emit_web_status(self) -> None:
        if self.status_output is not None:
            self.status_output("Web'de aranıyor...")

    def _restore_conversation(self) -> None:
        self.sync_shared_session()

    def sync_shared_session(self) -> None:
        """Refresh in-memory context so terminal and localhost share one session."""

        turns = self.memory.recent_conversation(self.session.max_turns)
        self.session.replace_turns(
            [
                Turn(role=turn.role, text=turn.text, created_at=turn.created_at)
                for turn in turns
            ]
        )
        topic, sources = self.memory.load_session_snapshot()
        self.session.last_topic = topic
        self.session.last_sources = sources

    @staticmethod
    def _help_reply() -> str:
        return (
            "Şunları yapabilirim:\n"
            "- Sohbeti cihazdaki Aven 9.0 Fast motoruyla yanıtlayabilirim.\n"
            "- Olgusal soruları web kaynaklarında kontrol ederim; kaynak yoksa tahmin etmem.\n"
            "- Sonuçları yerel hafızada saklayabilirim.\n"
            "- 'naber', 'saat kaç?' ve 'çık' gibi temel komutlara cevap verebilirim.\n\n"
            "Kişiselleştirme için komut ezberlemene gerek yok:\n"
            "- 'Benim adım Deniz' diyerek adını söyleyebilirsin.\n"
            "- 'Naber deyince İyiyim {ad} de' diyerek bana tepki öğretebilirsin.\n\n"
            "Açık öğretme:\n"
            "/öğret <soru> => <cevap>  yalnızca senin verdiğin cevabı kaydeder.\n\n"
            "Terminal komutları:\n"
            "/ara <konu>  /karşılaştır <konu>  /yenile <konu>\n"
            "/oku <url>  /net kontrol|dns|ping|port|web|durum\n"
            "/hafıza ara <metin>  /hatırlat <zaman> <metin>|kontrol\n"
            "/dosya indeksle|ara|oku <yol veya metin>\n"
            "/doctor  /cihaz yetkinlik\n"
            "/eklenti  metadata eklentilerini listele\n"
            "/kaynaklar  /aç <no>  /not <metin>  /notlar  /not-sil <id>\n"
            "/görev sistem durumu  /görev klasör aç <yol>  /onayla  /reddet\n"
            "/cihaz  /pil  /android <bildirim|titre|fener|pano>\n"
            "şarkı çal / çalan şarkı  parçaları listeler; /müzik çal <no> başlatır\n"
            "/müzik çal <dosya>  /ses durum|ses <0-100>|söyle <metin>\n"
            "/geçmiş  /aktar [dosya]  /hafıza  /unut <soru>\n"
            "/temizle  /durum  /mod  /ayarlar  /güncelle  /githubprofil aç|kapat|yenile\n"
            "/yardım  /çık"
        )

    def _remote_profile_reply(self, args: str) -> str:
        choice = normalize_text(args).strip()
        if choice in {"ac", "aç", "on", "enable", "aktif"}:
            state = self.remote_profile_store.set_enabled(True)
            self._apply_remote_profile_state(state)
            result = self.remote_profile_store.sync(force=True)
            self._apply_remote_profile_state(result.state)
            return result.message
        if choice in {"kapat", "off", "disable", "pasif"}:
            state = self.remote_profile_store.set_enabled(False)
            self._apply_remote_profile_state(state)
            return "GitHub profil senkronizasyonu kapatıldı. Yerel profil korunuyor."
        if choice in {"yenile", "refresh", "sync", "senkronize"}:
            result = self.remote_profile_store.sync(force=True)
            self._apply_remote_profile_state(result.state)
            return result.message
        return self.remote_profile_store.status()

    def _profile_reply(self) -> str:
        name = self.personal.display_name
        custom_count = len(self.profile.custom_replies)
        return (
            f"Profil: {name}\n"
            f"Motor: {self.engine_name}\n"
            f"Özel tepkiler: {custom_count}\n"
            f"Ton: {self.profile.tone}"
        )

    def _link_reply(self) -> str:
        identity = load_or_create(self.link_identity_path)
        return (
            f"{identity.safe_summary()}\n"
            "Core'u başlatmak için: `aven serve --host 0.0.0.0 --token <token>`\n"
            "Tokenı görmek için ayrı olarak: `aven link-token --show`"
        )

    def _set_name(self, name: str) -> str:
        clean_name = name.strip()
        if not clean_name:
            return "Kullanacağım adı yazmalısın. Örnek: /ad Deniz"
        self.profile.name = clean_name[:80]
        self.profile_store.save(self.profile)
        return f"Tamam, sana bundan sonra {self.profile.name} diye hitap edeceğim."

    def _set_engine_name(self, name: str) -> str:
        if not self.rebuild_mode_state.is_rebuild:
            return (
                "Aven adı yalnızca REBUILD MODE'da yerel olarak değiştirilebilir. "
                "Önce `aven rebuild` çalıştır."
            )
        clean_name = " ".join(name.split()).strip()
        if not clean_name:
            return "Yeni adı yazmalısın. Örnek: /avenad Nova"
        if len(clean_name) > 48 or not re.fullmatch(
            r"[\w .+\-çğıöşüÇĞİÖŞÜ]+", clean_name, flags=re.UNICODE
        ):
            return "Ad 1-48 karakter olmalı; yalnızca harf, sayı, boşluk, nokta, + veya - kullan."
        self.profile.engine_name = clean_name
        self.profile.assistant_label = clean_name
        self.profile_store.save(self.profile)
        return (
            f"Yerel Aven adı artık {clean_name}. Bu değişiklik yalnızca REBUILD MODE'daki "
            "bu cihazda geçerli; GitHub ve diğer cihazlar değişmedi."
        )

    def _developer_reply(self, args: str) -> str:
        if not self.rebuild_mode_state.is_rebuild:
            return "Geliştirici alanı yalnızca REBUILD MODE'da kullanılabilir."
        parts = args.strip().split(maxsplit=1)
        action = normalize_text(parts[0]) if parts else "durum"
        rest = parts[1].strip() if len(parts) == 2 else ""
        try:
            if action in {"durum", "status", "alan", "workspace", ""}:
                return self.developer_workspace.status()
            if action in {"liste", "list", "projeler"}:
                projects = self.developer_workspace.list_projects()
                return "Projeler: " + (", ".join(projects) if projects else "henüz yok")
            if action in {"init", "olustur", "oluştur", "yeni"}:
                if not rest:
                    return "Proje adı eksik."
                return self.developer_workspace.init_project(rest)
            if action in {"yaz", "write"}:
                if "=>" not in rest:
                    return "Biçim: /dev yaz <proje>/<dosya> => <içerik>"
                target, content = (part.strip() for part in rest.split("=>", 1))
                project, separator, relative = target.partition("/")
                if not separator:
                    return "Dosya yolu proje/dosya biçiminde olmalı."
                return self.developer_workspace.write_file(project, relative, content)
            if action in {"oku", "read"}:
                project, separator, relative = rest.partition("/")
                if not separator:
                    return "Dosya yolu proje/dosya biçiminde olmalı."
                return self.developer_workspace.read_file(project, relative)
            return "Geliştirici alanı: durum, liste, init <proje>, yaz <proje>/<dosya> => <içerik>, oku <proje>/<dosya>"
        except DeveloperWorkspaceError as exc:
            return f"Geliştirici alanı: {exc}"

    def _set_reply(self, args: str) -> str:
        if "=>" not in args:
            return (
                "Özel tepki biçimi: /tepki <tetikleyici> => <cevap>\n"
                "Örnek: /tepki naber => İyiyim {ad}, sen nasılsın?"
            )
        trigger, reply = (part.strip() for part in args.split("=>", 1))
        key = normalize_trigger(trigger)
        if not key or not reply:
            return "Tetikleyici ve cevap boş bırakılamaz."
        self.profile.custom_replies[key] = reply[:500]
        self.profile_store.save(self.profile)
        return f"'{key}' için sana özel tepki kaydedildi."

    def _teach_reply(self, args: str) -> str:
        if "=>" not in args:
            return (
                "Öğretme biçimi: /öğret <soru> => <cevap>\n"
                "Örnek: /öğret merhaba => Selam, buradayım."
            )
        message, response = (part.strip() for part in args.split("=>", 1))
        if not message or not response:
            return "Öğretme sorusu ve cevabı boş bırakılamaz."
        if len(message) > 4000 or len(response) > 8000:
            return "Öğretme kaydı çok uzun. Soruyu 4000, cevabı 8000 karakter içinde tut."
        teach = getattr(self.local_generator, "teach", None)
        if teach is None or not teach(message, response):
            return "Yerel öğrenme motoru hazır değil; kayıt yapılamadı."
        return "Öğretildi ve yerel hafızaya kaydedildi."

    def _replies_reply(self) -> str:
        if not self.profile.custom_replies:
            return "Henüz özel tepki kaydetmedin."
        lines = ["Sana özel tepkiler:"]
        for trigger, reply in sorted(self.profile.custom_replies.items()):
            lines.append(f"- {trigger} => {reply}")
        return "\n".join(lines)

    def _note_reply(self, text: str) -> str:
        if not text.strip():
            return "Not kaydetmek için metin yazmalısın. Örnek: /not Ankara hakkında araştır."
        try:
            note_id = self.memory.save_note(text)
        except ValueError:
            return "Not boş olamaz."
        return f"Not kaydedildi. Kimlik: {note_id}"

    def _notes_reply(self) -> str:
        notes = self.memory.list_notes()
        if not notes:
            return "Henüz yerel not yok."
        lines = ["Yerel notlar:"]
        lines.extend(f"{note.id}. {note.text}" for note in notes)
        return "\n".join(lines)

    def _memory_search_reply(self, args: str) -> str:
        query = args.strip()
        if query.casefold().startswith("ara "):
            query = query[4:].strip()
        if not query:
            return "Hafızada aranacak metni yazmalısın. Örnek: /hafıza ara DNS"
        hits = self.memory.search_memory(query)
        if not hits:
            return "Hafızada eşleşen kayıt bulunamadı."
        lines = [f"Hafıza araması: {query}"]
        lines.extend(
            f"- [{hit.kind} #{hit.record_id}] {hit.text[:300]}" for hit in hits
        )
        return "\n".join(lines)

    def _reminder_reply(self, args: str) -> str:
        clean = args.strip()
        normalized = normalize_text(clean)
        if normalized in {"kontrol", "check", "bekleyen"}:
            reminders = self.memory.due_reminders()
            if not reminders:
                return "Vadesi geçen hatırlatıcı yok."
            lines = ["Vadesi geçen hatırlatıcılar:"]
            for reminder in reminders:
                due = datetime.fromtimestamp(reminder.due_at).strftime(
                    "%d.%m.%Y %H:%M"
                )
                lines.append(f"{reminder.id}. {due} - {reminder.text}")
            return "\n".join(lines)
        if normalized in {"liste", "list", "durum"}:
            reminders = self.memory.list_reminders()
            if not reminders:
                return "Aktif hatırlatıcı yok."
            lines = ["Aktif hatırlatıcılar:"]
            for reminder in reminders:
                due = datetime.fromtimestamp(reminder.due_at).strftime(
                    "%d.%m.%Y %H:%M"
                )
                lines.append(f"{reminder.id}. {due} - {reminder.text}")
            return "\n".join(lines)
        if normalized.startswith("tamam ") or normalized.startswith("complete "):
            try:
                reminder_id = int(clean.split(maxsplit=1)[1])
            except (ValueError, IndexError):
                return "Tamamlanacak hatırlatıcı ID'sini yazmalısın."
            if self.memory.complete_reminder(reminder_id):
                return f"Hatırlatıcı tamamlandı: {reminder_id}"
            return "Bu ID ile aktif bir hatırlatıcı bulunamadı."

        spec = parse_reminder(clean)
        if spec is None:
            return (
                "Hatırlatıcı biçimi: /hatırlat 10 dakika sonra telefonu kontrol et\n"
                "veya: /hatırlat yarın 09:30 toplantı"
            )
        reminder_id = self.memory.save_reminder(spec.text, spec.due_at)
        due = spec.due_at.strftime("%d.%m.%Y %H:%M")
        return f"Hatırlatıcı kaydedildi: {reminder_id} | {due} - {spec.text}"

    def _file_reply(self, args: str) -> str:
        parts = args.strip().split(maxsplit=1)
        action = normalize_text(parts[0]) if parts else ""
        value = parts[1].strip() if len(parts) == 2 else ""
        if action in {"indeksle", "index"}:
            if not value:
                return "İndekslenecek klasör yolunu yazmalısın."
            try:
                count = self.file_index.index(Path(value))
            except ValueError as exc:
                return str(exc)
            return f"Yerel dosya indeksi hazır: {count} dosya."
        if action in {"ara", "search"}:
            if self.file_index.root is None:
                return "Önce /dosya indeksle <klasör> çalıştırmalısın."
            hits = self.file_index.search(value)
            if not hits:
                return "Yerel dosyalarda eşleşme bulunamadı."
            return "\n".join(
                f"{hit.path} [{file_safety_label(hit.path)[0]}]: {hit.excerpt}"
                for hit in hits
            )
        if action in {"oku", "read"}:
            if not value:
                return "Okunacak yerel dosya yolunu yazmalısın."
            try:
                text = self.file_index.read(Path(value))
            except ValueError as exc:
                return str(exc)
            label, warning = file_safety_label(Path(value))
            return f"{Path(value)} [{label}]\n{warning}\n\n{text[:4000]}"
        return "Dosya komutları: indeksle <klasör>, ara <metin>, oku <dosya>"

    def _plugin_reply(self) -> str:
        try:
            plugins = self.plugin_registry.discover()
        except PluginError as exc:
            return f"Eklenti manifesti reddedildi: {exc}"
        if not plugins:
            return "Kayıtlı metadata eklentisi yok."
        lines = ["Metadata eklentileri:"]
        for plugin in plugins:
            capabilities = ", ".join(plugin.capabilities) or "izin yok"
            lines.append(f"- {plugin.name} {plugin.version} [{capabilities}]")
        return "\n".join(lines)

    def _delete_note_reply(self, args: str) -> str:
        try:
            note_id = int(args.strip())
        except ValueError:
            return "Silinecek not ID'sini yazmalısın. Örnek: /not-sil 3"
        if self.memory.delete_note(note_id):
            return f"Not silindi: {note_id}"
        return "Bu kimlikte bir not bulunamadı."

    def _contextual_query(self, message: str) -> str:
        normalized = normalize_text(message)
        clean = normalized.rstrip("?!.,:;")
        bare_follow_up = clean in {
            "nerede",
            "neden",
            "nasıl",
            "kim",
            "ne",
            "hangi",
            "kaç",
            "ne kadar",
            "ne zaman",
            "fiyat",
            "fiyatı",
            "yaş",
            "yaşı",
            "adı",
            "ismi",
            "tarihi",
        }
        follow_up = (
            bare_follow_up
            or clean in {"peki", "bu", "şu", "aynı"}
            or normalized.startswith("peki ")
            or normalized.startswith("bunun ")
            or normalized.startswith("bu konu ")
            or normalized.startswith("bu ")
            or normalized.startswith("orada ")
            or normalized.startswith("burada ")
            or normalized.startswith("ona ")
            or normalized.startswith("onu ")
            or normalized.startswith("o ")
            or normalized.startswith("şu ")
            or normalized.startswith("hangi ")
        )
        if not follow_up and message.strip().endswith("?"):
            question_starts = (
                "kaç ",
                "ne kadar ",
                "ne zaman ",
                "fiyat ",
                "fiyatı ",
                "yaş ",
                "yaşı ",
                "adı ",
                "ismi ",
                "tarihi ",
            )
            follow_up = clean.startswith(question_starts)
        if follow_up:
            anchor = self.session.last_topic or self.session.last_user_message()
            if anchor and anchor.startswith("/"):
                anchor = self.session.last_topic
            if anchor:
                anchor = anchor.strip()
                if anchor[-1] not in ".!?":
                    anchor += "."
                return f"{anchor} {message}".strip()
        return message

    def _has_conversation_context(self) -> bool:
        return bool(self.session.last_topic or self.session.last_user_message())

    @staticmethod
    def _without_source_details(text: str) -> str:
        lines = []
        for line in text.splitlines():
            clean = line.strip().casefold()
            if clean.startswith("kaynak:"):
                continue
            if clean.startswith("http://") or clean.startswith("https://"):
                continue
            lines.append(line)
        return "\n".join(lines).strip()

    def _local_research_fallback(self, message: str) -> str:
        self.session.last_sources = []
        # The composer needs the user's subject, not Aven's own template replies.
        context = tuple(
            turn.text
            for turn in self.session.recent_turns(limit=6)
            if turn.role == "user"
        )
        memory = tuple(
            hit.text
            for hit in self.memory.search_memory(message, limit=4)
        )
        recent_replies = tuple(
            turn.text
            for turn in self.session.recent_turns()
            if turn.role == "assistant"
        )
        self.last_local_generation = self.local_generator.generate(
            self._contextual_query(message),
            context=context,
            memory=memory,
            avoid=recent_replies,
        )
        return self.last_local_generation.text

    def _save_user_correction(self, message: str) -> str | None:
        normalized = normalize_text(message)
        correction_markers = (" değil", "yanlış", "hatalı", "doğru değil")
        if not any(marker in normalized for marker in correction_markers):
            return None

        turns = self.session.recent_turns()
        if not turns or turns[-1].role != "assistant":
            return None
        previous_question = next(
            (turn.text for turn in reversed(turns[:-1]) if turn.role == "user"),
            None,
        )
        if not previous_question or route_message(previous_question).kind is not RouteKind.RESEARCH:
            return None

        self.memory.save_note(
            "Kullanıcı düzeltmesi (doğrulanmamış): "
            f"önceki konu '{previous_question}' — '{message}'"
        )
        return (
            "Düzeltmeni yerel belleğe doğrulanmamış kullanıcı notu olarak kaydettim. "
            "Güvenilir kaynakla kontrol etmeden bunu kesin bilgi diye sunmayacağım."
        )

    def _matching_user_correction(self, query: str) -> str | None:
        query_terms = {
            term
            for term in re.findall(r"[0-9a-zçğıöşü]+", normalize_text(query))
            if len(term) >= 4
        }
        if len(query_terms) < 2:
            return None
        for hit in self.memory.search_memory(query, limit=20):
            if hit.kind != "note" or not hit.text.startswith(
                "Kullanıcı düzeltmesi (doğrulanmamış):"
            ):
                continue
            note_terms = set(
                re.findall(r"[0-9a-zçğıöşü]+", normalize_text(hit.text))
            )
            if len(query_terms & note_terms) >= 2:
                return hit.text
        return None

    def _research(
        self,
        query: str,
        *,
        bypass_cache: bool = False,
        include_source_details: bool = True,
    ) -> str:
        message = query.strip()
        if not message:
            return "Araştırılacak konuyu yazmalısın. Örnek: /ara Ankara"

        normalized_message = normalize_text(message).rstrip("?!.,:;")
        if not self._has_conversation_context() and normalized_message in {
            "nerede",
            "neden",
            "nasıl",
            "kim",
            "ne",
            "hangi",
        }:
            return "Hangi konu için arama yapmamı istersin?"

        effective_query = self._contextual_query(message)
        correction_note = self._matching_user_correction(effective_query)
        search_query = effective_query
        if correction_note:
            correction_detail = correction_note.rsplit("—", 1)[-1].strip(" '\"")
            if normalize_text(correction_detail).startswith(normalize_text(effective_query)):
                search_query = correction_detail
            else:
                search_query = f"{effective_query} {correction_detail}"
        if not bypass_cache and not correction_note:
            cached = self.memory.find_cached(
                effective_query, self.cache_age_seconds
            )
            if cached is not None:
                if include_source_details and "Kaynak:" not in cached.answer:
                    cached = None
                else:
                    answer = cached.answer
                    if not include_source_details:
                        answer = self._without_source_details(answer)
                    return f"{answer}\n\nYerel hafızadan alındı."

        try:
            self._emit_web_status()
            documents = self.source.search(search_query)
        except NetworkError:
            abstention = (
                "İnternete ulaşılamadı. Güvenilir kaynak olmadan "
                "cevap uydurmayacağım."
            )
            if correction_note:
                abstention += f"\nYerel kullanıcı notu (doğrulanmamış): {correction_note}"
            return abstention

        if not documents:
            abstention = (
                "Bu konuda yeterli kaynak bulamadım; doğrulayamadım. "
                "Yanlış bilgi vermemek için tahmin etmiyorum."
            )
            if correction_note:
                abstention += f"\nYerel kullanıcı notu (doğrulanmamış): {correction_note}"
            return abstention

        try:
            if include_source_details:
                answer = compose_research_answer(
                    search_query,
                    documents[0],
                    display_question=message,
                )
            else:
                answer = compose_research_paragraph(
                    search_query,
                    documents,
                    display_question=message,
                )
        except ValueError:
            abstention = (
                "Kaynaklarda soruyla eşleşen yeterli bilgi bulamadım; "
                "doğrulayamadım. Tahmin etmiyorum."
            )
            if correction_note:
                abstention += f"\nYerel kullanıcı notu (doğrulanmamış): {correction_note}"
            return abstention

        self.memory.save_research(effective_query, answer.text, documents[0])
        topic = self.session.last_topic or message
        self.session.set_research_context(topic, documents)
        return answer.text

    def _comparison(self, query: str) -> str:
        message = query.strip()
        if not message:
            return "Karşılaştırılacak konuyu yazmalısın. Örnek: /karşılaştır Ankara"

        normalized_message = normalize_text(message).rstrip("?!.,:;")
        if not self._has_conversation_context() and normalized_message in {
            "nerede",
            "neden",
            "nasıl",
            "kim",
            "ne",
            "hangi",
        }:
            return "Hangi konu için karşılaştırma yapmamı istersin?"

        effective_query = self._contextual_query(message)
        try:
            self._emit_web_status()
            documents = self.source.search(effective_query)
        except NetworkError:
            return (
                "İnternete ulaşılamadı. Güvenilir kaynak olmadan "
                "karşılaştırma uydurmayacağım."
            )

        try:
            report = compose_research_comparison(
                effective_query,
                documents,
                display_question=message,
            )
        except ValueError:
            return "Karşılaştırılabilir güvenilir kaynak bulunamadı."

        self.memory.save_research(effective_query, report, documents[0])
        topic = self.session.last_topic or message
        self.session.set_research_context(topic, documents)
        return report

    def _sources_reply(self) -> str:
        if not self.session.last_sources:
            return "Bu oturumda henüz kaynak yok."
        lines = ["Son araştırmanın kaynakları:"]
        for index, source in enumerate(self.session.last_sources, start=1):
            lines.append(
                f"{index}. {source.title} ({source.source})\n   {source.url}"
            )
        return "\n".join(lines)

    def _open_source(self, args: str) -> str:
        if not self.session.last_sources:
            return "Önce bir araştırma yapmalısın."
        try:
            index = int(args.strip()) - 1
            source = self.session.last_sources[index]
        except (ValueError, IndexError):
            return "Kaynak numarası geçersiz. Örnek: /aç 1"
        self.open_url(source.url)
        return f"{source.title} kaynağı açılıyor: {source.url}"

    def _read_url(self, args: str) -> str:
        url = args.strip()
        if not url:
            return "Okunacak URL'yi yazmalısın. Örnek: /oku https://example.com"
        reader = getattr(self.source, "read_url", None)
        if reader is None:
            return "Bu web sağlayıcısı tam sayfa okumayı desteklemiyor."
        try:
            self._emit_web_status()
            document = reader(url)
        except NetworkError as exc:
            return f"Sayfa okunamadı: {exc}"
        self.session.last_topic = document.title
        self.session.last_sources = [document]
        return (
            f"{document.title}\n\n{document.text[:1800].strip()}\n\n"
            f"Kaynak: {document.url}"
        )

    def _history_reply(self) -> str:
        turns = self.session.recent_turns()
        if not turns:
            return "Bu oturumda henüz mesaj yok."
        lines = []
        for turn in turns:
            label = "Kullanıcı" if turn.role == "user" else self.display_assistant_name
            preview = turn.text.replace("\n", " ").strip()
            lines.append(f"{label}: {preview}")
        return "\n".join(lines)

    def _device_reply(self, args: str) -> str:
        clean = args.strip()
        if not clean or normalize_text(clean) in {"durum", "status"}:
            return self.android_tools.status()
        first = normalize_text(clean).split(maxsplit=1)[0]
        if first in {"wifi", "bluetooth", "ses", "ekran", "uygulamalar", "pil"}:
            return self.android_tools.open_setting(clean)
        return self.android_tools.action(clean)

    def _export_reply(self, args: str) -> str:
        destination = (
            Path(args.strip()).expanduser()
            if args.strip()
            else Path.cwd()
            / f"Aven_Sohbet_{datetime.now():%Y%m%d_%H%M%S}.md"
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(self.session.to_markdown(), encoding="utf-8")
        return f"Sohbet dışa aktarıldı: {destination}"

    def _command_reply(self, command: Command) -> str:
        if command.name == "research":
            return self._research(command.args)
        if command.name == "compare":
            return self._comparison(command.args)
        if command.name == "refresh":
            query = command.args or self.session.last_topic or ""
            return self._research(query, bypass_cache=True)
        if command.name == "sources":
            return self._sources_reply()
        if command.name == "open":
            return self._open_source(command.args)
        if command.name == "read_url":
            return self._read_url(command.args)
        if command.name == "netops":
            return self.netops_engine.execute(command.args).text
        if command.name == "history":
            return self._history_reply()
        if command.name == "export":
            return self._export_reply(command.args)
        if command.name == "memory":
            if command.args.strip():
                return self._memory_search_reply(command.args)
            return (
                f"{self.engine_name} hafızası: {self.memory.count()} kayıt (araştırma). "
                f"Konuşma geçmişi: {self.memory.conversation_count()} kayıt."
            )
        if command.name == "note":
            return self._note_reply(command.args)
        if command.name == "notes":
            return self._notes_reply()
        if command.name == "reminder":
            return self._reminder_reply(command.args)
        if command.name == "files":
            return self._file_reply(command.args)
        if command.name == "doctor":
            return self.doctor.run()
        if command.name == "plugins":
            return self._plugin_reply()
        if command.name == "delete_note":
            return self._delete_note_reply(command.args)
        if command.name == "task":
            return self.task_runner.propose(command.args)
        if command.name == "device":
            return self._device_reply(command.args)
        if command.name == "battery":
            return self.android_tools.battery()
        if command.name == "audio":
            return self.audio_tools.action(command.args)
        if command.name == "approve":
            return self.task_runner.approve()
        if command.name == "reject":
            return self.task_runner.reject()
        if command.name == "settings":
            result = self.settings.open()
            self.device_profile = self.device_profile_store.load_or_create()
            if result.exit_app:
                self.should_exit = True
            return result.message
        if command.name == "update":
            result = self.settings.update_runner()
            if self.rebuild_mode_state.is_rebuild:
                return (
                    f"{result}\nREBUILD MODE: yalnızca yeni GitHub tabanı "
                    "bu cihazda denenir; yayınlama kapalı."
                )
            return result
        if command.name == "remote_profile":
            return self._remote_profile_reply(command.args)
        if command.name == "mode":
            if command.key == "rebuild" or normalize_text(command.args).strip() in {
                "rebuild",
                "deneysel",
            }:
                return self.confirm_rebuild_mode()
            return f"Aven modu: {self.mode_label}\nGitHub: salt-okunur"
        if command.name == "link":
            return self._link_reply()
        if command.name == "profile":
            return self._profile_reply()
        if command.name == "set_name":
            return self._set_name(command.args)
        if command.name == "set_engine_name":
            return self._set_engine_name(command.args)
        if command.name == "developer":
            return self._developer_reply(command.args)
        if command.name == "set_reply":
            return self._set_reply(command.args)
        if command.name == "teach":
            return self._teach_reply(command.args)
        if command.name == "list_replies":
            return self._replies_reply()
        if command.name == "forget":
            if not command.args:
                return "Unutulacak soruyu yazmalısın. Örnek: /unut Ankara"
            if self.memory.forget(command.args):
                return f"'{command.args}' hafızadan unutuldu."
            return "Bu soru hafızada bulunamadı."
        if command.name in {"clear", "new"}:
            self.session.clear()
            self.memory.clear_conversation()
            self.memory.clear_session_snapshot()
            return "Bu oturum temizlendi; yeni bir sohbet hazır."
        if command.name == "status":
            topic = self.session.last_topic or "yok"
            lines = [
                f"{self.engine_name} durumu: hazır\n"
                f"Mod: {self.mode_label}\n"
                f"Son konu: {topic}\n"
                f"Kaynak sayısı: {len(self.session.last_sources)}\n"
                f"Hafıza kayıtları: {self.memory.count()}\n"
                f"Profil: {self.personal.display_name}\n"
                f"GitHub profili: {'açık' if self.remote_profile_state.enabled else 'kapalı'}"
            ]
            if self.rebuild_mode_state.is_rebuild:
                lines.extend(
                    [
                        f"Cihaz: {self.device_name}",
                        f"Geliştirici alanı: {self.developer_workspace.root}",
                    ]
                )
            return "\n".join(lines)
        if command.name == "help":
            return self._help_reply()
        if command.name == "exit":
            self.should_exit = True
            return "Görüşürüz."
        module_result = self.module_router.dispatch(command.key, command.args)
        if module_result is not None:
            return module_result.text
        return "Bilinmeyen komut. Komut listesini görmek için /yardım yaz."

    def _natural_reply(self, message: str) -> str:
        name = self.personal.extract_name(message)
        if name:
            self.profile.name = name
            self.profile_store.save(self.profile)
            return f"Tanıştığımıza memnun oldum {name}. Bundan sonra sana böyle hitap edeceğim."

        normalized = normalize_text(message).rstrip("?!.,:;")
        if normalized in {
            "bana nasıl hitap ediyorsun",
            "benim adım ne",
            "adımı biliyor musun",
        }:
            return f"Sana {self.personal.display_name} diye hitap ediyorum."

        instruction = self.personal.extract_reaction_instruction(message)
        if instruction:
            trigger, reply = instruction
            self.profile.custom_replies[trigger] = reply
            self.profile_store.save(self.profile)
            return f"Tamam. Bundan sonra '{trigger}' deyince sana özel cevap vereceğim."

        custom = self.personal.custom_reply(message)
        if custom is not None:
            return custom

        if normalized in {"çık", "exit", "quit", "kapat"}:
            self.should_exit = True
            return "Görüşürüz."

        route = route_message(message)
        if route.kind in {RouteKind.CONVERSATION, RouteKind.UNKNOWN}:
            manually_taught = getattr(
                self.local_generator, "manually_taught_response", None
            )
            if manually_taught is not None:
                reply = manually_taught(message)
                if reply:
                    return reply

        if route.kind is RouteKind.RESEARCH and self.session.last_sources:
            return self._research(
                message,
                include_source_details=False,
            )

        dialogue = self.dialogue.reply(message, self.session)
        if dialogue is not None:
            return dialogue

        if route.kind is RouteKind.UTILITY:
            if route.intent == "time":
                return f"Şu an saat {datetime.now().strftime('%H:%M')}."
            if route.intent == "date":
                return f"Bugünün tarihi {datetime.now().strftime('%d.%m.%Y')}."
            if route.intent == "device":
                return self._device_reply("")
            if route.intent == "battery":
                return self.android_tools.battery()
            if route.intent == "audio":
                return self.audio_tools.natural_action(message)
            return self._help_reply()

        if route.kind is RouteKind.UNKNOWN:
            if len(route.normalized_text.split()) == 1:
                return self._research(
                    message,
                    include_source_details=False,
                )
            return self._local_research_fallback(message)

        if route.kind is RouteKind.RESEARCH:
            return self._research(
                message,
                include_source_details=False,
            )

        return self._local_research_fallback(message)

    def handle(self, text: str) -> str:
        message = (text or "").strip()
        if not message:
            return "Bir mesaj veya komut yazmalısın."

        self.sync_shared_session()

        decision = self.guard.inspect(message)
        if decision.action is ContentAction.BLOCK:
            return decision.message
        message = decision.sanitized

        command = parse_command(message)
        correction = None if command.name else self._save_user_correction(message)
        response = self._command_reply(command) if command.name else (
            correction or self._natural_reply(message)
        )
        if decision.action is ContentAction.MASK:
            response = f"{decision.message}\n{response}"
        output_decision = self.guard.inspect(response)
        if output_decision.action is ContentAction.BLOCK:
            response = "Yanıt +18 güvenlik kalkanı tarafından engellendi."
        elif output_decision.action is ContentAction.MASK:
            response = self.guard.mask(response)
        if command.name in {"clear", "new"}:
            return response
        self.session.add_turn("user", message)
        self.session.add_turn("assistant", response)
        self.memory.save_conversation_turn("user", message)
        self.memory.save_conversation_turn("assistant", response)
        self.memory.save_session_snapshot(
            self.session.last_topic, self.session.last_sources
        )
        observe = getattr(self.local_generator, "observe", None)
        if observe is not None:
            observe(message, response)
        return response
