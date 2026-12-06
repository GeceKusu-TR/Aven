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
