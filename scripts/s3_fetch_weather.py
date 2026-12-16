"""Case study 2 (s3): fetch and cache NASA POWER daily weather for five maize-growing places in Karnataka, 2025.

    python scripts/s3_fetch_weather.py

Writes data/s3_weather_2025.csv (long format: place, date, 7 variables) and data/s3_locations.json
(name, lat, lon, elevation from the POWER response). NASA POWER is public domain; no key, no personal data.
"""
import io
import json
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
PLACES = {  # district headquarters (approximate coordinates), all in the northern / central transition maize belt
    "Dharwad": (15.46, 75.01),
    "Haveri": (14.79, 75.40),
    "Davanagere": (14.46, 75.92),
    "Belagavi": (15.85, 74.50),
    "Hassan": (13.00, 76.10),
}
PARAMS = "T2M,T2M_MAX,T2M_MIN,RH2M,PRECTOTCORR,WS2M,ALLSKY_SFC_SW_DWN"


def fetch(lat, lon, start="20250101", end="20251231"):
    url = ("https://power.larc.nasa.gov/api/temporal/daily/point"
           f"?parameters={PARAMS}&community=AG&longitude={lon}&latitude={lat}&start={start}&end={end}&format=JSON")
    r = requests.get(url, timeout=120, headers={"User-Agent": "aimlar-teaching-client"})
    r.raise_for_status()
    js = r.json()
    p = js["properties"]["parameter"]
    df = pd.DataFrame(p)
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df = df.replace(-999.0, float("nan"))
    return df, js["geometry"]["coordinates"][2]


def main():
    rows, locs = [], []
    for name, (lat, lon) in PLACES.items():
        df, elev = fetch(lat, lon)
        df = df[PARAMS.split(",")].round(2)
        df.insert(0, "place", name)
        df.index.name = "date"
        rows.append(df.reset_index())
        locs.append({"place": name, "lat": lat, "lon": lon, "elevation_m": round(float(elev), 1)})
        print(name, len(df), "days, elevation", elev, "missing", int(df.isna().sum().sum()))
        time.sleep(1)
    out = pd.concat(rows)
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    out.to_csv(ROOT / "data" / "s3_weather_2025.csv", index=False)
    (ROOT / "data" / "s3_locations.json").write_text(json.dumps(locs, indent=1))
    # consistency with the shared Dharwad file used by the other pages
    shared = pd.read_csv(ROOT / "data" / "weather_dharwad_2025.csv")
    mine = out[out.place == "Dharwad"].reset_index(drop=True)
    diff = (mine[["T2M", "RH2M", "PRECTOTCORR"]].values - shared[["T2M", "RH2M", "PRECTOTCORR"]].values)
    print("max |difference| vs shared Dharwad file:", abs(diff).max())


if __name__ == "__main__":
    main()
