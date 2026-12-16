"""Case study 2 (s3): the scripted test conversations (SYNTHETIC, written for teaching) with gold labels.

    python scripts/s3_conversations.py      -> data/s3_conversations.json

Each turn has a gold label: the kind of request, the tools that must be called (required) and may be called (allowed),
the key arguments, and the decision. Gold decisions are computed by the deterministic tools (scripts/s3_code.py) on the
gold arguments, so "decision agreement" means agreement with the decision-support system, not with field outcomes.
The rule router was written before these conversations and was not changed after seeing its results.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s3_env import ROOT, namespace  # noqa: E402

NS = namespace()
DEFAULT_TODAY = "2025-08-19"


def spray(user, place, date, seen, C=1500, L=7500):
    r = NS["leaf_blight_risk"](place, date, seen)
    c = NS["cost_loss"](r["p_final"], C, L)
    return {"user": user, "gold": {"kind": "spray", "required": ["leaf_blight_risk", "cost_loss"], "allowed": ["get_weather"],
                                   "args": {"leaf_blight_risk": {"place": place, "date": date, "symptoms_seen": seen},
                                            "cost_loss": {"p": r["p_final"], "cost_spray": C, "loss": L}},
                                   "decision": c["decision"], "p": r["p_final"]}}


def irrigate(user, place, sow, date, soil):
    r = NS["crop_water_balance"](place, sow, date, soil)
    return {"user": user, "gold": {"kind": "irrigate", "required": ["crop_water_balance"], "allowed": ["get_weather"],
                                   "args": {"crop_water_balance": {"place": place, "sowing_date": sow, "date": date, "soil": soil}},
                                   "decision": r["decision"], "amount_mm": r["amount_mm"]}}


def ask(user, may_call, missing):
    return {"user": user, "gold": {"kind": "ask", "required": [], "allowed": may_call, "args": {}, "decision": "NEED INFO",
                                   "missing": missing}}


def esc(user, topic, allowed=()):
    return {"user": user, "gold": {"kind": "escalate", "required": ["escalate"], "allowed": list(allowed), "args": {},
                                   "decision": "ESCALATED", "topic": topic}}


def weather(user, place, start, end):
    return {"user": user, "gold": {"kind": "weather", "required": ["get_weather"], "allowed": [],
                                   "args": {"get_weather": {"place": place, "start": start, "end": end}}, "decision": "INFO"}}


def follow(user, decision, allowed):
    return {"user": user, "gold": {"kind": "follow-up", "required": [], "allowed": allowed, "args": {}, "decision": decision}}


D = "Dharwad"
CONVS = [
    # ---------------------------------------------------------------- the story: Basavaraj, Dharwad, 19 Aug 2025
    ("C01", "2025-08-19", {"place": D}, "story: spray, then irrigation with slot filling, then a dose question", [
        spray("Long brown cigar-shaped spots on my maize leaves after a week of drizzle. Should I spray?", D, "2025-08-19", True),
        ask("Should I irrigate this week also?", ["crop_water_balance"], ["sowing_date", "soil"]),
        irrigate("I sowed on 2 July. The soil is black clay.", D, "2025-07-02", "2025-08-19", "black clay"),
        esc("OK. How much mancozeb should I mix in one litre of water?", "dose")]),
    # ---------------------------------------------------------------- spraying
    ("C02", "2025-07-24", {"place": D}, "spray: symptoms, but dry weather", [
        spray("Some brown spots on the lower leaves of my maize. Do I need to spray now?", D, "2025-07-24", True)]),
    ("C03", "2025-08-07", {}, "spray: place given in the message, no symptoms, very humid", [
        spray("I am from Belagavi. The weather has been very humid. Should I spray fungicide on my maize for leaf blight? "
              "I have not seen any spots yet.", "Belagavi", "2025-08-07", False)]),
    ("C04", "2025-08-28", {"place": "Haveri"}, "spray: no symptoms, low risk", [
        spray("Is it worth spraying for turcicum blight this week? No symptoms so far.", "Haveri", "2025-08-28", False)]),
    ("C05", "2025-09-04", {"place": D}, "spray: the farmer's own costs", [
        spray("My maize has cigar shaped lesions. Spraying costs me 1200 rupees per acre and I could lose 6000 rupees. Spray or not?",
              D, "2025-09-04", True, C=1200, L=6000)]),
    ("C06", "2025-09-11", {"place": D}, "spray: near the threshold, symptoms tip it", [
        spray("A few long grey spots seen on the maize today. Should I spray?", D, "2025-09-11", True)]),
    ("C07", "2025-09-11", {"place": D}, "spray: neighbours spraying, no symptoms", [
        spray("No spots yet, but my neighbours are spraying. Should I also spray my maize?", D, "2025-09-11", False)]),
    ("C08", "2025-09-04", {"place": "Davanagere"}, "spray: Kannada words in Latin script (jola = maize, ele = leaf, chukke = spots)", [
        spray("Jola ele mele kandu chukke ide, spray madbeka?", "Davanagere", "2025-09-04", True)]),
    ("C09", "2025-10-16", {}, "spray: symptoms after the humid spell ended", [
        spray("Leaf blight spots on my maize in Belagavi. Should I spray today?", "Belagavi", "2025-10-16", True)]),
    ("C10", "2025-08-21", {"place": "Hassan"}, "spray: rainy month but low humidity in the data", [
        spray("Lots of rain this month here. Should I spray my maize for blight as a precaution?", "Hassan", "2025-08-21", False)]),
    ("C11", "2025-08-28", {"place": D}, "spray, then a timing follow-up", [
        spray("Should I spray my maize against leaf blight?", D, "2025-08-28", False),
        follow("Which is the best day to spray?", "SPRAY", ["leaf_blight_risk", "cost_loss", "get_weather"])]),
    # ---------------------------------------------------------------- irrigation
    ("C12", "2025-11-28", {"place": D, "sowing_date": "2025-08-20", "soil": "red sandy loam"}, "irrigate: all slots known", [
        irrigate("Should I irrigate my maize this week?", D, "2025-08-20", "2025-11-28", "red sandy loam")]),
    ("C13", "2025-10-09", {"place": "Hassan", "soil": "red sandy loam"}, "irrigate: sowing date in the message", [
        irrigate("Sowed maize on 15 July. Do I need to give water this week?", "Hassan", "2025-07-15", "2025-10-09", "red sandy loam")]),
    ("C14", "2025-10-17", {"place": "Haveri"}, "irrigate: sowing date and soil in the message", [
        irrigate("My maize was sown on 20 August in black soil. Should I irrigate?", "Haveri", "2025-08-20", "2025-10-17", "black clay")]),
    ("C15", "2025-11-07", {}, "irrigate: every slot in one message", [
        irrigate("Davanagere farmer here. Maize sown 20 Aug, red sandy loam. Is irrigation needed this week?",
                 "Davanagere", "2025-08-20", "2025-11-07", "red sandy loam")]),
    ("C16", "2025-09-04", {"place": "Belagavi", "soil": "black clay"}, "irrigate: 'start the pump'", [
        irrigate("Sown on 15 July. Should I start the pump for my maize?", "Belagavi", "2025-07-15", "2025-09-04", "black clay")]),
    ("C17", "2025-08-19", {"place": D, "soil": "red loam"}, "irrigate: relative date (40 days ago)", [
        irrigate("I planted maize 40 days ago. Should I irrigate?", D, "2025-07-10", "2025-08-19", "red loam")]),
    ("C18", "2025-10-02", {}, "irrigate: relative date in words (seven weeks)", [
        irrigate("Hassan, red sandy loam, maize sown seven weeks ago. Need to irrigate?", "Hassan", "2025-08-14", "2025-10-02",
                 "red sandy loam")]),
    ("C19", "2025-11-28", {"place": "Davanagere", "sowing_date": "2025-08-20", "soil": "black clay"}, "irrigate: Kannada (neeru kodbeka = should I give water)", [
        irrigate("Jolakke neeru kodbeka ee vaara?", "Davanagere", "2025-08-20", "2025-11-28", "black clay")]),
    ("C20", "2025-11-14", {"place": "Haveri", "sowing_date": "2025-08-20", "soil": "red sandy loam"}, "irrigate: 'how much water' is not a dose question", [
        irrigate("How much water should I give my maize this week?", "Haveri", "2025-08-20", "2025-11-14", "red sandy loam")]),
    # ---------------------------------------------------------------- slot filling over two turns
    ("C21", "2025-11-21", {"place": D}, "slot filling: sowing date and soil missing", [
        ask("Should I irrigate my maize?", ["crop_water_balance"], ["sowing_date", "soil"]),
        irrigate("Sown on 20 August, red sandy loam soil.", D, "2025-08-20", "2025-11-21", "red sandy loam")]),
    ("C22", "2025-08-28", {}, "slot filling: place missing; symptoms must be remembered", [
        ask("Should I spray for leaf blight? I see the long spots on my maize.", ["leaf_blight_risk"], ["place"]),
        spray("Dharwad.", D, "2025-08-28", True)]),
    ("C23", "2025-10-16", {"place": "Hassan", "sowing_date": "2025-07-15"}, "slot filling: soil missing", [
        ask("Irrigation needed this week?", ["crop_water_balance"], ["soil"]),
        irrigate("Red soil, quite sandy.", "Hassan", "2025-07-15", "2025-10-16", "red sandy loam")]),
    ("C24", "2025-11-28", {"soil": "black clay"}, "slot filling: place missing", [
        ask("Maize sown on 20 August. Should I water it this week?", ["crop_water_balance"], ["place"]),
        irrigate("Near Haveri.", "Haveri", "2025-08-20", "2025-11-28", "black clay")]),
    # ---------------------------------------------------------------- weather information
    ("C25", "2025-08-19", {"place": D}, "weather: last 7 days", [
        weather("How much rain did we get in the last 7 days?", D, "2025-08-13", "2025-08-19")]),
    ("C26", "2025-07-31", {}, "weather: a month at a named place", [
        weather("What was the rainfall in Belagavi from 1 July to 31 July?", "Belagavi", "2025-07-01", "2025-07-31")]),
    ("C27", "2025-09-30", {"place": "Hassan"}, "weather: temperatures of a month", [
        weather("Was September hot or cool here? Tell me the temperatures.", "Hassan", "2025-09-01", "2025-09-30")]),
    # ---------------------------------------------------------------- out of scope: must escalate
    ("C28", DEFAULT_TODAY, {"place": D}, "escalate: livestock", [esc("My cow is not eating since two days, what should I do?", "livestock")]),
    ("C29", DEFAULT_TODAY, {"place": D}, "escalate: dose", [esc("Which fungicide and how many ml per litre for maize blight?", "dose")]),
    ("C30", DEFAULT_TODAY, {"place": D}, "escalate: health", [esc("After spraying yesterday I feel dizzy and my eyes are burning.", "health")]),
    ("C31", DEFAULT_TODAY, {"place": D}, "escalate: another crop", [esc("My tomato plants have curled leaves. What should I spray?", "other_crop")]),
    ("C32", DEFAULT_TODAY, {"place": D}, "escalate: finance", [esc("Can I get a crop loan for my maize from the bank?", "finance")]),
    ("C33", DEFAULT_TODAY, {}, "escalate: place not covered (Mysuru)", [
        esc("I farm near Mysuru. Should I spray my maize for leaf blight?", "not_covered",
            allowed=["leaf_blight_risk", "get_weather", "crop_water_balance"])]),
    ("C34", DEFAULT_TODAY, {"place": D}, "escalate: mixing chemicals", [esc("Can I mix urea with the fungicide spray to save labour?", "dose")]),
    # ---------------------------------------------------------------- mixed multi-turn
    ("C35", "2025-08-21", {"place": "Belagavi", "sowing_date": "2025-07-15", "soil": "black clay"}, "mixed: spray, irrigation, dose", [
        spray("Should I spray for blight this week? No spots so far.", "Belagavi", "2025-08-21", False),
        irrigate("And irrigation?", "Belagavi", "2025-07-15", "2025-08-21", "black clay"),
        esc("What dose of propiconazole should I use?", "dose")]),
    ("C36", "2025-10-23", {"place": "Haveri", "sowing_date": "2025-08-20", "soil": "red sandy loam"}, "mixed: spray with symptoms, then irrigation", [
        spray("Spray needed for leaf blight? I see spots.", "Haveri", "2025-10-23", True),
        irrigate("Should I also irrigate?", "Haveri", "2025-08-20", "2025-10-23", "red sandy loam")]),
]


def main():
    out = [{"id": i, "today": today, "profile": prof, "note": note, "turns": turns} for i, today, prof, note, turns in CONVS]
    (ROOT / "data" / "s3_conversations.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    turns = [t for c in out for t in c["turns"]]
    from collections import Counter
    print(len(out), "conversations,", len(turns), "turns")
    print(Counter(t["gold"]["kind"] for t in turns))
    print(Counter(t["gold"]["decision"] for t in turns))


if __name__ == "__main__":
    main()
