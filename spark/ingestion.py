"""Download official USGS earthquake records in bounded monthly requests."""
from __future__ import annotations
import json
from datetime import date
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

API = "https://earthquake.usgs.gov/fdsnws/event/1/query"
FIELDS = ["event_id", "time", "latitude", "longitude", "depth_km", "magnitude", "mag_type", "place", "event_type", "felt", "alert", "tsunami"]

def fetch_usgs(output: Path, start: date = date(2015, 1, 1), end: date | None = None, min_magnitude: float = 2.5) -> int:
    end = end or date.today()
    output.parent.mkdir(parents=True, exist_ok=True)
    periods = []
    cursor = date(start.year, start.month, 1)
    while cursor < end:
        next_month = date(cursor.year + (cursor.month == 12), 1 if cursor.month == 12 else cursor.month + 1, 1)
        period_end = min(next_month, end)
        periods.append((cursor, period_end))
        cursor = period_end

    def fetch_period(period):
        begin, finish = period
        params = {"format":"geojson", "starttime":begin.isoformat(), "endtime":finish.isoformat(), "minmagnitude":min_magnitude, "orderby":"time-asc", "limit":20000}
        response = requests.get(API, params=params, timeout=90)
        response.raise_for_status()
        result = []
        for feature in response.json().get("features", []):
            p = feature.get("properties", {})
            xyz = feature.get("geometry", {}).get("coordinates", [None, None, None])
            result.append({"event_id": feature.get("id"), "time": p.get("time"), "longitude": xyz[0], "latitude": xyz[1], "depth_km": xyz[2], "magnitude": p.get("mag"), "mag_type": p.get("magType"), "place": p.get("place"), "event_type": p.get("type"), "felt": p.get("felt"), "alert": p.get("alert"), "tsunami": p.get("tsunami")})
        return result

    rows = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fetch_period, period): period for period in periods}
        for i, future in enumerate(as_completed(futures), 1):
            rows.extend(future.result())
            if i % 12 == 0 or i == len(periods): print(f"USGS monthly requests completed: {i}/{len(periods)}", flush=True)
    import pandas as pd
    df = pd.DataFrame(rows, columns=FIELDS).drop_duplicates("event_id")
    df.to_csv(output, index=False)
    output.with_suffix(".source.json").write_text(json.dumps({"source":"USGS FDSN Event Web Service", "url":API, "retrieved_utc":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(), "start":start.isoformat(), "end_exclusive":end.isoformat(), "minimum_magnitude":min_magnitude, "records":len(df)}, indent=2), encoding="utf-8")
    return len(df)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--output", default="data/raw/usgs_earthquakes.csv"); ap.add_argument("--start", default="2015-01-01"); ap.add_argument("--min-magnitude", type=float, default=2.5)
    a = ap.parse_args(); print(f"Retrieved {fetch_usgs(Path(a.output), date.fromisoformat(a.start), min_magnitude=a.min_magnitude):,} USGS records")
