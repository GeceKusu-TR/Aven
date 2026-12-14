import requests
import pytest

from aven.sources import (
    NetworkError,
    DuckDuckGoSource,
    SourceDocument,
    WebSearchSource,
    WikipediaSource,
    extract_relevant_sentences,
)


def test_wikipedia_search_builds_turkish_source_document():
    def fetch_json(url, params):
        if params.get("list") == "search":
            return {"query": {"search": [{"title": "Ankara"}]}}
        return {
            "title": "Ankara",
            "extract": "Ankara, Türkiye'nin başkentidir. Şehir İç Anadolu Bölgesi'ndedir.",
            "content_urls": {
                "desktop": {"page": "https://tr.wikipedia.org/wiki/Ankara"}
            },
        }

    documents = WikipediaSource(fetch_json=fetch_json, max_results=1).search("Ankara")

    assert len(documents) == 1
    assert documents[0].title == "Ankara"
    assert documents[0].url.endswith("/Ankara")
    assert "başkentidir" in documents[0].text


def test_extraction_removes_markup_and_ranks_matching_sentences():
    html = (
        "<p>Ankara Türkiye'nin <b>başkentidir.</b></p>"
        "<script>gizli kod</script>"
        "<p>Şehir İç Anadolu Bölgesi'ndedir.</p>"
    )

    sentences = extract_relevant_sentences(html, "Ankara başkent", limit=2)

    assert len(sentences) == 2
    assert "gizli kod" not in " ".join(sentences)
    assert sentences[0].startswith("Ankara")


def test_source_text_is_bounded():
    def fetch_json(url, params):
        if params.get("list") == "search":
            return {"query": {"search": [{"title": "Konu"}]}}
        return {
            "title": "Konu",
            "extract": "A" * 500,
            "content_urls": {"desktop": {"page": "https://example.test/konu"}},
        }

    document = WikipediaSource(
        fetch_json=fetch_json, max_results=1, max_chars=120
    ).search("Konu")[0]

    assert len(document.text) <= 120


def test_timeout_is_reported_as_network_error():
    def fetch_json(url, params):
        raise requests.Timeout("slow")

    with pytest.raises(NetworkError, match="zaman"):
        WikipediaSource(fetch_json=fetch_json).search("Ankara")


def test_wikipedia_requests_identify_aven_client():
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"ok": True}

    class Session:
        def __init__(self):
            self.headers = {}

        def get(self, url, params, timeout):
            return Response()

    session = Session()
    WikipediaSource(session=session)._request_json("https://example.test", {})

    assert session.headers["User-Agent"].startswith("Aven/")


def test_research_wording_is_removed_from_wikipedia_query():
    captured = {}

    def fetch_json(url, params):
        if params.get("list") == "search":
            captured["query"] = params["srsearch"]
            return {"query": {"search": [{"title": "Ankara"}]}}
        return {
            "title": "Ankara",
            "extract": "Ankara, Türkiye'nin başkentidir.",
            "content_urls": {"desktop": {"page": "https://example.test/ankara"}},
        }

    WikipediaSource(fetch_json=fetch_json, max_results=1).search("Ankara nedir?")

    assert captured["query"] == "Ankara"


def test_duckduckgo_html_source_extracts_result_snippets():
    html = """
    <div class="result">
      <a class="result__a" href="https://example.test/netops">NetOps</a>
      <a class="result__snippet">NetOps cihaz ve otomasyon yönetimi aracıdır.</a>
    </div>
    """

    source = DuckDuckGoSource(
        fetch_html=lambda url, params: html,
        max_results=1,
    )

    documents = source.search("NetOps nedir?")

    assert len(documents) == 1
    assert documents[0].title == "NetOps"
    assert documents[0].url == "https://example.test/netops"
    assert "otomasyon" in documents[0].text


def test_web_search_source_uses_the_next_provider_when_first_has_no_result():
    class EmptySource:
        def search(self, query):
            return []

    class FixedSource:
        def search(self, query):
            return [
                SourceDocument(
                    title="Sonuç",
                    url="https://example.test/sonuc",
                    text="Aranan konu hakkında kısa bilgi.",
                )
            ]

    documents = WebSearchSource((EmptySource(), FixedSource())).search("konu")

    assert documents[0].title == "Sonuç"


def test_web_search_source_ranks_relevant_results_across_providers():
    class FirstSource:
        def search(self, query):
            return [
                SourceDocument(
                    title="Nerede - YouTube",
                    url="https://example.test/video",
                    text="Müzik videosu ve sanatçı bilgileri.",
                    source="DuckDuckGo",
                )
            ]

    class SecondSource:
        def search(self, query):
            return [
                SourceDocument(
                    title="Toros Dağları",
                    url="https://example.test/toros",
                    text="Toros Dağları Türkiye'nin güneyindedir.",
                    source="Wikipedia",
                )
            ]

    documents = WebSearchSource((FirstSource(), SecondSource())).search(
        "Toros Dağları nerede"
    )

    assert documents[0].title == "Toros Dağları"


def test_web_search_source_drops_obvious_english_results_for_turkish_search():
    class EnglishSource:
        def search(self, query):
            return [
                SourceDocument(
                    title="Computer networking basics",
                    url="https://example.test/networking",
                    text="Computer networking allows devices to communicate with each other.",
                    source="DuckDuckGo",
                )
            ]

    class TurkishSource:
        def search(self, query):
            return [
                SourceDocument(
                    title="Ağ iletişimi",
                    url="https://example.test/ag-iletisimi",
                    text="Ağ iletişimi, cihazların veri alışverişi yapmasını sağlar.",
                    source="Wikipedia",
                )
            ]

    documents = WebSearchSource((EnglishSource(), TurkishSource())).search("ağ iletişimi")

    assert documents[0].title == "Ağ iletişimi"
    assert all("computer networking" not in document.text.casefold() for document in documents)


def test_web_search_can_report_an_uninstalled_optional_web_component(monkeypatch):
    import aven.sources as sources

    monkeypatch.setattr(sources, "requests", None)
    monkeypatch.setattr(sources, "BeautifulSoup", None)

    source = sources.WebSearchSource()

    with pytest.raises(NetworkError, match="Web bileşeni"):
        source.search("Ankara")


def test_web_search_source_reads_a_page_without_scripts_or_styles():
    source = WebSearchSource(providers=())
    html = """
    <html><head><title>NetOps rehberi</title><style>gizli</style></head>
    <body><h1>NetOps</h1><p>DNS ve port kontrolü yapılır.</p>
    <script>alert('gizli')</script><p>İkinci bölüm burada.</p></body></html>
    """

    document = source.read_url(
        "https://example.test/rehber",
        fetch_html=lambda url: html,
    )

    assert document.title == "NetOps rehberi"
    assert "DNS ve port kontrolü yapılır." in document.text
    assert "gizli" not in document.text
    assert document.source == "Web"


def test_web_search_source_rejects_non_http_page_urls():
    source = WebSearchSource(providers=())

    with pytest.raises(NetworkError):
        source.read_url("file:///etc/passwd", fetch_html=lambda url: "no")


def test_search_helpers_handle_empty_queries_and_rank_ties_stably():
    from aven.sources import normalize_text, prepare_search_query, rank_documents

    assert normalize_text("  İSTANBUL  VE   IĞDIR ") == "istanbul ve ığdır"
    assert prepare_search_query("Ankara nedir?") == "Ankara"
    assert prepare_search_query("nedir") == "nedir"
    assert rank_documents("ne mi?", [
        SourceDocument("A", "https://a.test", "x"),
    ]) == []

    first = SourceDocument("Ankara", "https://a.test", "Başkent")
    second = SourceDocument("Ankara", "https://b.test", "Başkent")
    assert rank_documents("Ankara başkent", [first, second]) == [first, second]


def test_turkish_detector_accepts_markers_or_diacritics_and_rejects_empty():
    from aven.sources import _is_turkish_document, _looks_turkish

    assert not _looks_turkish("123 !!!")
    assert _looks_turkish("Türkiye")
    assert _looks_turkish("çok güzel")
    assert not _looks_turkish("plain english words")
    assert _is_turkish_document(SourceDocument("English", "https://x", "English", "Wikipedia"))
    assert not _is_turkish_document(SourceDocument("Computer", "https://x", "Networking devices", "Web"))


def test_plain_text_fallback_without_beautifulsoup(monkeypatch):
    import aven.sources as sources

    monkeypatch.setattr(sources, "BeautifulSoup", None)
    assert sources._plain_text("<p>Bir <b>konu</b></p>") == "Bir konu"


def test_sentence_extraction_supports_nonpositive_limit_and_unmatched_query():
    assert extract_relevant_sentences("İlk cümle. İkinci cümle.", "yok", limit=1) == ["İlk cümle."]
    assert extract_relevant_sentences("Bir cümle.", "bir", limit=0) == []


def test_wikipedia_requires_optional_requests_dependency(monkeypatch):
    import aven.sources as sources

    monkeypatch.setattr(sources, "requests", None)
    with pytest.raises(NetworkError, match="Web bileşeni"):
        WikipediaSource()


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (requests.Timeout("slow"), "zaman aşımına"),
        (requests.ConnectionError("offline"), "kaynağı okunamadı"),
        (ValueError("bad json"), "kaynağı okunamadı"),
    ],
)
def test_wikipedia_request_json_normalizes_transport_and_decode_errors(error, message):
    class Response:
        def raise_for_status(self):
            if isinstance(error, requests.RequestException):
                raise error

        def json(self):
            raise error

    class Session:
        headers = {}

        def get(self, *args, **kwargs):
            return Response()

    source = WikipediaSource(session=Session())
    with pytest.raises(NetworkError, match=message):
        source._request_json("https://example.test", {})


def test_wikipedia_request_json_rejects_non_mapping_payload():
    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return ["not", "an", "object"]

    class Session:
        headers = {}

        def get(self, *args, **kwargs):
            return Response()

    with pytest.raises(NetworkError, match="geçersiz veri"):
        WikipediaSource(session=Session())._request_json("https://example.test", {})


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (requests.Timeout("slow"), "zaman aşımına"),
        (requests.ConnectionError("offline"), "kaynağı okunamadı"),
    ],
)
def test_wikipedia_fetch_normalizes_transport_errors(failure, message):
    def fetch_json(url, params):
        raise failure

    with pytest.raises(NetworkError, match=message):
        WikipediaSource(fetch_json=fetch_json)._fetch("https://example.test", {})


def test_wikipedia_fetch_rejects_invalid_provider_payload_and_preserves_network_error():
    with pytest.raises(NetworkError, match="geçersiz veri"):
        WikipediaSource(fetch_json=lambda *_: [])._fetch("https://example.test", {})

    expected = NetworkError("provider failure")

    def fail(*_):
        raise expected

    with pytest.raises(NetworkError, match="provider failure"):
        WikipediaSource(fetch_json=fail)._fetch("https://example.test", {})


def test_wikipedia_search_skips_invalid_rows_and_empty_summaries_and_uses_fallback_url():
    def fetch_json(url, params):
        if params.get("list") == "search":
            return {
                "query": {
                    "search": [
                        None,
                        {"title": "   "},
                        {"title": "Ankara / Tarih"},
                        {"title": "Boş"},
                    ]
                }
            }
        if "Bo%C5%9F" in url:
            return {"extract": ""}
        return {"description": "<p>Türkiye için kısa bilgi.</p>", "content_urls": []}

    docs = WikipediaSource(fetch_json=fetch_json, max_results=10).search("Ankara")
    assert len(docs) == 1
    assert docs[0].title == "Ankara / Tarih"
    assert docs[0].url.endswith("Ankara_/_Tarih")
    assert docs[0].text == "Türkiye için kısa bilgi."


def test_wikipedia_search_handles_non_list_results_and_blank_query():
    source = WikipediaSource(fetch_json=lambda *_: {"query": {"search": "bad"}})
    assert source.search("   ") == []
    assert source.search("Ankara") == []


def test_duckduckgo_requires_optional_requests_dependency(monkeypatch):
    import aven.sources as sources

    monkeypatch.setattr(sources, "requests", None)
    with pytest.raises(NetworkError, match="Web bileşeni"):
        DuckDuckGoSource()


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (requests.Timeout("slow"), "zaman aşımına"),
        (requests.ConnectionError("offline"), "Web araması okunamadı"),
    ],
)
def test_duckduckgo_request_html_normalizes_errors(failure, message):
    class Response:
        text = "unused"

        def raise_for_status(self):
            raise failure

    class Session:
        headers = {}

        def get(self, *args, **kwargs):
            return Response()

    with pytest.raises(NetworkError, match=message):
        DuckDuckGoSource(session=Session())._request_html("https://example.test", {})


def test_duckduckgo_request_html_success_uses_session():
    class Response:
        text = "<main>Türkiye</main>"
        def raise_for_status(self):
            pass
    class Session:
        headers = {}
        def get(self, *args, **kwargs):
            return Response()
    source = DuckDuckGoSource(session=Session())
    assert "Türkiye" in source._request_html("https://example.test", {})


def test_duckduckgo_result_url_unwraps_redirects_and_preserves_other_urls():
    from aven.sources import DuckDuckGoSource

    assert DuckDuckGoSource._result_url("/l/?uddg=https%3A%2F%2Fexample.test%2Fa") == "https://example.test/a"
    assert DuckDuckGoSource._result_url("/l/?other=1") == "/l/?other=1"
    assert DuckDuckGoSource._result_url("https://example.test/direct") == "https://example.test/direct"


def test_duckduckgo_search_skips_bad_results_and_uses_title_when_snippet_missing():
    html = """
    <div class="result"><span>no result link</span></div>
    <div class="result"><a class="result__a" href="">   </a></div>
    <div class="result"><a class="result__a" href="https://example.test/a">Türkiye rehberi</a></div>
    <div class="result"><a class="result__a" href="https://example.test/b">İkinci rehber</a></div>
    <div class="result"><a class="result__a" href="https://example.test/c">Boş özet</a>
      <div class="result__snippet">   </div></div>
    """
    docs = DuckDuckGoSource(fetch_html=lambda *_: html).search("Türkiye")
    assert [doc.title for doc in docs] == ["Türkiye rehberi", "İkinci rehber"]
    assert docs[0].text == docs[0].title
    assert docs[1].text == docs[1].title
    assert DuckDuckGoSource(fetch_html=lambda *_: "<p>no results</p>").search("x") == []
    assert DuckDuckGoSource(fetch_html=lambda *_: "ignored").search(" ") == []


def test_web_search_initialization_clamps_results_and_can_have_no_providers(monkeypatch):
    import aven.sources as sources

    monkeypatch.setattr(sources, "requests", None)
    monkeypatch.setattr(sources, "BeautifulSoup", None)
    search = WebSearchSource(max_results=0)
    assert search.providers == ()
    with pytest.raises(NetworkError, match="Web bileşeni"):
        search.search("test")
    assert WebSearchSource(providers=()).providers == ()


def test_web_search_raises_only_when_every_provider_fails():
    class Broken:
        def search(self, query):
            raise NetworkError("offline")

    with pytest.raises(NetworkError, match="ulaşılamadı"):
        WebSearchSource((Broken(),)).search("Ankara")

    class Empty:
        def search(self, query):
            return []

    assert WebSearchSource((Broken(), Empty())).search("Ankara") == []


@pytest.mark.parametrize("url", ["ftp://example.test/a", "https://user:pass@example.test/a", "https://example.test/a"])
def test_read_url_rejects_credentials_and_nonpositive_limits(url):
    source = WebSearchSource(providers=())
    if "user:pass" in url:
        with pytest.raises(NetworkError, match="Kullanıcı adı"):
            source.read_url(url, fetch_html=lambda _: "body")
    elif url.startswith("ftp"):
        with pytest.raises(NetworkError, match="Yalnızca"):
            source.read_url(url, fetch_html=lambda _: "body")
    else:
        with pytest.raises(NetworkError, match="sınırı"):
            source.read_url(url, fetch_html=lambda _: "body", max_chars=0)


@pytest.mark.parametrize("html", ["", "  ", "<html><script>only script</script></html>"])
def test_read_url_rejects_empty_or_unreadable_html(html):
    with pytest.raises(NetworkError):
        WebSearchSource(providers=()).read_url(
            "https://example.test/path", fetch_html=lambda _: html
        )


def test_read_url_uses_host_when_page_has_no_title_and_truncates_text():
    document = WebSearchSource(providers=()).read_url(
        "https://example.test/path",
        fetch_html=lambda _: "<p>Türkiye için içerik.</p>",
        max_chars=5,
    )
    assert document.title == "example.test"
    assert document.text == "Türki"


@pytest.mark.parametrize(
    ("history_count", "error"),
    [(4, None), (0, requests.Timeout("slow")), (0, requests.ConnectionError("offline"))],
)
def test_read_url_default_transport_handles_redirect_and_network_failures(monkeypatch, history_count, error):
    import aven.sources as sources

    class Response:
        history = [object()] * history_count
        url = "https://redirected.test/page"
        text = "<title>Yönlendirildi</title><p>Türkiye bilgisi.</p>"

        def raise_for_status(self):
            if error is not None:
                raise error

    def get(*args, **kwargs):
        return Response()

    monkeypatch.setattr(sources.requests, "get", get)
    source = WebSearchSource(providers=())
    if history_count > 3:
        with pytest.raises(NetworkError, match="yönlendirme"):
            source.read_url("https://example.test", max_chars=100)
    else:
        with pytest.raises(NetworkError):
            source.read_url("https://example.test", max_chars=100)


def test_read_url_default_transport_accepts_redirect_and_rejects_missing_requests(monkeypatch):
    import aven.sources as sources

    class Response:
        history = []
        url = "https://redirected.test/page"
        text = "<title>Yeni adres</title><p>Türkiye için bilgi.</p>"

        def raise_for_status(self):
            pass

    monkeypatch.setattr(sources.requests, "get", lambda *a, **k: Response())
    doc = WebSearchSource(providers=()).read_url("https://example.test", max_chars=100)
    assert doc.url == "https://redirected.test/page"
    assert doc.title == "Yeni adres"

    monkeypatch.setattr(sources, "requests", None)
    with pytest.raises(NetworkError, match="Web bileşeni"):
        WebSearchSource(providers=()).read_url("https://example.test")
