"""Bounded, deterministic web sources used by Aven."""

from __future__ import annotations

from dataclasses import dataclass, field
from time import time
from typing import Any, Callable, Mapping
from urllib.parse import parse_qs, quote, unquote, urlparse
import re

try:
    import requests
except ModuleNotFoundError:  # Optional until web research is selected.
    requests = None  # type: ignore[assignment]

try:
    from bs4 import BeautifulSoup
except ModuleNotFoundError:  # Optional until web research is selected.
    BeautifulSoup = None  # type: ignore[assignment]


JsonFetcher = Callable[[str, Mapping[str, str]], Mapping[str, Any]]
HtmlFetcher = Callable[[str, Mapping[str, str]], str]


class NetworkError(RuntimeError):
    """Raised when a source cannot be reached or decoded safely."""


@dataclass(frozen=True)
class SourceDocument:
    title: str
    url: str
    text: str
    source: str = "Wikipedia"
    fetched_at: float = field(default_factory=time)


def web_dependencies_available() -> bool:
    return requests is not None and BeautifulSoup is not None


def normalize_text(text: str) -> str:
    """Normalize Turkish casing and whitespace without changing meaning."""

    return " ".join(
        text.replace("İ", "i")
        .replace("I", "ı")
        .casefold()
        .split()
    )


def prepare_search_query(query: str) -> str:
    """Remove common Turkish question wording before web search."""

    prepared = query.strip()
    fillers = (
        "hakkında bilgi bul",
        "hakkında bilgi ver",
        "bilgi bul",
        "bilgi ver",
        "nasıl çalışır",
        "ne demek",
        "ne zaman",
        "araştır",
        "kimdir",
        "nedir",
    )
    for filler in fillers:
        prepared = re.sub(
            re.escape(filler), " ", prepared, flags=re.IGNORECASE
        )
    prepared = re.sub("[?!.,:;]", " ", prepared)
    return " ".join(prepared.split()) or query.strip()


def _terms(text: str) -> list[str]:
    return re.findall(r"[0-9a-zçğıöşü]+", normalize_text(text))


SEARCH_STOPWORDS = {
    "bir",
    "bu",
    "de",
    "ile",
    "için",
    "mi",
    "mı",
    "mu",
    "mü",
    "ne",
    "nedir",
    "nasıl",
    "nerede",
    "hangi",
    "hakkında",
    "bilgi",
    "ver",
}

TURKISH_MARKERS = frozenset(
    {
        "arasında",
        "başka",
        "bilgi",
        "bir",
        "bu",
        "de",
        "diğer",
        "için",
        "ile",
        "kısa",
        "konu",
        "olan",
        "olarak",
        "sağlar",
        "şekilde",
        "türkiye",
        "üzerine",
        "ve",
    }
)


def _looks_turkish(text: str) -> bool:
    """Reject obvious non-Turkish snippets from automatic Turkish search."""

    tokens = _terms(text)
    if not tokens:
        return False
    marker_hits = sum(token in TURKISH_MARKERS for token in tokens)
    special_letters = sum(char in "çğıöşü" for char in normalize_text(text))
    return marker_hits >= 1 or special_letters >= 2


def _is_turkish_document(document: SourceDocument) -> bool:
    # The Wikipedia provider is explicitly the Turkish Wikipedia endpoint.
    if normalize_text(document.source) == "wikipedia":
        return True
    return _looks_turkish(f"{document.title} {document.text}")


def _query_terms(query: str) -> set[str]:
    return {
        term
        for term in _terms(prepare_search_query(query))
        if term not in SEARCH_STOPWORDS
    }


def rank_documents(query: str, documents: list[SourceDocument]) -> list[SourceDocument]:
    """Rank sources by deterministic title/body overlap with the query."""

    query_terms = _query_terms(query)
    if not query_terms:
        return []

    ranked: list[tuple[int, int, SourceDocument]] = []
    for index, document in enumerate(documents):
        title_terms = set(_terms(document.title))
        body_terms = set(_terms(document.text))
        title_score = len(query_terms & title_terms)
        body_score = len(query_terms & body_terms)
        score = title_score * 3 + body_score
        if score > 0:
            ranked.append((score, -index, document))

    ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [document for _, _, document in ranked]


def _plain_text(value: str) -> str:
    if BeautifulSoup is None:
        return " ".join(re.sub(r"<[^>]+>", " ", value).split())
    soup = BeautifulSoup(value, "html.parser")
    for node in soup(["script", "style", "noscript"]):
        node.decompose()
    return " ".join(soup.get_text(" ", strip=True).split())


def extract_relevant_sentences(
    text: str, query: str, limit: int = 3, *, require_match: bool = False
) -> list[str]:
    """Return the highest-scoring source sentences in deterministic order."""

    if limit <= 0:
        return []

    plain = _plain_text(text)
    candidates = [
        part.strip()
        for part in re.split(r"(?<=[.!?])\s+|\n+", plain)
        if part.strip()
    ]
    query_terms = {
        term
        for term in _terms(query)
        if term not in {"ve", "bir", "ile", "için", "hakkında", "bilgi", "ver"}
    }

    scored: list[tuple[int, int, str]] = []
    for index, sentence in enumerate(candidates):
        sentence_terms = set(_terms(sentence))
        score = len(query_terms & sentence_terms)
        scored.append((score, index, sentence))

    scored.sort(key=lambda item: (-item[0], item[1]))
    if require_match and (not scored or scored[0][0] == 0):
        return []
    return [sentence for _, _, sentence in scored[:limit]]


class WikipediaSource:
    """Fetch Turkish Wikipedia search results with strict size limits."""

    search_url = "https://tr.wikipedia.org/w/api.php"
    summary_url = "https://tr.wikipedia.org/api/rest_v1/page/summary/"

    def __init__(
        self,
        *,
        fetch_json: JsonFetcher | None = None,
        session: requests.Session | None = None,
        timeout: float = 8.0,
        max_results: int = 3,
        max_chars: int = 6000,
    ) -> None:
        if requests is None:
            raise NetworkError(
                "Web bileşeni kurulu değil. Kurulum sihirbazından web araştırmasını seç."
            )
        self.timeout = timeout
        self.max_results = max(1, max_results)
        self.max_chars = max(1, max_chars)
        self._session = session or requests.Session()
        self._session.headers.update(
            {
                "User-Agent": "Aven/0.1 (local Turkish research assistant)",
                "Accept": "application/json",
            }
        )
        self._fetch_json = fetch_json or self._request_json

    def _request_json(
        self, url: str, params: Mapping[str, str]
    ) -> Mapping[str, Any]:
        try:
            response = self._session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            payload = response.json()
        except requests.Timeout as exc:
            raise NetworkError("İnternet isteği zaman aşımına uğradı.") from exc
        except (requests.RequestException, ValueError) as exc:
            raise NetworkError("İnternet kaynağı okunamadı.") from exc

        if not isinstance(payload, Mapping):
            raise NetworkError("İnternet kaynağından geçersiz veri geldi.")
        return payload

    def _fetch(self, url: str, params: Mapping[str, str]) -> Mapping[str, Any]:
        try:
            payload = self._fetch_json(url, params)
        except NetworkError:
            raise
        except requests.Timeout as exc:
            raise NetworkError("İnternet isteği zaman aşımına uğradı.") from exc
        except requests.RequestException as exc:
            raise NetworkError("İnternet kaynağı okunamadı.") from exc

        if not isinstance(payload, Mapping):
            raise NetworkError("İnternet kaynağından geçersiz veri geldi.")
        return payload

    def search(self, query: str) -> list[SourceDocument]:
        if not query.strip():
            return []

        search_query = prepare_search_query(query)
        result = self._fetch(
            self.search_url,
            {
                "action": "query",
                "list": "search",
                "srsearch": search_query,
                "format": "json",
                "utf8": "1",
                "srlimit": str(self.max_results),
            },
        )
        rows = result.get("query", {}).get("search", [])
        if not isinstance(rows, list):
            return []

        documents: list[SourceDocument] = []
        for row in rows[: self.max_results]:
            if not isinstance(row, Mapping):
                continue
            title = str(row.get("title", "")).strip()
            if not title:
                continue

            summary_url = self.summary_url + quote(title.replace(" ", "_"))
            summary = self._fetch(summary_url, {})
            text_value = summary.get("extract") or summary.get("description") or ""
            text = _plain_text(str(text_value))[: self.max_chars].strip()
            if not text:
                continue

            urls = summary.get("content_urls", {})
            desktop = urls.get("desktop", {}) if isinstance(urls, Mapping) else {}
            url = desktop.get("page") if isinstance(desktop, Mapping) else None
            if not url:
                url = "https://tr.wikipedia.org/wiki/" + quote(
                    title.replace(" ", "_")
                )

            documents.append(
                SourceDocument(
                    title=title,
                    url=str(url),
                    text=text,
                )
            )
        return documents


class DuckDuckGoSource:
    """Fetch public search-result snippets without an API key."""

    search_url = "https://html.duckduckgo.com/html/"

    def __init__(
        self,
        *,
        fetch_html: HtmlFetcher | None = None,
        session: requests.Session | None = None,
        timeout: float = 8.0,
        max_results: int = 5,
        max_chars: int = 4000,
    ) -> None:
        if requests is None:
            raise NetworkError(
                "Web bileşeni kurulu değil. Kurulum sihirbazından web araştırmasını seç."
            )
        self.timeout = timeout
        self.max_results = max(1, max_results)
        self.max_chars = max(1, max_chars)
        self._session = session or requests.Session()
        self._session.headers.update(
            {
                "User-Agent": "Aven/0.2 (local Turkish research assistant)",
                "Accept": "text/html,application/xhtml+xml",
            }
        )
        self._fetch_html = fetch_html or self._request_html

    def _request_html(self, url: str, params: Mapping[str, str]) -> str:
        try:
            response = self._session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.text
        except requests.Timeout as exc:
            raise NetworkError("İnternet isteği zaman aşımına uğradı.") from exc
        except requests.RequestException as exc:
            raise NetworkError("Web araması okunamadı.") from exc

    @staticmethod
    def _result_url(href: str) -> str:
        parsed = urlparse(href)
        if parsed.path == "/l/":
            target = parse_qs(parsed.query).get("uddg", [""])[0]
            if target:
                return unquote(target)
        return href

    def search(self, query: str) -> list[SourceDocument]:
        if not query.strip():
            return []

        html = self._fetch_html(
            self.search_url,
            {"q": prepare_search_query(query), "kl": "tr-tr"},
        )
        soup = BeautifulSoup(html, "html.parser")
        documents: list[SourceDocument] = []
        for item in soup.select(".result")[: self.max_results]:
            link = item.select_one("a.result__a")
            if link is None:
                continue
            title = link.get_text(" ", strip=True)
            url = self._result_url(str(link.get("href", "")).strip())
            snippet_node = item.select_one(".result__snippet")
            snippet = (
                snippet_node.get_text(" ", strip=True)
                if snippet_node is not None
                else title
            )
            if not title or not url or not snippet:
                continue
            documents.append(
                SourceDocument(
                    title=title,
                    url=url,
                    text=_plain_text(snippet)[: self.max_chars].strip(),
                    source="DuckDuckGo",
                )
            )
        return documents


class WebSearchSource:
    """Try several free web providers in order until one returns sources."""

    def __init__(
        self,
        providers: tuple[Any, ...] | None = None,
        *,
        max_results: int = 5,
    ) -> None:
        bounded_results = max(1, int(max_results))
        if providers is not None:
            self.providers = providers
        elif web_dependencies_available():
            self.providers = (
                DuckDuckGoSource(max_results=bounded_results),
                WikipediaSource(max_results=bounded_results),
            )
        else:
            self.providers = ()

    def search(self, query: str) -> list[SourceDocument]:
        if not self.providers:
            raise NetworkError(
                "Web bileşeni kurulu değil. Kurulum sihirbazından web araştırmasını seç."
            )
        errors: list[NetworkError] = []
        documents: list[SourceDocument] = []
        successful = False
        for provider in self.providers:
            try:
                provider_documents = provider.search(query)
                successful = True
            except NetworkError as exc:
                errors.append(exc)
                continue
            documents.extend(
                document
                for document in provider_documents
                if _is_turkish_document(document)
            )
        ranked = rank_documents(query, documents)
        if ranked:
            return ranked
        if errors and not successful:
            raise NetworkError("Ücretsiz web kaynaklarına ulaşılamadı.")
        return []

    def read_url(
        self,
        url: str,
        *,
        fetch_html: Callable[[str], str] | None = None,
        max_chars: int = 8000,
    ) -> SourceDocument:
        """Read one public HTML page without exposing scripts to the answer layer."""

        parsed = urlparse(url.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise NetworkError("Yalnızca http:// veya https:// URL'leri okunabilir.")
        if parsed.username or parsed.password:
            raise NetworkError("Kullanıcı adı ve parola içeren URL okunamaz.")
        if max_chars <= 0:
            raise NetworkError("Sayfa metin sınırı pozitif olmalı.")

        final_url = url.strip()
        if fetch_html is not None:
            html = fetch_html(final_url)
        else:
            if requests is None:
                raise NetworkError(
                    "Web bileşeni kurulu değil. Kurulum sihirbazından web araştırmasını seç."
                )
            try:
                response = requests.get(
                    final_url,
                    headers={"User-Agent": "Aven/10.0 (local Turkish research assistant)"},
                    timeout=8,
                    allow_redirects=True,
                )
                response.raise_for_status()
                if len(response.history) > 3:
                    raise NetworkError("Çok fazla yönlendirme olduğu için sayfa durduruldu.")
                final_url = response.url
                html = response.text[:1_000_000]
            except NetworkError:
                raise
            except requests.Timeout as exc:
                raise NetworkError("Sayfa isteği zaman aşımına uğradı.") from exc
            except requests.RequestException as exc:
                raise NetworkError("Sayfa okunamadı.") from exc

        if not isinstance(html, str) or not html.strip():
            raise NetworkError("Sayfa boş veya metin olarak okunamadı.")
        text = _plain_text(html[:1_000_000])[:max_chars].strip()
        if not text:
            raise NetworkError("Sayfada okunabilir metin bulunamadı.")

        title = ""
        if BeautifulSoup is not None:
            soup = BeautifulSoup(html[:1_000_000], "html.parser")
            title_node = soup.find("title")
            title = title_node.get_text(" ", strip=True) if title_node else ""
        title = title or parsed.netloc
        return SourceDocument(
            title=title[:200],
            url=final_url,
            text=text,
            source="Web",
        )
