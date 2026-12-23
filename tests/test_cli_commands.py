from aven.cli import AvenApp
from aven.incremental_learning import IncrementalLearner
from aven.local_files import LocalFileIndex
from aven.local_generation import LocalSentenceEngine
from aven.module_contract import ModuleRequest, ModuleResult, ModuleRouter
from aven.netops import NetOpsEngine
from aven.plugins import PluginRegistry
from aven.sources import NetworkError, SourceDocument, WebSearchSource
from aven.tasks import TaskRunner


class FakeSource:
    def __init__(self, error=None):
        self.calls = []
        self.read_calls = []
        self.error = error
        self.documents = [
            SourceDocument(
                title="Ankara",
                url="https://tr.wikipedia.org/wiki/Ankara",
                text="Ankara, Türkiye'nin başkentidir. Ankara İç Anadolu'dadır.",
            ),
            SourceDocument(
                title="Ankara şehir rehberi",
                url="https://example.test/ankara-rehberi",
                text="Ankara Türkiye'nin merkezindedir. Kentte müzeler bulunur.",
                source="Web",
            )
        ]

    def search(self, query):
        self.calls.append(query)
        if self.error:
            raise self.error
        return self.documents

    def read_url(self, url):
        self.read_calls.append(url)
        return SourceDocument(
            title="NetOps rehberi",
            url=url,
            text="DNS ve port kontrolü yapılır.",
            source="Web",
        )


def make_app(tmp_path, opener=None):
    return AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        open_url=opener,
    )


def test_netops_command_stays_out_of_web_research(tmp_path):
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        netops_engine=NetOpsEngine(resolver=lambda host: ["93.184.216.34"]),
    )

    response = app.handle("/net dns example.com")

    assert "93.184.216.34" in response
    assert app.source.calls == []


def test_adult_content_is_blocked_before_memory_or_web(tmp_path):
    source = FakeSource()
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    response = app.handle("porno video bul")

    assert "+18" in response
    assert source.calls == []
    assert app.memory.conversation_count() == 0


def test_profanity_is_removed_before_a_research_query(tmp_path):
    source = FakeSource()
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    app.handle("Ankara amk nedir?")

    assert source.calls
    assert "amk" not in source.calls[0].casefold()


def test_page_reading_is_explicit_and_does_not_use_search(tmp_path):
    source = FakeSource()
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    response = app.handle("/oku https://example.test/rehber")

    assert "NetOps rehberi" in response
    assert source.calls == []
    assert source.read_calls == ["https://example.test/rehber"]


def test_reminder_and_memory_search_commands_are_persistent(tmp_path):
    app = AvenApp(source=FakeSource(), memory_path=tmp_path / "memory.db")

    saved = app.handle("/hatırlat 10 dakika sonra DNS kontrolü")
    app.handle("/not NetOps DNS kontrolü yarın yapılacak")
    hits = app.handle("/hafıza ara DNS")
    listed = app.handle("/hatırlat liste")

    assert "kaydedildi" in saved.lower()
    assert "DNS" in hits
    assert "DNS kontrolü" in listed


def test_reminder_completion_removes_it_from_active_list(tmp_path):
    app = AvenApp(source=FakeSource(), memory_path=tmp_path / "memory.db")

    app.handle("/hatırlat 1 saat sonra bakım")
    completed = app.handle("/hatırlat tamam 1")
    listed = app.handle("/hatırlat liste")

    assert "tamamlandı" in completed.lower()
    assert "bakım" not in listed


def test_due_reminder_check_is_available_without_mixing_into_web_search(tmp_path):
    app = AvenApp(source=FakeSource(), memory_path=tmp_path / "memory.db")
    app.memory.save_reminder("DNS kontrolü", due_at=0)

    due = app.handle("/hatirlat kontrol")

    assert "Vadesi geçen hatırlatıcılar" in due
    assert "DNS kontrolü" in due
    assert app.source.calls == []


def test_local_file_commands_stay_inside_the_selected_root(tmp_path):
    note = tmp_path / "notes.md"
    note.write_text("DNS kontrolü NetOps planında.", encoding="utf-8")
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        file_index=LocalFileIndex(),
    )

    indexed = app.handle(f"/dosya indeksle {tmp_path}")
    searched = app.handle("/dosya ara DNS")
    read = app.handle("/dosya oku notes.md")

    assert "1" in indexed
    assert "notes.md" in searched
    assert "DNS kontrolü" in read


def test_doctor_and_android_capability_commands_are_separate(tmp_path):
    app = AvenApp(source=FakeSource(), memory_path=tmp_path / "memory.db")

    doctor = app.handle("/doctor")
    capabilities = app.handle("/cihaz yetkinlik")

    assert "Aven tanılama" in doctor
    assert "Android yetenekleri" in capabilities


def test_plugin_command_reports_metadata_only_plugins(tmp_path):
    plugin_dir = tmp_path / "plugins"
    plugin_dir.mkdir()
    (plugin_dir / "dns.json").write_text(
        '{"name":"dns","version":"1.0","capabilities":["netops"]}',
        encoding="utf-8",
    )
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        plugin_registry=PluginRegistry(plugin_dir),
    )

    response = app.handle("/eklenti")

    assert "dns 1.0" in response
    assert "netops" in response


class EchoModule:
    name = "echo"
    commands = ("echo",)
    providers = ()

    def handle(self, request: ModuleRequest) -> ModuleResult:
        return ModuleResult(True, f"Modül yanıtı: {request.args}", self.name)


def test_declared_module_command_stays_inside_the_core_router(tmp_path):
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        module_router=ModuleRouter([EchoModule()]),
    )

    response = app.handle("/echo merhaba")

    assert response == "Modül yanıtı: merhaba"
    assert app.source.calls == []


class FakeAndroidTools:
    def status(self):
        return "Cihaz durumu hazır"

    def open_setting(self, target):
        return f"Ayar açıldı: {target}"

    def action(self, args):
        return f"İşlem: {args}"


def test_explicit_research_and_follow_up_keep_topic_context(tmp_path):
    app = make_app(tmp_path)

    app.handle("/ara Ankara")
    answer = app.handle("peki nerede?")

    assert len(app.source.calls) == 2
    assert "Ankara" in app.source.calls[1]
    assert "Kaynak:" not in answer
    assert "http" not in answer.lower()
    assert "başkentidir" in answer


def test_terminal_and_second_app_share_topic_and_sources(tmp_path):
    first = make_app(tmp_path)
    first.handle("/ara Ankara")

    second = make_app(tmp_path)
    answer = second.handle("peki nerede?")

    assert second.session.last_topic == "Ankara"
    assert second.session.last_sources[0].title == "Ankara"
    assert "Ankara" in second.source.calls[0]
    assert "başkentidir" in answer


def test_clearing_shared_session_does_not_restore_old_context(tmp_path):
    first = make_app(tmp_path)
    first.handle("/ara Ankara")

    second = make_app(tmp_path)
    second.handle("/temizle")
    third = make_app(tmp_path)

    assert third.session.recent_turns() == []
    assert third.session.last_topic is None
    assert third.session.last_sources == []


def test_research_emits_web_status_before_fetching_sources(tmp_path):
    events = []
    source = FakeSource()
    original_search = source.search

    def search(query):
        events.append("fetch")
        return original_search(query)

    source.search = search
    app = AvenApp(
        source=source,
        memory_path=tmp_path / "memory.db",
        status_output=events.append,
    )

    app.handle("/ara Ankara")

    assert events[:2] == ["Web'de aranıyor...", "fetch"]


def test_unknown_everyday_messages_stay_local_instead_of_searching(tmp_path):
    source = FakeSource()
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    responses = [
        app.handle("seni seviyorum"),
        app.handle("annem hasta"),
        app.handle("bir plan yapalım"),
    ]

    assert source.calls == []
    assert all("Kaynak:" not in response for response in responses)


def test_ambiguous_single_word_stays_in_conversation(tmp_path):
    for index, message in enumerate(("Kış", "Sela")):
        source = FakeSource(error=NetworkError("bağlantı yok"))
        app = AvenApp(source=source, memory_path=tmp_path / f"memory-{index}.db")
        app.handle("Merhaba")

        response = app.handle(message)

        assert source.calls == []
        assert response.strip()


def test_plain_single_word_topic_uses_qwen_without_implicit_web_search(tmp_path):
    app = make_app(tmp_path)
    calls = []

    class FakeModel:
        def reply(self, message, session):
            calls.append(message)
            return "Qwen model yanıtı."

    app.dialogue.local_model = FakeModel()

    answer = app.handle("Ankara")

    assert app.source.calls == []
    assert calls == ["Ankara"]
    assert answer == "Qwen model yanıtı."


def test_normal_question_merges_web_sentences_without_links(tmp_path):
    app = make_app(tmp_path)

    answer = app.handle("Ankara nedir?")

    assert app.source.calls == ["Ankara nedir?"]
    assert "Kaynak:" not in answer
    assert "http" not in answer.lower()
    assert "başkentidir" in answer


def test_web_failure_abstains_instead_of_guessing_a_local_paragraph(tmp_path):
    app = AvenApp(
        source=FakeSource(error=NetworkError("bağlantı yok")),
        memory_path=tmp_path / "memory.db",
        local_generator=LocalSentenceEngine(cpu_cores=3),
    )

    answer = app.handle("Ankara nedir?")

    assert "Kaynak:" not in answer
    assert "http" not in answer.lower()
    assert "uydurmayacağım" in answer.casefold()
    assert app.last_local_generation is None


def test_each_answer_updates_the_local_learning_profile(tmp_path):
    app = AvenApp(source=FakeSource(), memory_path=tmp_path / "memory.db")

    app.handle("naber")

    assert app.local_generator.runtime_info()["learned_examples"] == 1
    assert app.local_generator.runtime_info()["learning_queue"] == 0


def test_web_chat_uses_qwen_instead_of_training_corpus_replies(tmp_path):
    learner = IncrementalLearner(tmp_path / "trained.db", step_budget_ms=5)
    learner.teach(
        "merhaba nasılsın",
        "Merhaba, iyiyim; sen nasılsın?",
    )
    generator = LocalSentenceEngine(cpu_cores=2, learner=learner)
    source = FakeSource()
    app = AvenApp(
        source=source,
        memory_path=tmp_path / "memory.db",
        local_generator=generator,
    )
    model_calls = []

    class FakeModel:
        def reply(self, message, session):
            model_calls.append(message)
            return "Qwen model yanıtı."

    app.dialogue.local_model = FakeModel()

    response = app.handle("Merhaba, nasılsın?")

    assert response == "Qwen model yanıtı."
    assert model_calls == ["Merhaba, nasılsın?"]
    assert source.calls == []


def test_trained_reply_does_not_override_a_live_utility_result(tmp_path):
    learner = IncrementalLearner(tmp_path / "trained.db", step_budget_ms=5)
    learner.teach("saat kaç", "Bu, eğitimden gelen sabit saat cevabı.")
    generator = LocalSentenceEngine(cpu_cores=2, learner=learner)
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        local_generator=generator,
    )

    response = app.handle("saat kaç")

    assert response != "Bu, eğitimden gelen sabit saat cevabı."
    assert ":" in response


def test_explicit_teaching_persists_and_replays_after_restart(tmp_path):
    app = make_app(tmp_path)

    saved = app.handle("/öğret merhaba aven => Selam, buradayım.")
    reloaded = make_app(tmp_path)

    assert "öğretildi" in saved.lower()
    assert reloaded.handle("merhaba aven") == "Selam, buradayım."
    assert reloaded.source.calls == []


def test_explicit_teaching_rejects_malformed_input(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("/öğret merhaba")

    assert "=>" in response
    assert app.local_generator.learner.response_for("merhaba") is None


def test_new_app_recalls_the_previous_full_sentence_for_a_follow_up(tmp_path):
    first_app = make_app(tmp_path)
    first_app.handle("Ankara hakkında bilgi ver")

    second_app = make_app(tmp_path)
    answer = second_app.handle("Peki nüfusu kaç?")

    assert "Ankara hakkında bilgi ver." in second_app.source.calls[-1]
    assert "Peki nüfusu kaç?" in second_app.source.calls[-1]
    assert "Kaynak:" not in answer
    assert "başkentidir" in answer


def test_comparison_command_uses_multiple_sources(tmp_path):
    app = make_app(tmp_path)

    answer = app.handle("/karşılaştır Ankara Türkiye")

    assert "Karşılaştırmalı araştırma" in answer
    assert "Ankara şehir rehberi" in answer
    assert "example.test/ankara-rehberi" in answer
    assert app.source.calls == ["Ankara Türkiye"]


def test_bare_question_word_asks_for_context_instead_of_random_search(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("nerede")

    assert "hangi konu" in response.lower()
    assert app.source.calls == []


def test_bare_follow_up_question_uses_the_previous_topic(tmp_path):
    app = make_app(tmp_path)
    app.handle("/ara Ankara")

    app.handle("nerede")

    assert len(app.source.calls) == 2
    assert "Ankara" in app.source.calls[1]


def test_short_question_follow_up_uses_the_previous_topic(tmp_path):
    app = make_app(tmp_path)
    app.handle("Ankara")

    app.handle("kaç yaşında?")

    assert "Ankara" in app.source.calls[-1]


def test_bare_count_follow_up_uses_the_previous_topic(tmp_path):
    app = make_app(tmp_path)
    app.handle("Ankara")

    app.handle("kaç?")

    assert "Ankara" in app.source.calls[-1]


def test_demonstrative_follow_up_uses_the_previous_topic(tmp_path):
    app = make_app(tmp_path)
    app.handle("Ankara")

    app.handle("bu nerede?")

    assert "Ankara" in app.source.calls[-1]


def test_local_conversation_does_not_become_a_factual_topic(tmp_path):
    app = make_app(tmp_path)

    app.handle("seni seviyorum")
    response = app.handle("sohbet edelim")

    assert "seni seviyorum" not in response.lower()
    assert app.source.calls == []


def test_follow_up_prefers_research_topic_after_casual_turn(tmp_path):
    app = make_app(tmp_path)

    app.handle("/ara Ankara")
    app.handle("sohbet edelim")
    app.handle("peki nüfusu kaç?")

    assert "Ankara" in app.source.calls[-1]
    assert "sohbet edelim" not in app.source.calls[-1]


def test_local_fallback_does_not_set_a_research_topic(tmp_path):
    app = make_app(tmp_path)

    app.handle("aklıma rastgele bir cümle geldi")

    assert app.session.last_topic is None


def test_factual_name_without_supporting_source_abstains_instead_of_generating(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("Canan Karatay")

    assert app.source.calls == ["Canan Karatay"]
    assert "doğrulayamadım" in response.casefold()
    assert "şarkıcı" not in response.casefold()


def test_user_correction_is_saved_as_unverified_local_memory(tmp_path):
    app = make_app(tmp_path)
    app.handle("Canan Karatay")

    response = app.handle("Canan Karatay şarkıcı değil")

    notes = app.memory.list_notes()
    assert "doğrulanmamış" in response.casefold()
    assert any("Canan Karatay" in note.text and "şarkıcı değil" in note.text for note in notes)
    assert app.source.calls == ["Canan Karatay"]


def test_saved_correction_is_rechecked_on_the_next_matching_query(tmp_path):
    app = make_app(tmp_path)
    app.handle("Canan Karatay")
    app.handle("Canan Karatay şarkıcı değil")

    response = app.handle("Canan Karatay")

    assert app.source.calls[-1] == "Canan Karatay şarkıcı değil"
    assert "doğrulanmamış" in response.casefold()


def test_default_app_uses_the_free_web_search_chain(tmp_path):
    app = AvenApp(memory_path=tmp_path / "memory.db")

    assert isinstance(app.source, WebSearchSource)


def test_app_uses_device_profile_cache_defaults(tmp_path, monkeypatch):
    monkeypatch.setattr("aven.device_profile.os.cpu_count", lambda: 2)

    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        device_profile_path=tmp_path / "device_profile.json",
    )

    assert app.device_profile.tier == "low"
    assert app.cache_age_seconds == 12 * 60 * 60


def test_source_listing_and_open_command_use_last_research(tmp_path):
    opened = []
    app = make_app(tmp_path, opener=opened.append)
    app.handle("/ara Ankara")

    listing = app.handle("/kaynaklar")
    opened_result = app.handle("/aç 1")

    assert "1. Ankara" in listing
    assert "tr.wikipedia.org" in listing
    assert opened == ["https://tr.wikipedia.org/wiki/Ankara"]
    assert "açılıyor" in opened_result.lower()


def test_history_memory_status_and_help_are_available(tmp_path):
    app = make_app(tmp_path)
    app.handle("/ara Ankara")

    history = app.handle("/geçmiş")
    memory = app.handle("/hafıza")
    status = app.handle("/durum")
    help_text = app.handle("/yardım")

    assert "Kullanıcı:" in history
    assert "1 kayıt" in memory
    assert "Ankara" in status
    assert "/yenile" in help_text


def test_device_commands_use_the_rootless_android_layer(tmp_path):
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        android_tools=FakeAndroidTools(),
    )

    assert app.handle("/cihaz") == "Cihaz durumu hazır"
    assert app.handle("/cihaz wifi") == "Ayar açıldı: wifi"
    assert app.handle("/android titre") == "İşlem: titre"


class FakeAudioTools:
    def action(self, args):
        return f"Ses işlemi: {args}"


def test_music_commands_use_the_termux_audio_layer(tmp_path):
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        audio_tools=FakeAudioTools(),
    )

    assert app.handle("/müzik çal demo.mp3") == "Ses işlemi: çal demo.mp3"


def test_local_note_commands_round_trip_through_sqlite(tmp_path):
    app = make_app(tmp_path)

    saved = app.handle("/not Aven için araştırma fikri")
    listed = app.handle("/notlar")
    note_id = app.memory.list_notes()[0].id
    deleted = app.handle(f"/not-sil {note_id}")

    assert "kaydedildi" in saved.lower()
    assert "araştırma fikri" in listed
    assert "silindi" in deleted.lower()
    assert app.memory.list_notes() == []


def test_empty_note_commands_return_guidance_without_writing(tmp_path):
    app = make_app(tmp_path)

    save_help = app.handle("/not")
    delete_help = app.handle("/not-sil")

    assert "not" in save_help.lower()
    assert "id" in delete_help.lower()
    assert app.memory.list_notes() == []


def test_safe_task_requires_approval_before_opening_directory(tmp_path):
    opened = []
    folder = tmp_path / "workspace"
    folder.mkdir()
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        task_runner=TaskRunner(opener=opened.append),
    )

    proposal = app.handle(f"/görev klasör aç {folder}")
    before_approval = opened.copy()
    approved = app.handle("/onayla")

    assert "onay" in proposal.lower()
    assert before_approval == []
    assert "açılıyor" in approved.lower()
    assert opened == [folder.resolve()]


def test_export_forget_clear_and_refresh_commands(tmp_path):
    app = make_app(tmp_path)
    app.handle("/ara Ankara")
    export_path = tmp_path / "aven sohbet.md"

    export_result = app.handle(f"/aktar {export_path}")
    forget_result = app.handle("/unut Ankara")
    refresh_result = app.handle("/yenile Ankara nedir?")
    clear_result = app.handle("/temizle")

    assert export_path.exists()
    assert "# Aven Sohbeti" in export_path.read_text(encoding="utf-8")
    assert "unutuldu" in forget_result.lower()
    assert "Kaynak: Ankara" in refresh_result
    assert "temizlendi" in clear_result.lower()
