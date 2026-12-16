"""Case study 2 (s3): load the agent code (scripts/s3_code.py) into a namespace for the build scripts."""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

import s3_code

ROOT = Path(__file__).resolve().parents[1]


def namespace(parts=("WEATHER", "ET0", "WATER", "BLIGHT", "SCHEMAS", "ROUTER", "SCORE", "BACKTEST", "VOI")):
    ns = {"os": os, "json": json, "np": np, "pd": pd, "__name__": "s3_env_ns",
          "data_path": lambda name: str(ROOT / "data" / name)}
    for p in parts:
        exec(getattr(s3_code, p), ns)
    return ns
