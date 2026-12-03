from aven.answer import compose_research_answer
from aven.router import RouteKind, route_message
from aven.sources import SourceDocument


def test_wellbeing_message_stays_local():
    route = route_message("NABER?")

    assert route.kind is RouteKind.CONVERSATION
    assert route.intent == "wellbeing"


def test_common_greetings_stay_local():
    route = route_message("Merhaba")

    assert route.kind is RouteKind.CONVERSATION
    assert route.intent == "greeting"


def test_time_and_help_have_local_utility_routes():
    time_route = route_message("Saat kaç?")
    help_route = route_message("yardım")

    assert time_route.kind is RouteKind.UTILITY
    assert time_route.intent == "time"
    assert help_route.kind is RouteKind.UTILITY
    assert help_route.intent == "help"


def test_research_phrase_is_routed_to_web():
    route = route_message("Ankara hakkında bilgi bul")

    assert route.kind is RouteKind.RESEARCH


def test_unknown_message_is_not_sent_to_web_implicitly():
    route = route_message("asdfgh zxcv")

    assert route.kind is RouteKind.UNKNOWN


def test_research_answer_contains_bounded_source_details():
    document = SourceDocument(
        title="Ankara",
        url="https://tr.wikipedia.org/wiki/Ankara",
        text=(
            "Ankara, Türkiye'nin başkentidir. "
            "Şehir İç Anadolu Bölgesi'nde yer alır."
        ),
    )

    answer = compose_research_answer("Ankara'nın başkenti nedir?", document)

    assert "Ankara, Türkiye'nin başkentidir." in answer.text
    assert "Kaynak: Ankara" in answer.text
    assert answer.source_url == document.url
