"""s1 (Notes): build-time computations that need PyTorch, run once before the notebook is built.

    ~/Desktop/Agromet_AI_CBP_2026/.venv/bin/python scripts/s1_precompute.py

Writes
  data/s1_scope_questions.csv   42 test questions: 30 in-scope questions with their gold advisory chunks and 12 out-of-scope
                                questions (the presenter's KrishiMitra test set, written for teaching), with the best bge cosine
                                to the 55 advisory chunks, the chunk it points at and whether that chunk is a gold one
  results/s1_next_token.json    real next-token probabilities of Qwen2.5-0.5B-Instruct for one prompt (theory A2, temperature)
  results/s1_precompute.json    summary numbers

bge-base-en-v1.5: AutoModel, CLS pooling, L2 normalisation, query prefix (as in the presenter's KrishiMitra).
"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from transformers import AutoModel, AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
DECK = Path.home() / "Desktop/AIMLAR/T2_Day16_Conversational_Agents/data"
BGE = "BAAI/bge-base-en-v1.5"
PREFIX = "Represent this sentence for searching relevant passages: "
torch.manual_seed(0)


def bge_embed(tok, model, texts):
    out = []
    with torch.no_grad():
        for i in range(0, len(texts), 16):
            x = tok(list(texts[i:i + 16]), padding=True, truncation=True, max_length=256, return_tensors="pt")
            h = model(**x).last_hidden_state[:, 0]
            out.append(torch.nn.functional.normalize(h, dim=-1).numpy())
    return np.vstack(out)


def scope_scores():
    kb = pd.read_csv(ROOT / "data" / "advisory_kb.csv")
    docs = (kb.title + ". " + kb.text).tolist()
    ev = pd.read_csv(DECK / "retrieval_eval.csv")
    ood = pd.read_csv(DECK / "ood_questions.csv")
    q = pd.concat([pd.DataFrame({"question": ev.question, "in_scope": True, "gold_ids": ev.gold_ids}),
                   pd.DataFrame({"question": ood.question, "in_scope": False, "gold_ids": ""})], ignore_index=True)
    tok = AutoTokenizer.from_pretrained(BGE)
    model = AutoModel.from_pretrained(BGE).eval()
    E = bge_embed(tok, model, docs)
    Q = bge_embed(tok, model, [PREFIX + s for s in q.question])
    S = Q @ E.T
    best = S.argmax(axis=1)
    q["best_cos_bge"] = S.max(axis=1).round(4)
    q["best_chunk_bge"] = kb.chunk_id.values[best]
    q["hit1_bge"] = [bool(g) and c in g.split("|") for c, g in zip(q.best_chunk_bge, q.gold_ids)]
    q.to_csv(ROOT / "data" / "s1_scope_questions.csv", index=False)
    tau = 0.62
    ins, outs = q[q.in_scope], q[~q.in_scope]
    return {"n_in": int(len(ins)), "n_out": int(len(outs)),
            "esc_in_at_062": int((ins.best_cos_bge < tau).sum()), "esc_out_at_062": int((outs.best_cos_bge < tau).sum()),
            "in_range": [float(ins.best_cos_bge.min()), float(ins.best_cos_bge.max())],
            "out_range": [float(outs.best_cos_bge.min()), float(outs.best_cos_bge.max())],
            "hit1_in": float(ins.hit1_bge.mean())}


PROMPT = "Long brown spots on maize leaves after a week of drizzle are most likely caused by"


SYSTEM = "You are an agricultural advisory assistant. Answer briefly."
QUESTION = ("Long brown cigar-shaped spots appeared on my maize leaves after a week of drizzle. "
            "What is the most likely disease? Answer with the disease name only.")


def next_token(chat):
    """chat=False: plain text completion of PROMPT; chat=True: the chat template with a system prompt and QUESTION."""
    name = "Qwen/Qwen2.5-0.5B-Instruct"
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).eval()
    if chat:
        text = tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": QUESTION}],
                                       tokenize=False, add_generation_prompt=True)
    else:
        text = PROMPT
    ids = tok(text, return_tensors="pt").input_ids
    with torch.no_grad():
        logits = model(ids).logits[0, -1].double()
    p = torch.softmax(logits, -1)
    top = torch.topk(logits, 12)
    toks = [tok.decode([int(i)]) for i in top.indices]
    prompt_tokens = [tok.decode([int(i)]) for i in ids[0]]
    # greedy continuation (temperature 0), 12 tokens
    with torch.no_grad():
        g = model.generate(ids, max_new_tokens=16, do_sample=False)
    cont = tok.decode(g[0, ids.shape[1]:], skip_special_tokens=True)
    return {"model": name, "chat": chat, "prompt": text, "system": SYSTEM if chat else "", "question": QUESTION if chat else PROMPT, "prompt_tokens": prompt_tokens, "n_prompt_tokens": int(ids.shape[1]),
            "vocab": int(logits.shape[0]), "tokens": toks, "logits": [round(float(v), 4) for v in top.values],
            "probs": [round(float(p[int(i)]), 5) for i in top.indices], "top12_mass": round(float(p[top.indices].sum()), 4),
            "greedy": cont, "date": time.strftime("%Y-%m-%d")}


if __name__ == "__main__":
    t0 = time.time()
    summ = scope_scores()
    nt = {"raw": next_token(False), "chat": next_token(True)}
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(nt, open(ROOT / "results" / "s1_next_token.json", "w"), indent=1, ensure_ascii=False)
    summ["seconds"] = round(time.time() - t0, 1)
    json.dump(summ, open(ROOT / "results" / "s1_precompute.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))
    for v in nt.values():
        print(json.dumps({k: v[k] for k in ("n_prompt_tokens", "tokens", "probs", "greedy", "top12_mass")}, ensure_ascii=False))
