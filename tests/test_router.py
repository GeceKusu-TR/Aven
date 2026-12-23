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


def test_combined_greeting_and_wellbeing_stays_local():
    route = route_message("Merhaba, nasılsın?")

    assert route.kind is RouteKind.CONVERSATION
    assert route.intent == "wellbeing"


def test_calling_aven_stays_local_instead_of_searching_the_web():
    route = route_message("Aven")

    assert route.kind is RouteKind.CONVERSATION
    assert route.intent == "greeting"


def test_time_and_help_have_local_utility_routes():
    time_route = route_message("Saat kaç?")
    help_route = route_message("yardım")

    assert time_route.kind is RouteKind.UTILITY
    assert time_route.intent == "time"
    assert help_route.kind is RouteKind.UTILITY
    assert help_route.intent == "help"


def test_common_device_requests_use_local_utility_routes():
    device_route = route_message("telefon durumu")
    battery_route = route_message("telefonumun pili kaç")

    assert device_route.kind is RouteKind.UTILITY
    assert device_route.intent == "device"
    assert battery_route.kind is RouteKind.UTILITY
    assert battery_route.intent == "battery"


def test_music_list_phrases_stay_local():
    for message in ("şarkı çal", "çalan şarkı", "müzik listesi"):
        route = route_message(message)

        assert route.kind is RouteKind.UTILITY
        assert route.intent == "audio"


def test_research_phrase_is_routed_to_web():
    route = route_message("Ankara hakkında bilgi bul")

    assert route.kind is RouteKind.RESEARCH


def test_short_person_or_place_name_is_routed_to_web():
    for message in ("Canan Karatay", "cengiz kurtoğlu", "Ankara Türkiye"):
        assert route_message(message).kind is RouteKind.RESEARCH


def test_unknown_message_is_not_sent_to_web_implicitly():
    route = route_message("asdfgh zxcv")

    assert route.kind is RouteKind.UNKNOWN


def test_normal_conversation_question_is_not_routed_to_web_by_question_mark():
    route = route_message("Bir işe başlamak için kısa öneri verir misin?")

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
