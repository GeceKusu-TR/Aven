from aven.cli import AvenApp
from main import configure_console
from aven.sources import NetworkError, SourceDocument


class FakeSource:
    def __init__(self, documents=None, error=None):
        self.documents = documents or []
        self.error = error
        self.calls = []

    def search(self, query):
        self.calls.append(query)
        if self.error:
            raise self.error
        return self.documents


def make_source():
    return SourceDocument(
        title="Ankara",
        url="https://tr.wikipedia.org/wiki/Ankara",
        text="Ankara, Türkiye'nin başkentidir. Ankara İç Anadolu'dadır.",
    )


def test_local_greeting_does_not_search(tmp_path):
    source = FakeSource([make_source()])
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    response = app.handle("naber")

    assert "yiyim" in response
    assert source.calls == []


def test_merhaba_is_a_local_greeting(tmp_path):
    source = FakeSource([make_source()])
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    response = app.handle("merhaba")

    assert "merhaba" in response.lower()
    assert source.calls == []


def test_greeting_with_assistant_name_stays_local(tmp_path):
    source = FakeSource([make_source()])
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    response = app.handle("merhaba aven")

    assert "merhaba" in response.lower() or "selam" in response.lower()
    assert source.calls == []


def test_time_and_help_are_available_without_web_search(tmp_path):
    source = FakeSource([make_source()])
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    time_response = app.handle("saat kaç?")
    help_response = app.handle("yardım")

    assert ":" in time_response
    assert "yapabilirim" in help_response.lower()
    assert source.calls == []


def test_research_is_cached_after_first_lookup(tmp_path):
    source = FakeSource([make_source()])
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    first = app.handle("/ara Ankara nedir?")
    second = app.handle("/ara Ankara nedir?")

    assert "Kaynak: Ankara" in first
    assert "Yerel hafızadan" in second
    assert len(source.calls) == 1


def test_network_failure_is_explained_without_fabrication(tmp_path):
    source = FakeSource(error=NetworkError("bağlantı yok"))
    app = AvenApp(source=source, memory_path=tmp_path / "memory.db")

    response = app.handle("/ara Ankara nedir?")

    assert "ulaşılamadı" in response.lower()
    assert "uydur" in response.lower()


def test_exit_command_sets_exit_state(tmp_path):
    app = AvenApp(memory_path=tmp_path / "memory.db")

    response = app.handle("çık")

    assert app.should_exit is True
    assert "görüşürüz" in response.lower()


def test_rebuild_command_confirms_from_termux_input(tmp_path):
    answers = iter([""])
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        rebuild_mode_path=tmp_path / "mode_state.json",
        settings_input=lambda _prompt: next(answers),
    )

    response = app.handle("/rebuild")

    assert "REBUILD MODE etkin" in response
    assert app.mode == "rebuild"


def test_rebuild_mode_can_change_local_aven_name(tmp_path):
    answers = iter([""])
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        rebuild_mode_path=tmp_path / "mode_state.json",
        profile_path=tmp_path / "profile.json",
        settings_input=lambda _prompt: next(answers),
    )

    app.handle("/rebuild")
    response = app.handle("/avenad Nova")

    assert "Nova" in response
    assert app.engine_name == "Nova"
    assert app.assistant_name == "Nova"


def test_verified_mode_rejects_local_aven_name_change(tmp_path):
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        profile_path=tmp_path / "profile.json",
    )

    response = app.handle("/avenad Nova")

    assert "REBUILD MODE" in response
    assert app.engine_name == "Aven"


def test_rebuild_help_hides_mode_and_developer_commands(tmp_path):
    app = AvenApp(memory_path=tmp_path / "memory.db")

    help_text = app.handle("/yardım")

    assert "/rebuild" not in help_text
    assert "/dev" not in help_text
    assert "/avenad" not in help_text


def test_rebuild_developer_workspace_is_local_and_bounded(tmp_path):
    answers = iter([""])
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        rebuild_mode_path=tmp_path / "mode_state.json",
        developer_workspace_path=tmp_path / "rebuild",
        settings_input=lambda _prompt: next(answers),
    )

    app.handle("/rebuild")
    created = app.handle("/dev init demo")
    written = app.handle("/dev yaz demo/main.py => print('ok')")
    read = app.handle("/dev oku demo/main.py")

    assert "Proje hazır" in created
    assert "Dosya yazıldı" in written
    assert read == "print('ok')"


def test_console_configuration_requests_utf8():
    class Stream:
        def __init__(self):
            self.options = {}

        def reconfigure(self, **options):
            self.options = options

    stream = Stream()
    configure_console((stream,))

    assert stream.options["encoding"] == "utf-8"
