"""Model-first conversation routing for Aven."""

from __future__ import annotations

from .local_model import LocalModelEngine
from .profile import PersonalResponseEngine
from .router import RouteKind, route_message
from .session import SessionState
from .sources import normalize_text


class DialogueEngine:
    """Send chat to the local Qwen model without canned chat fallbacks."""

    def __init__(
        self,
        personal: PersonalResponseEngine,
        local_model: LocalModelEngine | None = None,
    ) -> None:
        self.personal = personal
        self.local_model = local_model or LocalModelEngine(
            user_name=personal.display_name
        )

    @staticmethod
    def _direct_phrase(message: str) -> str | None:
        clean = " ".join(message.split()).strip(" .!?")
        parts = clean.split()
        if len(parts) < 3 or parts[0].casefold() not in {"bana", "şunu"}:
            return None
        if parts[-1].casefold() not in {"de", "söyle"}:
            return None
        phrase = " ".join(parts[1:-1]).strip()
        return phrase[:300] or None

    def is_direct_phrase(self, message: str) -> bool:
        return self._direct_phrase(message) is not None

    def reply(self, message: str, session: SessionState) -> str | None:
        if not normalize_text(message):
            return None

        direct_phrase = self._direct_phrase(message)
        if direct_phrase is not None:
            return direct_phrase

        route = route_message(message)
        if route.kind in {RouteKind.UTILITY, RouteKind.RESEARCH}:
            return None
        model_reply = self.local_model.reply(message, session)
        if model_reply:
            return model_reply

        return (
            "Aven 9.0 Fast yerel sohbet motoru hazır değil. "
            "İki Qwen GGUF parçasını, llama.cpp çalışma zamanını "
            "ve kullanılabilir belleği kontrol et."
        )
