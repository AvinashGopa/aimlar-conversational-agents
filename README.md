# AI Conversational Agents and Intelligent Decision Support Systems for Agricultural Research

ICAR Winter School AIMLAR 2026, UAS Bangalore · Day 16, Thursday 17 December 2026, 11:30–13:00
Dr. Avinash Gopa, Avyagraha Research and Analytics LLP (www.aviqlabs.com)

Live site: https://avinashgopa.github.io/aimlar-conversational-agents/

| Page | What it is |
|---|---|
| `index.html` | Course home: the two stories, session plan, graphical abstracts, all notebooks |
| `foundations.html` | Notes and explanations: how conversational agents and decision support work; an agent built from scratch in the browser |
| `research-agent.html` | Case study 1 · Evidence Scout: a research agent that cites only papers it has read, tested against closed-book answers |
| `decision-agent.html` | Case study 2 · Field Decision Agent: a conversational decision-support agent for a maize farmer near Dharwad |
| `architecture.html` | How the agents are built: schemas and n8n workflows |
| `quiz.html` | Simple-to-medium quiz with explanations |

Notebooks (`notebooks/`, also linked from each page as *Open in Colab*): `S1_NB1_Agent_From_Scratch`, `CS1_Evidence_Scout_Research_Agent`, `CS2_Field_Decision_Agent`, each as a participant copy (`_STUDENT`) and an executed copy with solutions (`_INSTRUCTOR`).

## Models
The agents run on open models through [Ollama](https://ollama.com): `qwen3:8b` (main) and `llama3.2:3b` (comparison). Each notebook tries Ollama, then any OpenAI-compatible endpoint (`AGENT_BASE_URL`, `AGENT_API_KEY`, `AGENT_MODEL`), and otherwise replays the replies recorded when the course was built, so *Run all* always finishes.

## Data
- NASA POWER daily weather, 2025 (public domain).
- OpenAlex records (CC0 metadata); abstracts only from Creative Commons open-access works. E-mail addresses in cached reference metadata were removed.
- Farmer conversations, research questions and the advisory knowledge base were written for teaching (synthetic, illustrative). Verify any advice against the university Package of Practices before field use.

## Rebuild
```
PY=~/Desktop/Agromet_AI_CBP_2026/.venv/bin/python
S1_BUILD_DATA=$PWD/data $PY common/nbbuild.py s1
$PY common/nbbuild.py s2 s3
$PY common/sitebuild.py s1 s2 s3 build hub quiz
$PY scripts/graphics/make_all.py
```
