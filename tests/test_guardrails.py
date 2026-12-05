from aven.guardrails import ContentAction, ContentGuard


def test_explicit_adult_content_is_blocked_before_web_search():
    decision = ContentGuard().inspect("porno video bul")

    assert decision.action is ContentAction.BLOCK
    assert "engellendi" in decision.message.lower()


def test_adult_label_variants_are_blocked():
    guard = ContentGuard()

    assert guard.inspect("18+ içerik").action is ContentAction.BLOCK
    assert guard.inspect("yetişkin içerik ara").action is ContentAction.BLOCK


def test_profanity_is_masked_without_leaving_raw_text():
    decision = ContentGuard().inspect("bu iş amk çok kötü")

    assert decision.action is ContentAction.MASK
    assert "amk" not in decision.sanitized.casefold()
    assert "***" in decision.sanitized


def test_punctuation_and_case_do_not_bypass_profanity_filter():
    decision = ContentGuard().inspect("A.M.K.! ")

    assert decision.action is ContentAction.MASK
    assert "amk" not in decision.sanitized.casefold()


def test_normal_netops_message_is_allowed():
    decision = ContentGuard().inspect("/net dns example.com")

    assert decision.action is ContentAction.ALLOW
    assert decision.sanitized == "/net dns example.com"
