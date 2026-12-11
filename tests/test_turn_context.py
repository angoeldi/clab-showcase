"""Exercise real graph checkpoints and policy selection with offline model calls."""

import asyncio
import json
from unittest.mock import AsyncMock

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from haiku_example import graph as haiku
from mi_social_media_addiction_example import graph as mi

HAIKU = "configs/examples/haiku_tutor"
MI = "configs/examples/mi-social-media-addiction"


@pytest.fixture(
    params=[(haiku, HAIKU, "intake"), (mi, MI, "engage")], ids=["haiku", "mi"]
)
def runtime(request, monkeypatch):
    module, pack, stage = request.param
    analysis = module.AnalysisResult(stage=stage, user_intent="other")
    analyze = AsyncMock(return_value=(analysis.model_dump(), "analysis", []))
    compose = AsyncMock(return_value=("Reply", "response", []))
    monkeypatch.setattr(module, "json_schema_call", analyze)
    monkeypatch.setattr(module, "text_call", compose)
    monkeypatch.setattr(
        f"{module.__package__}.policy.json_schema_call",
        AsyncMock(side_effect=AssertionError("Unexpected model fallback")),
    )
    return module, pack, analyze, compose


def _build(module, pack):
    return module.build_graph(
        domain_path=f"{pack}/domain.yaml",
        tutorial_path=f"{pack}/tutorial.yaml",
        checkpointer=InMemorySaver(),
    )


def _turn(graph, thread, message):
    config = {"configurable": {"thread_id": thread}}
    return asyncio.run(graph.ainvoke({"last_user_message": message}, config=config))


def test_yes_refers_to_the_question_delivered_on_its_own_thread(runtime):
    module, pack, analyze, compose = runtime
    graph = _build(module, pack)
    questions = {
        "a": "Would you like to try it yourself first?",
        "b": "Would you like me to show an example first?",
    }
    for thread, question in questions.items():
        compose.return_value = (question, f"response-{thread}", [])
        result = _turn(graph, thread, "Can you help me?")
        if pack == MI:
            assert "**Status**" in result["assistant_message"]

    compose.return_value = ("Reply", "response", [])
    for thread, question in questions.items():
        _turn(graph, thread, "Yes")
        prompt = analyze.await_args.kwargs["input_text"]
        assert "Yes" in prompt
        assert json.dumps(question) in prompt
        assert "**Status**" not in prompt
        assert all(
            other not in prompt for other in questions.values() if other != question
        )


def test_intent_vocabulary_is_local_to_each_compiled_graph(runtime):
    module, _, analyze, _ = runtime
    tutor = _build(module, HAIKU)
    coach = _build(module, MI)

    def intents(graph):
        _turn(graph, "one", "Hello")
        schema = analyze.await_args.kwargs["schema"]
        return set(schema["properties"]["user_intent"]["enum"])

    tutor_intents = intents(tutor)
    coach_intents = intents(coach)
    assert {"request_example", "try_first", "other"} <= tutor_intents
    assert "ambivalence" not in tutor_intents
    assert {"ambivalence", "other"} <= coach_intents
    assert "request_example" not in coach_intents
    assert "enum" not in module.ANALYSIS_SCHEMA["properties"]["user_intent"]


def test_risk_rule_supplies_policy_to_composer_even_without_model_flag(runtime):
    module, pack, analyze, compose = runtime
    analyze.return_value[0]["signals"]["risk"] = 4
    result = _turn(_build(module, pack), "one", "Hello")
    assert result["action_plan"]["action"] == "SAFETY"
    instructions = compose.await_args.kwargs["instructions"]
    policy = module.load_domain(f"{pack}/domain.yaml").safety["policies"]["crisis"]
    assert "SAFETY MODE: crisis" in instructions
    assert json.dumps(policy, ensure_ascii=False) in instructions


def test_existing_pack_without_intent_labels_remains_open_ended(runtime):
    module, _, analyze, _ = runtime
    graph = module.build_graph(
        domain_path="configs/domain.yaml",
        tutorial_path=f"{HAIKU}/tutorial.yaml",
        checkpointer=InMemorySaver(),
    )
    analyze.return_value[0].update(stage="intake", user_intent="custom_label")
    result = _turn(graph, "legacy", "Hello")
    schema = analyze.await_args.kwargs["schema"]
    assert "enum" not in schema["properties"]["user_intent"]
    assert result["action_plan"]["action"] == "PROBE"
