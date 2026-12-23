from aven.cli import AvenApp


def make_app(tmp_path):
    return AvenApp(
        memory_path=tmp_path / "memory.db",
        profile_path=tmp_path / "profile.json",
        remote_profile_path=tmp_path / "remote-profile.json",
    )


def test_profile_name_personalizes_greeting_and_persists(tmp_path):
    first = make_app(tmp_path)
    set_name = first.handle("/ad Deniz")

    second = make_app(tmp_path)
    greeting = second.handle("merhaba")
    profile = second.handle("/profil")

    assert "Deniz" in set_name
    assert greeting.strip()
    assert second.dialogue.local_model.user_name == "Deniz"
    assert "Deniz" in profile


def test_custom_reaction_is_used_for_future_messages(tmp_path):
    app = make_app(tmp_path)

    app.handle("/ad Deniz")
    app.handle("/tepki naber => İyiyim {ad}, bugün de hazırım.")
    response = app.handle("naber")
    reactions = app.handle("/tepkiler")

    assert response == "İyiyim Deniz, bugün de hazırım."
    assert "naber" in reactions


def test_natural_language_sets_profile_name(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("Benim adım Deniz")

    assert "Deniz" in response
    assert "Deniz" in app.handle("Bana nasıl hitap ediyorsun?")


def test_natural_language_teaches_a_custom_reaction(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("Naber deyince İyiyim {ad}, bugün hazırım de")

    assert "naber" in response.lower()
    assert app.handle("naber") == "İyiyim arkadaşım, bugün hazırım"


def test_help_teaches_natural_personalization_instead_of_commands(tmp_path):
    app = make_app(tmp_path)

    help_text = app.handle("yardım")

    assert "Benim adım" in help_text
    assert "/ad <isim>" not in help_text


def test_remote_profile_commands_apply_refresh_and_disable(tmp_path):
    app = make_app(tmp_path)
    payload = {"schema": 1, "engine_name": "Aven Core", "assistant_label": "Neto"}
    app.remote_profile_store.fetcher = lambda _: payload.copy()

    assert "kapalı" in app.handle("/githubprofil")
    assert "uygulandı" in app.handle("/githubprofil aç")
    assert app.remote_profile_state.active.assistant_label == "Neto"

    payload["assistant_label"] = "Nora"
    assert "uygulandı" in app.handle("/githubprofil yenile")
    assert app.remote_profile_state.active.assistant_label == "Nora"
    assert app.remote_profile_store.load().active.assistant_label == "Nora"

    assert "Yerel profil korunuyor" in app.handle("/githubprofil kapat")
    assert not app.remote_profile_store.load().enabled
    assert "kapalı" in app.handle("/githubprofil")
