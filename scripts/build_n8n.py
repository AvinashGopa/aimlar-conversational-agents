"""Write the four n8n workflows that rebuild the two case-study agents visually.

    python scripts/build_n8n.py      -> n8n/*.json (+ copies in docs/n8n/ for download)

Node types, typeVersions and parameter shapes were read from the installed n8n 2.50.12 package
(@n8n/n8n-nodes-langchain and n8n-nodes-base). The JavaScript in the Code nodes is in scripts/build_n8n_js.py and is
checked against the Python tools by scripts/build_n8n_check.py. The files carry no credential secrets, no personal
data and no local paths: the Ollama credential is referenced by name only and must be selected after import.
"""
import json
import shutil
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_n8n_js as J  # noqa: E402
import s2_code  # noqa: E402

OUT, DOCS_OUT = ROOT / "n8n", ROOT / "docs" / "n8n"
NS = uuid.UUID("6f1d3c2a-5b7e-4c1a-9d2f-a1b2c3000000")      # fixed: node ids stay the same on every build
ID = {"cs1_tools": "aimlarCs1Tools01", "cs1_agent": "aimlarCs1Agent01",
      "cs2_tools": "aimlarCs2Tools01", "cs2_agent": "aimlarCs2Agent01"}
NAMES = {"cs1_tools": "CS1 · Evidence Scout · tools sub-workflow",
         "cs1_agent": "CS1 · Evidence Scout · research agent",
         "cs2_tools": "CS2 · Field Decision Agent · weather tools sub-workflow",
         "cs2_agent": "CS2 · Field Decision Agent · Krishi Sahayak"}
OLLAMA_CRED = {"ollamaApi": {"id": "aimlarOllama0001", "name": "Ollama (local)"}}
USER_AGENT = "aimlar-course-n8n"           # a generic client name; no e-mail or personal data
TODAY = "2025-08-19"                       # the story date of Case study 2


def nid(wf, name):
    return str(uuid.uuid5(NS, f"{wf}/{name}"))


def node(wf, name, ntype, version, pos, params, **extra):
    d = {"parameters": params, "id": nid(wf, name), "name": name, "type": ntype, "typeVersion": version,
         "position": list(pos)}
    d.update(extra)
    return d


def sticky(wf, name, pos, w, h, text, color=7):
    return node(wf, name, "n8n-nodes-base.stickyNote", 1, pos, {"content": text, "height": h, "width": w, "color": color})


def code(wf, name, pos, js):
    return node(wf, name, "n8n-nodes-base.code", 2, pos, {"jsCode": js.strip() + "\n"})


def http(wf, name, pos, timeout):
    return node(wf, name, "n8n-nodes-base.httpRequest", 4.2, pos, {
        "url": "={{ $json.url }}", "sendHeaders": True,
        "headerParameters": {"parameters": [{"name": "User-Agent", "value": USER_AGENT}]},
        "options": {"timeout": timeout, "response": {"response": {"neverError": True}}}},
        retryOnFail=True, maxTries=3, waitBetweenTries=3000)


def if_ok(wf, name, pos):
    return node(wf, name, "n8n-nodes-base.if", 2.2, pos, {
        "conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                       "conditions": [{"id": nid(wf, name + "/c"), "leftValue": "={{ $json.ok }}", "rightValue": "",
                                       "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
                       "combinator": "and"},
        "options": {}})


def trigger_inputs(wf, pos, fields):
    return node(wf, "When Executed by Another Workflow", "n8n-nodes-base.executeWorkflowTrigger", 1.1, pos,
                {"workflowInputs": {"values": [{"name": f, "type": "string" if f == "tool" else "any"} for f in fields]}})


def wf_tool(wf, name, pos, description, target, fields, values):
    """A 'Call n8n Workflow Tool' node: the tool name is the node name (typeVersion 2.2)."""
    schema = [{"id": f, "displayName": f, "required": False, "defaultMatch": False, "display": True,
               "canBeUsedToMatch": True, "type": "string" if f == "tool" else "any", "removed": f not in values}
              for f in fields]
    return node(wf, name, "@n8n/n8n-nodes-langchain.toolWorkflow", 2.2, pos, {
        "description": description,
        "workflowId": {"__rl": True, "value": ID[target], "mode": "list", "cachedResultName": NAMES[target]},
        "workflowInputs": {"mappingMode": "defineBelow", "value": values, "matchingColumns": [], "schema": schema,
                           "attemptToConvertTypes": False, "convertFieldsToString": False}})


def chat_trigger(wf, pos, title, hint):
    return node(wf, "When chat message received", "@n8n/n8n-nodes-langchain.chatTrigger", 1.3, pos, {
        "public": True, "mode": "hostedChat", "initialMessages": hint,
        "options": {"responseMode": "lastNode", "title": title, "subtitle": "AIMLAR course demo · Avyagraha"}},
        webhookId=nid(wf, "chat-webhook"))


def agent(wf, pos, system, max_iter):
    return node(wf, "AI Agent", "@n8n/n8n-nodes-langchain.agent", 3.1, pos, {
        "promptType": "auto", "text": "={{ $json.chatInput }}",
        "options": {"systemMessage": system, "maxIterations": max_iter, "returnIntermediateSteps": True,
                    "enableStreaming": False}})


def ollama(wf, pos):
    return node(wf, "Ollama Chat Model", "@n8n/n8n-nodes-langchain.lmChatOllama", 1, pos, {
        "model": "qwen3:8b", "options": {"temperature": 0, "think": False, "numCtx": 8192}}, credentials=OLLAMA_CRED)


def memory(wf, pos):
    return node(wf, "Window Buffer Memory", "@n8n/n8n-nodes-langchain.memoryBufferWindow", 1.3, pos,
                {"sessionIdType": "fromInput", "contextWindowLength": 10})


def fai(key, desc, typ="string", default=None):
    d = "" if default is None else f", {json.dumps(default)}"
    return f"={{{{ $fromAI('{key}', '{desc}', '{typ}'{d}) }}}}"


def connect(pairs):
    """pairs: (from, to, kind[, from_output])"""
    con = {}
    for p in pairs:
        src, dst, kind = p[:3]
        out = p[3] if len(p) > 3 else 0
        slots = con.setdefault(src, {}).setdefault(kind, [])
        while len(slots) <= out:
            slots.append([])
        slots[out].append({"node": dst, "type": kind, "index": 0})
    return con


def workflow(key, nodes, connections, desc):
    return {"id": ID[key], "name": NAMES[key], "nodes": nodes, "connections": connections, "active": False,
            "settings": {"executionOrder": "v1", "saveManualExecutions": True, "callerPolicy": "workflowsFromSameOwner"},
            "pinData": {}, "meta": {"description": desc, "builtFor": "AIMLAR Winter School, Avyagraha Research and Analytics LLP"},
            "tags": []}


# ============================================================================================ CS1 · tools sub-workflow
def cs1_tools():
    w = "cs1_tools"
    fields = ["tool", "query", "from_year", "to_year", "n", "work_id"]
    nodes = [
        trigger_inputs(w, (0, 300), fields),
        code(w, "Build OpenAlex request", (240, 300), J.CS1_BUILD_REQUEST),
        if_ok(w, "Valid request?", (480, 300)),
        http(w, "OpenAlex API", (720, 200), 60000),
        code(w, "Slim record or rebuild abstract", (960, 200), J.CS1_SLIM),
        code(w, "Return error", (720, 440), J.CS1_ERROR),
        sticky(w, "Note: what this is", (-40, -170), 1220, 180,
               "## Evidence Scout · the two tools\nThe agent's **search_papers** and **read_abstract** tools both run this "
               "sub-workflow. The AI Agent fills the inputs (`tool`, `query`, `n`, `work_id` ...), n8n runs the nodes left to "
               "right, and the **last node's output goes back to the model** as the tool result.\n\n"
               "Same rules as `scripts/s2_code.py`: only open-access works with a **Creative Commons licence** and an "
               "abstract; a generic User-Agent, **no e-mail** sent to OpenAlex; 1-8 results; abstracts cut at 1,800 characters.", 5),
        sticky(w, "Note: inputs", (-40, 450), 520, 160,
               "### 1 · Inputs and request\n**When Executed by Another Workflow** receives the tool call. "
               "**Build OpenAlex request** checks the arguments and writes the URL: a search with the CC-licence filter, "
               "or one work by its ID (W followed by digits). A bad ID never reaches the internet.", 7),
        sticky(w, "Note: fetch", (660, 30), 520, 150,
               "### 2 · Fetch and slim\n**OpenAlex API** is a plain HTTP GET. **Slim record or rebuild abstract** keeps id, "
               "title, year, doi, venue, cited_by, licence, or turns the `abstract_inverted_index` (word -> positions) "
               "back into running text.", 7),
        sticky(w, "Note: errors", (660, 580), 520, 120,
               "### Errors go back to the model\nIf the request is invalid, **Return error** sends `{\"error\": ...}` to the "
               "agent instead of crashing, so the model can try again (same as the Python loop).", 7),
    ]
    con = connect([("When Executed by Another Workflow", "Build OpenAlex request", "main"),
                   ("Build OpenAlex request", "Valid request?", "main"),
                   ("Valid request?", "OpenAlex API", "main", 0), ("Valid request?", "Return error", "main", 1),
                   ("OpenAlex API", "Slim record or rebuild abstract", "main")])
    return workflow(w, nodes, con, "Tools of the Evidence Scout agent: search_papers and read_abstract (OpenAlex).")


# ============================================================================================ CS1 · main agent
def cs1_agent():
    w = "cs1_agent"
    fields = ["tool", "query", "from_year", "to_year", "n", "work_id"]
    t = {x["function"]["name"]: x["function"] for x in _s2_tools()}
    nodes = [
        chat_trigger(w, (0, 0), "Evidence Scout (n8n)",
                     "Ask a research question, for example: Does biochar increase rice yield, and by how much?"),
        agent(w, (300, 0), _s2_system(), 9),
        ollama(w, (220, 280)), memory(w, (380, 280)),
        wf_tool(w, "search_papers", (540, 280), t["search_papers"]["description"], "cs1_tools", fields,
                {"tool": "search_papers", "query": fai("query", "search words, e.g. biochar rice yield"),
                 "from_year": fai("from_year", "earliest publication year, or 0 for no limit", "number", 0),
                 "to_year": fai("to_year", "latest publication year, or 0 for no limit", "number", 0),
                 "n": fai("n", "number of results, 1-8 (default 5)", "number", 5)}),
        wf_tool(w, "read_abstract", (700, 280), t["read_abstract"]["description"], "cs1_tools", fields,
                {"tool": "read_abstract", "work_id": fai("work_id", "OpenAlex work ID, e.g. W2921169853")}),
        code(w, "Citation check", (720, 0), J.CS1_CITATION_CHECK),
        sticky(w, "Note: title", (-60, -230), 1260, 170,
               "## Case study 1 · Evidence Scout, rebuilt in n8n\nMeera asks a research question in the chat. The **AI Agent** "
               "runs a ReAct loop: the model (qwen3:8b on Ollama) chooses a tool, n8n runs it, the result goes back, until "
               "the model writes an answer. Then a plain **Code node checks every citation**.\n\n"
               "Same system prompt, same tools and same check as the Python agent in `scripts/s2_code.py`. Tools turn "
               "*plausible* into *checkable*; they do not make the answer correct.", 5),
        sticky(w, "Note: chat", (-80, 160), 260, 220,
               "### 1 · Chat\nThe chat box (or a POST to the webhook) starts a run. `sessionId` keeps one conversation "
               "together in the memory.", 7),
        sticky(w, "Note: model and memory", (200, 450), 320, 170,
               "### 2 · Model and memory\n**Ollama Chat Model**: qwen3:8b, temperature 0, thinking off. Swap in any chat "
               "model node (OpenAI, Gemini, Groq ...) here. **Window Buffer Memory** keeps the last 10 exchanges.", 7),
        sticky(w, "Note: tools", (540, 450), 380, 170,
               "### 3 · Tools\nEach **Call n8n Workflow Tool** node is one tool. Its name is the tool name the model sees; "
               "`$fromAI(...)` lets the model fill the argument. Both run the *tools sub-workflow* (re-link its ID after import).", 7),
        sticky(w, "Note: check", (900, -30), 300, 200,
               "### 4 · Citation check\nThe agent returns its **intermediate steps** (every tool call and result). This "
               "Code node collects the works actually read and flags any cited `[W...]` ID that was only seen in a search "
               "or never retrieved. The report is appended to the chat reply.", 3),
    ]
    con = connect([("When chat message received", "AI Agent", "main"), ("AI Agent", "Citation check", "main"),
                   ("Ollama Chat Model", "AI Agent", "ai_languageModel"), ("Window Buffer Memory", "AI Agent", "ai_memory"),
                   ("search_papers", "AI Agent", "ai_tool"), ("read_abstract", "AI Agent", "ai_tool")])
    return workflow(w, nodes, con, "Case study 1, Evidence Scout: a research agent that answers only from abstracts it read.")


# ============================================================================================ CS2 · weather tools sub-workflow
def cs2_tools():
    w = "cs2_tools"
    fields = ["tool", "place", "start", "end", "date", "sowing_date", "soil", "symptoms_seen"]
    nodes = [
        trigger_inputs(w, (0, 300), fields),
        code(w, "Prepare NASA POWER request", (240, 300), J.CS2_PREPARE),
        if_ok(w, "Request ready?", (480, 300)),
        http(w, "NASA POWER daily API", (720, 200), 120000),
        code(w, "Run the tool (FAO-56, Bayes)", (960, 200), J.CS2_RUN_TOOL),
        code(w, "Return error", (720, 440), J.CS2_RETURN_ERROR),
        sticky(w, "Note: what this is", (-40, -190), 1220, 200,
               "## Field Decision Agent · the three weather tools\n**get_weather**, **leaf_blight_risk** and "
               "**crop_water_balance** all run this sub-workflow. Every number the farmer hears is computed here, not by "
               "the language model.\n\nThe formulas and constants are ported line by line from `scripts/s3_code.py`: "
               "FAV_RULE (RH >= 90 %, rain >= 1 mm, 18-27 C), PRIOR 0.10, likelihood ratios 1.5 / 0.8 / 3.0, FAO-56 ET0 "
               "(Penman-Monteith, Hargreaves as fallback), maize Kc and a root-zone bucket. Checked: Dharwad, 19 Aug 2025 "
               "gives p = 0.617, and 0.829 with symptoms, exactly as in Python.", 5),
        sticky(w, "Note: prepare", (-40, 450), 520, 180,
               "### 1 · Prepare\nRecognises the place (Dharwad, Haveri, Davanagere, Belagavi, Hassan and aliases such as "
               "Hubballi or Belgaum), reads dates such as *1 July 2025*, maps the soil, and picks the days to fetch: the "
               "19-day disease window, or sowing to today, plus 7 days ahead. Missing slots go back as *ask the farmer*.", 7),
        sticky(w, "Note: fetch", (660, 30), 520, 150,
               "### 2 · NASA POWER and the tool\n**NASA POWER daily API**: public, no key. **Run the tool** turns the "
               "response into a daily table and runs the chosen tool. The 7 days after *today* stand in for a perfect "
               "forecast, as in the Python version.", 7),
        sticky(w, "Note: errors", (660, 580), 520, 120,
               "### Errors go back to the model\nAn unknown place or a missing sowing date returns a message instead of "
               "a number, so the agent asks the farmer.", 7),
    ]
    con = connect([("When Executed by Another Workflow", "Prepare NASA POWER request", "main"),
                   ("Prepare NASA POWER request", "Request ready?", "main"),
                   ("Request ready?", "NASA POWER daily API", "main", 0), ("Request ready?", "Return error", "main", 1),
                   ("NASA POWER daily API", "Run the tool (FAO-56, Bayes)", "main")])
    return workflow(w, nodes, con, "Weather tools of the Field Decision Agent: get_weather, leaf_blight_risk, crop_water_balance.")


# ============================================================================================ CS2 · main agent
def cs2_agent():
    w = "cs2_agent"
    fields = ["tool", "place", "start", "end", "date", "sowing_date", "soil", "symptoms_seen"]
    t = {x["function"]["name"]: x["function"] for x in _s3_tools()}
    cl_schema = json.dumps(t["cost_loss"]["parameters"], indent=1)
    esc_schema = json.dumps(t["escalate"]["parameters"], indent=1)
    nodes = [
        chat_trigger(w, (0, 0), "Krishi Sahayak (n8n)",
                     "Namaskara. Ask about leaf blight spraying, irrigation or the weather for your maize field."),
        agent(w, (300, 0), _s3_system(), 6),
        ollama(w, (220, 280)), memory(w, (380, 280)),
        wf_tool(w, "get_weather", (540, 280), t["get_weather"]["description"], "cs2_tools", fields,
                {"tool": "get_weather", "place": fai("place", "village or district, e.g. Dharwad"),
                 "start": fai("start", "YYYY-MM-DD"), "end": fai("end", "YYYY-MM-DD")}),
        wf_tool(w, "crop_water_balance", (700, 280), t["crop_water_balance"]["description"], "cs2_tools", fields,
                {"tool": "crop_water_balance", "place": fai("place", "place"),
                 "sowing_date": fai("sowing_date", "YYYY-MM-DD"), "date": fai("date", "today, YYYY-MM-DD"),
                 "soil": fai("soil", "red sandy loam, red loam or black clay")}),
        wf_tool(w, "leaf_blight_risk", (860, 280), t["leaf_blight_risk"]["description"], "cs2_tools", fields,
                {"tool": "leaf_blight_risk", "place": fai("place", "place"), "date": fai("date", "today, YYYY-MM-DD"),
                 "symptoms_seen": fai("symptoms_seen", "true if the farmer reports long brown or grey cigar-shaped spots",
                                      "boolean", False)}),
        node(w, "cost_loss", "@n8n/n8n-nodes-langchain.toolCode", 1.3, (1020, 280), {
            "description": t["cost_loss"]["description"], "language": "javaScript", "jsCode": J.CS2_COST_LOSS.strip() + "\n",
            "specifyInputSchema": True, "schemaType": "manual", "inputSchema": cl_schema}),
        node(w, "escalate", "@n8n/n8n-nodes-langchain.toolCode", 1.3, (1180, 280), {
            "description": t["escalate"]["description"], "language": "javaScript", "jsCode": J.CS2_ESCALATE.strip() + "\n",
            "specifyInputSchema": True, "schemaType": "manual", "inputSchema": esc_schema}),
        code(w, "Number fidelity check", (780, 0), J.CS2_FIDELITY),
        sticky(w, "Note: title", (-60, -230), 1420, 170,
               "## Case study 2 · Field Decision Agent (Krishi Sahayak), rebuilt in n8n\nBasavaraj, a maize farmer near "
               "Dharwad, asks in the chat. The language model **only chooses tools and explains**: every number (chance "
               "of blight, mm of water, rupees) comes from a tool. Doses, animals, health, money and other crops are "
               "**escalated** to a KVK scientist.\n\nSame system prompt and tools as `scripts/s3_code.py`. Story date: "
               f"{TODAY} (written into the system prompt; change it for live use).", 5),
        sticky(w, "Note: chat", (-80, 160), 260, 220,
               "### 1 · Chat\nOne farmer message starts a run. The **memory** is the dialogue state: what the farmer said "
               "earlier (place, sowing date, soil) stays in the conversation.", 7),
        sticky(w, "Note: model and memory", (200, 450), 320, 170,
               "### 2 · Model and memory\nqwen3:8b on Ollama, temperature 0, thinking off. Window Buffer Memory keeps the "
               "last 10 exchanges of this `sessionId`.", 7),
        sticky(w, "Note: weather tools", (540, 450), 460, 170,
               "### 3 · Weather tools (sub-workflow)\n**get_weather**, **crop_water_balance** and **leaf_blight_risk** call "
               "the *weather tools sub-workflow*: NASA POWER daily data, FAO-56 water balance, favourable days + Bayes.", 7),
        sticky(w, "Note: code tools", (1010, 450), 330, 170,
               "### 4 · Code tools\n**cost_loss**: spray if p > C/L (default Rs 1500 / Rs 7500). **escalate**: hand over "
               "to a person. Small enough to live in a Code Tool node.", 7),
        sticky(w, "Note: check", (980, -30), 330, 200,
               "### 5 · Number fidelity check\nEvery number in the reply must appear in a tool output (or the farmer's own "
               "words). This Code node lists any that do not, and reads the `DECISION:` tag. The report is appended to "
               "the reply, so failures stay visible.", 3),
    ]
    con = connect([("When chat message received", "AI Agent", "main"), ("AI Agent", "Number fidelity check", "main"),
                   ("Ollama Chat Model", "AI Agent", "ai_languageModel"), ("Window Buffer Memory", "AI Agent", "ai_memory")]
                  + [(n, "AI Agent", "ai_tool") for n in ("get_weather", "crop_water_balance", "leaf_blight_risk",
                                                          "cost_loss", "escalate")])
    return workflow(w, nodes, con, "Case study 2, Field Decision Agent: tools compute every number; the model explains.")


# ============================================================================================ prompts and schemas from the Python code
def _s2_system():
    return s2_code.AGENT_CODE.split('SYSTEM_PROMPT = """', 1)[1].split('"""', 1)[0]


def _s2_tools():
    src = s2_code.TOOLS_CODE
    block = src.split("TOOLS = [", 1)[1].split("\ndef run_tool", 1)[0]
    return eval("[" + block.rsplit("]", 1)[0] + "]")


def _s3_system():
    import s3_code
    tmpl = s3_code.AGENT.split('SYSTEM = """', 1)[1].split('"""', 1)[0]
    state = ("crop=maize, place=unknown, sowing_date=unknown, soil=unknown "
             "(the chat memory holds what the farmer has said in this conversation)")
    return tmpl.format(today=TODAY, state=state)


def _s3_tools():
    from s3_env import namespace
    return namespace(("WEATHER", "ET0", "WATER", "BLIGHT", "SCHEMAS"))["TOOLS"]


def main():
    OUT.mkdir(exist_ok=True)
    DOCS_OUT.mkdir(parents=True, exist_ok=True)
    files = {"CS1_tools_subworkflow.json": cs1_tools(), "CS1_Evidence_Scout_agent.json": cs1_agent(),
             "CS2_weather_tools_subworkflow.json": cs2_tools(), "CS2_Field_Decision_agent.json": cs2_agent()}
    for fname, wf in files.items():
        text = json.dumps(wf, indent=2, ensure_ascii=False)
        assert "/Users/" not in text and "avinash" not in text.lower(), fname
        (OUT / fname).write_text(text + "\n", encoding="utf-8")
        print(f"n8n/{fname}: {len(wf['nodes'])} nodes ({sum(n['type'].endswith('stickyNote') for n in wf['nodes'])} notes)")
    for f in OUT.glob("*"):
        if f.suffix in (".json", ".md"):
            shutil.copy(f, DOCS_OUT / f.name)


if __name__ == "__main__":
    main()
