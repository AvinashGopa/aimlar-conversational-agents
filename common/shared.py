"""Building blocks shared by the content files of the AI conversational agents and decision support course.

Cell kinds (tuples consumed by common/nbbuild.py and common/sitebuild.py)
  M(text)                 markdown
  C(code)                 code cell (Colab, Jupyter and the web page)
  COLAB(code)             only meaningful in Google Colab: shown, never executed here
  HEAVY(code)             needs PyTorch / Hugging Face models: executed when the notebook is built (outputs saved
                          and shown on the page), runs in Colab or Jupyter, but NOT in the browser
  I(text)                 interpretation box ({{key}} placeholders filled from KEYS after execution)
  TEACH(text)             teaching note for the trainer (what to say / ask / show)
  ASK(text)               a prompt to paste into ChatGPT / Gemini
  FLOW(name, caption)     interactive flowchart (web page); in a notebook: a link to it
  X(title, task, student, solution)  exercise
"""
REPO = "AvinashGopa/aimlar-conversational-agents"
PAGES = "https://avinashgopa.github.io/aimlar-conversational-agents/"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
DATA_URL = RAW + "data/"
LOGO_URL = RAW + "docs/assets/avyagraha_logo_blue.png"
AUTHOR = "Dr. Avinash Gopa"
ROLE = "Founder, CEO & Research Scientist"
FIRM = "Avyagraha Research and Analytics LLP"
SITE = "https://www.aviqlabs.com"
PROGRAMME = ("ICAR Winter School · Applications of Artificial Intelligence &amp; Machine Learning in Agricultural Research (AIMLAR) · "
             "Dept. of Agricultural Statistics, AM &amp; CS, College of Agriculture, UAS, GKVK, Bengaluru · December 2026")
PROGRAMME_MD = PROGRAMME.replace("&amp;", "&")
TOPIC = "AI Conversational Agents and Intelligent Decision Support Systems for Agricultural Research"


def M(t): return ("md", t.strip("\n"))
def C(t): return ("code", t.strip("\n"))
def COLAB(t): return ("colab", t.strip("\n"))
def HEAVY(t): return ("heavy", t.strip("\n"))
def I(t): return ("interp", t.strip("\n"))
def TEACH(t): return ("teach", t.strip("\n"))
def ASK(t): return ("ask", t.strip("\n"))
def FLOW(name, caption): return ("flow", name, caption.strip())
def X(title, task, student, solution): return ("ex", title, task.strip("\n"), student.strip("\n"), solution.strip("\n"))


def SETUP(extra=""):
    """First code cell of every notebook."""
    return C(f'''
# Setup: libraries, plotting style, data location and small helpers
import os, json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

DATA_URL = "{DATA_URL}"

def data_path(name):
    """Local copy if it exists (your computer, the course web page); otherwise read it from GitHub (Colab)."""
    return name if os.path.exists(name) else DATA_URL + name

def offer_download(path):
    """Give the user a file the notebook has written (Colab: browser download; web page: a link)."""
    if "_web_download" in globals():
        _web_download(path)
    else:
        try:
            from google.colab import files
            files.download(path)
        except Exception:
            print("Saved:", os.path.abspath(path))

try:
    from IPython.display import HTML, Markdown, display
except ImportError:                      # the course web page provides display() itself
    class HTML:
        def __init__(self, data): self.data = data
        def _repr_html_(self): return self.data
    Markdown = HTML

pd.set_option("display.precision", 2)
plt.rcParams.update({{"figure.figsize": (8, 4), "figure.dpi": 100, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False}}){extra}
print("Ready.")
''')


LLM_SETUP = C('''
# A generative-AI helper that always runs:
#   1) Google Gemini, if you add a key named GEMINI_API_KEY in Colab (key icon on the left → Secrets)
#   2) an open model on your own computer through Ollama (https://ollama.com), e.g. gemma3:4b
#   3) otherwise a SAVED reply that gemma3:4b gave to exactly the same prompt when this course was prepared
import hashlib
GEMINI_MODEL = "gemini-2.5-flash"      # change here if Google renames its models
OLLAMA_MODEL = "gemma3:4b"
_llm_cache = None

def _saved_replies():
    global _llm_cache
    if _llm_cache is None:
        try:
            path = data_path("llm_cache.json")
            if path.startswith("http"):
                import urllib.request
                _llm_cache = json.load(urllib.request.urlopen(path))
            else:
                _llm_cache = json.load(open(path))
        except Exception:
            _llm_cache = {}
    return _llm_cache

def ask_llm(prompt, temperature=0.2, max_tokens=700):
    """Send a prompt to a generative-AI model. Returns (reply_text, which_model)."""
    key = hashlib.sha1(prompt.encode("utf-8")).hexdigest()[:16]
    record = os.environ.get("LLM_RECORD")                     # used only when the course material is built
    if record and os.path.exists(record):
        saved = json.load(open(record))
        if key in saved:
            return saved[key]["reply"], f"{saved[key]['model']} (recorded {saved[key]['date']})"
    api_key = os.environ.get("GEMINI_API_KEY")
    try:
        from google.colab import userdata
        api_key = api_key or userdata.get("GEMINI_API_KEY")
    except Exception:
        pass
    if api_key and not record:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            r = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
            return r.text, f"Gemini ({GEMINI_MODEL})"
        except Exception as err:
            print("Gemini call failed:", err)
    if "IN_BROWSER" not in globals():
        try:
            import requests
            r = requests.post("http://localhost:11434/api/chat", timeout=300, json={
                "model": OLLAMA_MODEL, "stream": False, "messages": [{"role": "user", "content": prompt}],
                "options": {"temperature": temperature, "seed": 42, "num_predict": max_tokens}})
            reply = r.json()["message"]["content"].strip()
            if record:
                saved = json.load(open(record)) if os.path.exists(record) else {}
                saved[key] = {"model": OLLAMA_MODEL, "date": pd.Timestamp.now().strftime("%Y-%m-%d"), "prompt": prompt, "reply": reply}
                json.dump(saved, open(record, "w"), indent=1, ensure_ascii=False)
            return reply, f"{OLLAMA_MODEL} via Ollama on this computer"
        except Exception:
            pass
    saved = _saved_replies().get(key)
    if saved:
        return saved["reply"], f"saved reply of {saved['model']} ({saved['date']}); connect Gemini or Ollama for a live answer"
    return None, "no model connected: add GEMINI_API_KEY in Colab Secrets, or install Ollama"

print("ask_llm() is ready.")
''')

DATA_CREDIT = ("Daily weather: NASA POWER (public domain) · research papers: OpenAlex records (CC0 metadata; abstracts only from Creative Commons open-access works) · farmer conversations and the advisory knowledge base: written for teaching")
