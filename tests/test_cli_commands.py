from aven.cli import AvenApp
from aven.sources import NetworkError, SourceDocument, WebSearchSource
from aven.tasks import TaskRunner


class FakeSource:
    def __init__(self, error=None):
        self.calls = []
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


def make_app(tmp_path, opener=None):
    return AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        open_url=opener,
    )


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


def test_plain_topic_merges_web_sentences_without_links(tmp_path):
    app = make_app(tmp_path)

    answer = app.handle("Ankara")

    assert app.source.calls == ["Ankara"]
    assert "Kaynak:" not in answer
    assert "http" not in answer.lower()
    assert "başkentidir" in answer
    assert "müzeler bulunur" in answer


def test_normal_question_merges_web_sentences_without_links(tmp_path):
    app = make_app(tmp_path)

    answer = app.handle("Ankara nedir?")

    assert app.source.calls == ["Ankara nedir?"]
    assert "Kaynak:" not in answer
    assert "http" not in answer.lower()
    assert "başkentidir" in answer


def test_web_failure_falls_back_to_a_local_paragraph_without_links(tmp_path):
    app = AvenApp(
        source=FakeSource(error=NetworkError("bağlantı yok")),
        memory_path=tmp_path / "memory.db",
    )

    answer = app.handle("Ankara nedir?")

    assert "Kaynak:" not in answer
    assert "http" not in answer.lower()
    assert answer.count(".") >= 3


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


def test_default_app_uses_the_free_web_search_chain(tmp_path):
    app = AvenApp(memory_path=tmp_path / "memory.db")

    assert isinstance(app.source, WebSearchSource)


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
