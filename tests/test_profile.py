from aven.profile import (
    PersonalResponseEngine,
    ProfileStore,
    UserProfile,
)


def test_profile_store_round_trips_name_and_custom_replies(tmp_path):
    store = ProfileStore(tmp_path / "profile.json")
    profile = UserProfile(
        name="Deniz",
        custom_replies={"naber": "İyiyim {ad}, teşekkürler."},
        engine_name="Nova",
        assistant_label="Nova",
    )
    store.save(profile)

    loaded = store.load()

    assert loaded.name == "Deniz"
    assert loaded.custom_replies["naber"] == "İyiyim {ad}, teşekkürler."
    assert loaded.engine_name == "Nova"
    assert loaded.assistant_label == "Nova"


def test_personal_response_engine_uses_name_and_custom_trigger():
    profile = UserProfile(
        name="Deniz",
        custom_replies={"naber": "İyiyim {ad}, sen nasılsın?"},
    )
    engine = PersonalResponseEngine(profile)

    assert engine.custom_reply("NABER?") == "İyiyim Deniz, sen nasılsın?"
    assert "Deniz" in engine.greeting(0)
    assert engine.custom_reply("başka") is None


def test_profile_extractors_preserve_turkish_name_and_reaction_phrases():
    assert PersonalResponseEngine.extract_name("Benim adım Deniz.") == "Deniz"
    assert PersonalResponseEngine.extract_reaction_instruction(
        "merhaba deyince hoş geldin de"
    ) == ("merhaba", "hoş geldin")
