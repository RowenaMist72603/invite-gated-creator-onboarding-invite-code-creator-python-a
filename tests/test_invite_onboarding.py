from src.invite_onboarding import OnboardingRequest, decide_onboarding


def test_known_invite_creates_delivery_and_update_plan() -> None:
    request = OnboardingRequest("maya@example.com", "MAYA-2026", "maya", "bundle/launch.zip")
    result = decide_onboarding(request, {"MAYA-2026": "maya"})

    assert result.accepted is True
    assert result.subscriber_topic == "creator:maya:updates"
    assert result.content_job == "process:bundle/launch.zip"


def test_code_for_another_creator_is_rejected_before_delivery() -> None:
    request = OnboardingRequest("lee@example.com", "MAYA-2026", "lee", "bundle/launch.zip")

    result = decide_onboarding(request, {"MAYA-2026": "maya"})

    assert result.accepted is False
    assert result.subscriber_topic == ""
