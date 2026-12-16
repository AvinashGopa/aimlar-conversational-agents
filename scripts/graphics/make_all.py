"""Rebuild the Avyagraha graphical abstracts of the agents and decision support course into docs/assets/ga/ (16:9, 4800 x 2700).
Needs matplotlib, pandas and playwright (Chrome). Every number comes from results/*.json written by the builders
(s1_nb1_keys, s1_precompute, s1_llm_calls; s2_nb1_keys, s2_experiment; s3_nb1_keys, s3_llm_calls); each script asserts that
what it draws or quotes agrees with the notebook keys, and render() warns ("!! OVERFLOW") if content does not fit the canvas.
A case-study graphic is built only when its builder has finished (results/s2_quiz.json, results/s3_quiz.json)."""
import runpy, pathlib
here = pathlib.Path(__file__).resolve().parent
results = here.parents[1] / "results"
scripts = ["ga_notes.py", "ga_roadmap.py"]
for name, key in (("ga_cs1.py", "s2"), ("ga_cs2.py", "s3")):
    if (results / f"{key}_quiz.json").exists() and (results / f"{key}_nb1_keys.json").exists():
        scripts.append(name)
    else:
        print(f"skipping {name}: the {key} builder has not finished (results/{key}_quiz.json or {key}_nb1_keys.json missing)")
for s in scripts:
    runpy.run_path(str(here / s), run_name="__main__")
