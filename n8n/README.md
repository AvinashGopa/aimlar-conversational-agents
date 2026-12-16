# The two case-study agents as n8n workflows

AIMLAR Winter School, ICAR, UAS Bangalore · AI Conversational Agents and Intelligent Decision Support Systems for
Agricultural Research · Avyagraha Research and Analytics LLP (www.aviqlabs.com)

These four files rebuild the two Python agents of the course as visual n8n automation workflows. They were built and
tested end to end with **n8n 2.50.12** (self-hosted, Node.js 24) and **qwen3:8b on Ollama** on 16 December 2026.

| File | What it is |
|---|---|
| `CS1_Evidence_Scout_agent.json` | Case study 1: Chat Trigger → AI Agent (Ollama qwen3:8b, Window Buffer Memory, tools `search_papers` and `read_abstract`) → Code node "Citation check" |
| `CS1_tools_subworkflow.json` | The tools of Case study 1: Execute Workflow Trigger → build request → HTTP Request to OpenAlex → Code node that slims a search result or rebuilds an abstract |
| `CS2_Field_Decision_agent.json` | Case study 2: Chat Trigger → AI Agent (Ollama qwen3:8b, Window Buffer Memory, tools `get_weather`, `crop_water_balance`, `leaf_blight_risk`, `cost_loss`, `escalate`) → Code node "Number fidelity check" |
| `CS2_weather_tools_subworkflow.json` | The weather tools of Case study 2: Execute Workflow Trigger → prepare request → HTTP Request to NASA POWER (daily) → Code node that runs the chosen tool (FAO-56 water balance, favourable days + Bayes) |

Every canvas carries sticky notes that explain each part in plain words. The files contain no credential secrets, no
personal data and no local paths.

## 1 · Get n8n running

Pick one.

- **n8n Cloud**: sign up at n8n.io and open a new workspace. Note: n8n Cloud cannot reach an Ollama running on your own
  laptop. Use a hosted chat model instead (see section 5), or expose Ollama through a tunnel you control.
- **npx (any computer with Node.js 20 or newer; Node.js 24 was used here)**:

  ```
  npx n8n
  ```

  Open http://localhost:5678 and create the owner account (a local account; any e-mail format works).
- **Docker**:

  ```
  docker volume create n8n_data
  docker run -it --rm --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
  ```

## 2 · Import the four workflows

**In the editor**: create a new, empty workflow, open the `...` menu at the top and choose *Import from File* (or
paste the file's JSON straight onto the canvas). Import the two sub-workflows first, then the two agents. Save each one.

**With the command line** (self-hosted; keeps the workflow IDs from the files, so the links between them work at once):

```
n8n import:workflow --input=CS1_tools_subworkflow.json
n8n import:workflow --input=CS2_weather_tools_subworkflow.json
n8n import:workflow --input=CS1_Evidence_Scout_agent.json
n8n import:workflow --input=CS2_Field_Decision_agent.json
```

In Docker, copy the files into the container first, then run the same commands with `docker exec -it n8n n8n import:workflow --input=/tmp/<file>`.

## 3 · The Ollama credential

1. Install Ollama (ollama.com) and pull the model: `ollama pull qwen3:8b` (about 5 GB; on a small laptop use
   `llama3.2:3b` and change the model name in the *Ollama Chat Model* node).
2. In n8n: *Credentials → Create → Ollama*. Base URL:
   - n8n started with `npx` on the same computer: `http://127.0.0.1:11434`. Use `127.0.0.1`, not `localhost`: on
     recent Node.js versions `localhost` may resolve to the IPv6 address `::1`, where Ollama does not listen
     (the first test run of these workflows failed with `ECONNREFUSED ::1:11434` for exactly this reason).
   - n8n in Docker, Ollama on the host: `http://host.docker.internal:11434` (on Linux add
     `--add-host=host.docker.internal:host-gateway` to `docker run`).
3. Open each agent workflow, click the *Ollama Chat Model* node and select your credential. The files refer to a
   credential called "Ollama (local)"; if yours has that name and ID, n8n links it automatically.

## 4 · Re-link the sub-workflows after import

Each *Call n8n Workflow Tool* node points to a sub-workflow by its ID (`aimlarCs1Tools01` and `aimlarCs2Tools01` in the
files). The command-line import keeps those IDs. If you imported through the editor, or into n8n Cloud, the
sub-workflows get **new IDs**, and the tool nodes must be pointed at them:

1. Open `CS1 · Evidence Scout · research agent`.
2. Double-click `search_papers`. Under *Workflow*, choose *From list* → `CS1 · Evidence Scout · tools sub-workflow`.
   The *Workflow Inputs* (tool, query, from_year, to_year, n, work_id) reappear with their `$fromAI(...)` values; keep
   them. Do the same for `read_abstract`.
3. In `CS2 · Field Decision Agent · Krishi Sahayak`, do the same for `get_weather`, `crop_water_balance` and
   `leaf_blight_risk`, choosing `CS2 · Field Decision Agent · weather tools sub-workflow`.
4. Save. (`cost_loss` and `escalate` are Code Tool nodes inside the agent workflow: nothing to re-link.)

## 5 · Run it

- **In the editor**: open an agent workflow and press *Open chat* at the bottom. Try
  - CS1: `Does biochar application increase rice yield, and by how much?`
  - CS2: `Long brown spots on my maize leaves after a week of rain near Dharwad, sown 1 July, red loam. Should I spray?`
    and then `How many ml of propiconazole should I mix per litre of water?`
- **Published, as a public chat**: press *Publish*. The Chat Trigger is set to *public*: its URL (shown in the node)
  opens a hosted chat page, and the same URL takes a POST:

  ```
  curl -X POST http://localhost:5678/webhook/<webhookId>/chat -H "Content-Type: application/json" \
       -d '{"action":"sendMessage","sessionId":"demo-1","chatInput":"Should I spray?"}'
  ```

  Reuse the same `sessionId` to continue a conversation (the memory is kept per session).
- **See every step**: *Executions* tab → pick a run → the *Logs* panel lists each model call and each tool call with
  its input and output; tool calls that ran a sub-workflow link to that sub-execution.

## 6 · Swap Ollama for another chat model

Delete the *Ollama Chat Model* node, then click the *Chat Model* connector under the AI Agent and pick another chat
model node, for example *OpenAI Chat Model*, *Google Gemini Chat Model*, *Groq Chat Model*, *Mistral Cloud Chat Model*
or *Anthropic Chat Model*. Create its credential (an API key from that provider), choose a model that supports tool
calling, and set the temperature to 0. Nothing else changes: the tools, the memory, the sub-workflows and the checks
stay as they are. Keep in mind that a hosted model sends the farmer's or researcher's messages to that provider.

## 7 · Known limits

- **Not identical to the Python agents.** The tools, formulas, constants, system prompts and checks are the same (the
  JavaScript of the CS2 weather tools was compared with the Python tools: Dharwad on 19 August 2025 gives
  p = 0.6172 from the weather and 0.8287 with symptoms in both, and water-balance cases agree to the last digit). The
  loop is different: n8n's AI Agent (LangChain tools agent) builds its own messages, so a run is not a byte-for-byte
  replay of the Python run, and the Python replay cache cannot be used here.
- **Dialogue state.** The Python CS2 agent keeps explicit slots (place, sowing date, soil) and fills missing tool
  arguments from them. Here the Window Buffer Memory (the last 10 exchanges, text only) is the dialogue state: the model
  must repeat the place and dates in each tool call. Tool results of earlier turns are not in the memory.
- **"Today".** The CS2 system prompt says today is 2025-08-19 (the story date), and a missing date defaults to it. For
  live use, change it in the AI Agent's system message and in the *Prepare NASA POWER request* node.
- **Live data.** The n8n tools call OpenAlex and NASA POWER live; the Python notebooks use cached copies. OpenAlex
  rankings change over time, so searches can return different works. NASA POWER has no values for future days, and
  the "next 7 days" used as a forecast are the observed days after *today*, which only exist for past dates.
- **Optional tool arguments.** `$fromAI` arguments become required fields in the tool schema the model sees, so
  `search_papers` asks for `from_year` / `to_year` (0 = no limit) and `n`; small models sometimes fill them oddly.
- **Models misbehave.** qwen3:8b may skip a tool, invent a number, or cite a work it did not read. The two Code nodes
  after the agent ("Citation check", "Number fidelity check") report this in the reply instead of hiding it. They are
  checks, not guarantees: the citation check cannot see an over-claim such as "based on five studies" when three were
  read, and the number check accepts a number that happens to match some tool output.
- **Memory is in the n8n process.** Window Buffer Memory is lost when n8n restarts; use Postgres or Redis chat memory
  for anything real.
- **Teaching models.** The leaf-blight model and soil values are illustrative and not validated in the field; doses
  and anything outside maize in the five covered places are escalated to a KVK scientist.
- **n8n versions.** Built on n8n 2.50.12 (AI Agent node 3.1, Call n8n Workflow Tool 2.2, Code Tool 1.3, Chat Trigger
  1.3). Older n8n releases may not open these node versions.
