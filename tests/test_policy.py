"""Test the policy separately from how well a model classifies live text."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from haiku_example import policy as haiku
from haiku_example.domain import load_domain
from mi_social_media_addiction_example import policy as mi
from mi_social_media_addiction_example.summaries import build_status

HAIKU = {
    "try_first": "PROBE",
    "request_example": "EXAMPLE",
    "request_feedback": "FEEDBACK",
    "request_instruction": "INSTRUCT",
    "request_challenge": "CHALLENGE",
    "request_summary": "SUMMARISE",
    "other": "INSTRUCT",
}
MI = {
    "ambivalence": "REFLECT",
    "report_effort": "AFFIRM",
    "explore_reasons": "ELICIT_CHANGE_TALK",
    "request_options": "EPE",
    "accept_options": "EPE",
    "ready_to_plan": "PLAN",
    "request_summary": "SUMMARISE",
    "other": "PROBE",
}


@pytest.mark.parametrize(
    "policy,pack,stage,cases",
    [
        (haiku, "haiku_tutor", "practice", HAIKU),
        (mi, "mi-social-media-addiction", "evoke", MI),
    ],
)
def test_all_example_interventions_are_reachable(
    policy, pack, stage, cases, monkeypatch
):
    domain = load_domain(f"configs/examples/{pack}/domain.yaml")
    assert set(domain.action_policy["intents"]) | {"other"} == set(cases)
    monkeypatch.setattr(
        policy,
        "json_schema_call",
        AsyncMock(side_effect=AssertionError("model called")),
    )
    memory = policy.BotMemory(last_updated_utc="2000-01-01T00:00:00Z")
    selected = set()

    async def check_routes():
        for intent, expected in cases.items():
            analysis = policy.AnalysisResult(stage=stage, user_intent=intent)
            plan, _ = await policy.select_action(domain, analysis, memory)
            assert plan.action == expected, intent
            if intent != "other":
                assert intent in plan.rationale
            if intent == "ambivalence":
                status = build_status({}, analysis, plan, "You feel torn.")
                assert status.bot_memory.next_step is None
                assert "- Next:" not in status.user_card_md
            selected.add(plan.action)

            analysis.signals.risk = 4
            override, _ = await policy.select_action(domain, analysis, memory)
            assert override.action == "SAFETY", intent
            selected.add(override.action)

    asyncio.run(check_routes())
    assert selected == {item["id"] for item in domain.interventions}


def test_intent_and_stage_must_both_match():
    analysis = haiku.AnalysisResult(stage="practice", user_intent="request_example")
    memory = haiku.BotMemory(last_updated_utc="2000-01-01T00:00:00Z")
    rule = {"intent_in": ["request_example", "try_first"], "stage_in": ["practice"]}
    assert haiku._match_rule(rule, analysis, memory)
    assert not haiku._match_rule({**rule, "stage_in": ["review"]}, analysis, memory)
    for malformed in (None, "request_example", [], [1]):
        with pytest.raises(ValueError, match="intent_in"):
            haiku._match_rule({"intent_in": malformed}, analysis, memory)


def test_legacy_action_metadata_cannot_break_the_status_card():
    analysis = mi.AnalysisResult(stage="engage", user_intent="other")
    plan = mi.ActionPlan(
        action="REFLECT", rationale="test", params={"next_step": {"id": 7}}
    )
    status = build_status({}, analysis, plan, "Reply")
    assert status.bot_memory.next_step == "Proceed with the proposed action."
