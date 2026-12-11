# clab

CLAB is a LangGraph scaffold for **conversational labour** in tutoring, coaching, interviewing and facilitation. A domain expert can specify when to ask a question, give feedback, show an example or leave room for the person to try.

A learner replies **“Yes.”** What should the tutor do? After “Would you like to try the line yourself?” it should give the learner room to write. After “Would you like to see an example?” it should demonstrate. CLAB gives the analyzer the preceding reply and uses the domain’s rules to choose what to do next.

## Try the policy without an API key

Use a Python 3.11+ virtual environment and run these commands from the repository root.

```bash
python -m pip install -e .
python -m scripts.demo_policy
```

The demo runs both apps’ real selectors on hand-labeled examples. After installation it works offline. Compare two requests at the same stage of each conversation.

| Example and stage | User’s words | Supplied intent | Selected action |
|---|---|---|---|
| [Haiku tutor](configs/examples/haiku_tutor/domain.yaml) · practice | Does “two cups, one still clean” sound lonely? | `request_feedback` | `FEEDBACK` |
| Haiku tutor · practice | Can you show me a line that suggests loneliness? | `request_example` | `EXAMPLE` |
| [Motivational interviewing (MI)](configs/examples/mi-social-media-addiction/domain.yaml) · evoke | I like catching up online, but I lose the whole evening. | `ambivalence` | `REFLECT` |
| MI · evoke | Can we plan a different routine for tonight? | `ready_to_plan` | `PLAN` |

In live chat, a model estimates the stage and intent, the first matching YAML rule selects an action, and a model writes the reply. The demo isolates the rule selection. To evaluate a tutor, go a step further and check what the learner can write unaided on a new theme.

## Project Status And Research Context

The apps in this repository have **not been user-tested as a packaged product**.

The apps generalize patterns from two research prototypes.

- Göldi, Andreas and Rietsche, Roman, "Chatbot Agents Displaying Non-factive Reasoning Enhance Expectation Confirmation" (2024). *ICIS 2024 Proceedings*. 8. https://aisel.aisnet.org/icis2024/humtechinter/humtechinter/8
- Andreas Göldi, Roman Rietsche, and Lyle Ungar. 2025. "Efficient Management of LLM-Based Coaching Agents' Reasoning While Maintaining Interaction Quality and Speed." In *Proceedings of the 2025 CHI Conference on Human Factors in Computing Systems (CHI '25)*. Association for Computing Machinery, New York, NY, USA, Article 992, 1-18. https://doi.org/10.1145/3706598.3713606

## Quick Start

The live demo starts the haiku tutor by default. Model calls use your API account.

```bash
export OPENAI_API_KEY=...
docker compose up --build -d
```

Open [the chat](http://127.0.0.1:8000/ui/) or check the [active model and config](http://127.0.0.1:8000/meta).

1. Open **Tools → Advanced → Reasoning display** and select **Both + deterministic explanations**.
2. Choose **Haiku quick prompts → critique sample** and press **Send**.
3. Ask “Can you show me an example instead?” Compare the selected action on each turn with what the tutor actually wrote.

See [SETUP.md](SETUP.md) for local installation, [policy configuration](SETUP.md#how-action-selection-works), sessions and tests.

## Run The MI Example App

```bash
export OPENAI_API_KEY=...
export CLAB_APP_MODULE=mi_social_media_addiction_example.server:app
export CLAB_DOMAIN_PATH=configs/examples/mi-social-media-addiction/domain.yaml
export CLAB_TUTORIAL_PATH=configs/examples/mi-social-media-addiction/tutorial.yaml
export CLAB_USERS_PATH=configs/examples/mi-social-media-addiction/users.yaml
docker compose up --build -d
```

## Create A New App (Fast Path)

Copy the working example, then edit its domain, tutorial and user files.

```bash
python scripts/create_app_from_example.py <app-id>
```

Use the four environment variables printed by the script to run the new app with Docker or local Uvicorn.

See the [app creation guide](SETUP.md#prompt-for-creating-a-new-app) for the expected files and a reusable prompt.

## MI App Screenshots

![MI tutorial overlay](docs/images/screenshot_tutorial.png)

![MI reasoning stream](docs/images/screenshot_reasoning.png)

![MI assistant response](docs/images/screenshot_answer.png)

## Skills Included

- [langgraph-conversational-labour](langgraph-conversational-labour/SKILL.md) scaffolds and clones apps.
- [add-fastapi-chat-ui](.agents/skills/add-fastapi-chat-ui/SKILL.md) adds the browser chat UI with reasoning and status inspection.

See `AGENTS.md` for skill usage guidance in this repo.
