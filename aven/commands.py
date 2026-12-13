"""Explicit terminal command parsing for Aven."""

from __future__ import annotations

from dataclasses import dataclass

from .sources import normalize_text


@dataclass(frozen=True)
class Command:
    name: str
    args: str
    raw: str
    key: str = ""


ALIASES = {
    "ara": "research",
    "arastir": "research",
    "research": "research",
    "karşılaştır": "compare",
    "karsilastir": "compare",
    "compare": "compare",
    "yenile": "refresh",
    "refresh": "refresh",
    "kaynak": "sources",
    "kaynaklar": "sources",
    "sources": "sources",
    "ac": "open",
    "aç": "open",
    "open": "open",
    "oku": "read_url",
    "read": "read_url",
    "net": "netops",
    "netops": "netops",
    "dosya": "files",
    "file": "files",
    "doctor": "doctor",
    "tanı": "doctor",
    "tani": "doctor",
    "eklenti": "plugins",
    "plugin": "plugins",
    "plugins": "plugins",
    "gecmis": "history",
    "geçmiş": "history",
    "history": "history",
    "aktar": "export",
    "export": "export",
    "hafiza": "memory",
    "hafıza": "memory",
    "memory": "memory",
    "hatırlat": "reminder",
    "hatirlat": "reminder",
    "reminder": "reminder",
    "not": "note",
    "note": "note",
    "notlar": "notes",
    "notes": "notes",
    "not-sil": "delete_note",
    "notsil": "delete_note",
    "note-delete": "delete_note",
    "görev": "task",
    "gorev": "task",
    "task": "task",
    "onayla": "approve",
    "approve": "approve",
    "reddet": "reject",
    "reject": "reject",
    "unut": "forget",
    "forget": "forget",
    "temizle": "clear",
    "clear": "clear",
    "durum": "status",
    "status": "status",
    "yardim": "help",
    "yardım": "help",
    "help": "help",
    "cik": "exit",
    "çık": "exit",
    "exit": "exit",
    "quit": "exit",
    "yeni": "new",
    "new": "new",
    "profil": "profile",
    "profile": "profile",
    "ad": "set_name",
    "name": "set_name",
    "avenad": "set_engine_name",
    "motorad": "set_engine_name",
    "motoradı": "set_engine_name",
    "engine": "set_engine_name",
    "tepki": "set_reply",
    "reply": "set_reply",
    "tepkiler": "list_replies",
    "replies": "list_replies",
    "öğret": "teach",
    "ogret": "teach",
    "teach": "teach",
    "ayarlar": "settings",
    "settings": "settings",
    "güncelle": "update",
    "guncelle": "update",
    "update": "update",
    "githubprofil": "remote_profile",
    "uzakprofil": "remote_profile",
    "remoteprofile": "remote_profile",
    "remote-profile": "remote_profile",
    "profile-sync": "remote_profile",
    "mod": "mode",
    "mode": "mode",
    "rebuild": "mode",
    "dev": "developer",
    "geliştir": "developer",
    "gelistir": "developer",
    "developer": "developer",
    "link": "link",
    "bağlantı": "link",
    "cihaz": "device",
    "android": "device",
    "telefon": "device",
    "pil": "battery",
    "batarya": "battery",
    "ses": "audio",
    "audio": "audio",
    "müzik": "audio",
    "muzik": "audio",
    "şarkı": "audio",
    "sarki": "audio",
}


def parse_command(text: str) -> Command:
    raw = (text or "").strip()
    if not raw.startswith("/"):
        return Command(name="", args=raw, raw=raw)

    parts = raw[1:].split(maxsplit=1)
    key = normalize_text(parts[0]) if parts else ""
    return Command(
        name=ALIASES.get(key, "unknown"),
        args=parts[1].strip() if len(parts) == 2 else "",
        raw=raw,
        key=key,
    )
