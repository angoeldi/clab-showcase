"""Run the example action selectors offline with python -m scripts.demo_policy."""

import asyncio
from pathlib import Path

from haiku_example import domain as haiku_domain
from haiku_example import policy as haiku
from mi_social_media_addiction_example import domain as mi_domain
from mi_social_media_addiction_example import policy as mi

EXAMPLES = Path(__file__).resolve().parents[1] / "configs" / "examples"


async def show(domain, policy, stage, examples):
    # Keep this demo offline even if an edited rule no longer matches.
    domain.raw.setdefault("action_policy", {})["llm_fallback"] = {"enabled": False}
    memory = policy.BotMemory(last_updated_utc="1970-01-01T00:00:00Z")
    print(f"\n{domain.raw['meta']['name']}  |  stage = {stage}")
    for intent, quote in examples:
        analysis = policy.AnalysisResult(stage=stage, user_intent=intent)
        plan, _ = await policy.select_action(domain, analysis, memory)
        print(f'  "{quote}"\n    {intent} -> {plan.action}')


async def main():
    print("Offline demo with hand-labeled intents. The YAML rules choose each action.")
    await show(
        haiku_domain.load_domain(EXAMPLES / "haiku_tutor" / "domain.yaml"),
        haiku,
        "practice",
        [
            ("request_feedback", "Does 'two cups, one still clean' sound lonely?"),
            ("request_example", "Can you show me a line that suggests loneliness?"),
        ],
    )
    await show(
        mi_domain.load_domain(EXAMPLES / "mi-social-media-addiction" / "domain.yaml"),
        mi,
        "evoke",
        [
            ("ambivalence", "I like catching up online, but I lose the whole evening."),
            ("ready_to_plan", "Can we plan a different routine for tonight?"),
        ],
    )


if __name__ == "__main__":
    asyncio.run(main())
