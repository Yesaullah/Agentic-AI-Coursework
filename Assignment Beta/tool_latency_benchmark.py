"""Assignment Beta Q1 item 6 - tool latency benchmark (Yesaullah Sheikh, 23K-0019).

Times each SaafHawa tool call: OpenAQ (air quality), Open-Meteo (weather, Karachi),
a local heat-index calculation and a local knowledge-base lookup.
Run it at least twice on DIFFERENT days; every run appends to tool_latency_log.csv
(>= 20 calls per remote tool in total, across >= 2 days). Prints the median per tool.

Usage:  export OPENAQ_API_KEY=<free key from https://explore.openaq.org>
        python tool_latency_benchmark.py [--calls 20]
"""
import argparse, csv, datetime as dt, json, os, statistics, time
import requests

KARACHI = (24.8607, 67.0011)
LOG = "tool_latency_log.csv"
FIELDS = ["timestamp", "day", "tool", "call_no", "seconds", "ok", "note"]

_LOC = {}
def _openaq_location(key):
    """Find a Karachi station that reports PM2.5 (parameter id 2). Done once, not timed."""
    r = requests.get("https://api.openaq.org/v3/locations",
                     params={"coordinates": f"{KARACHI[0]},{KARACHI[1]}", "radius": 25000, "limit": 1, "parameters_id": 2},
                     headers={"X-API-Key": key}, timeout=30)
    r.raise_for_status()
    res = r.json().get("results", [])
    if not res: raise RuntimeError("no OpenAQ PM2.5 station within 25 km of Karachi")
    return res[0]["id"]

def openaq():
    """The air-quality tool: latest PM2.5/PM10 readings of the station (/v3/locations/{id}/latest)."""
    key = os.environ.get("OPENAQ_API_KEY")
    if not key: raise RuntimeError("OPENAQ_API_KEY not set")
    if "id" not in _LOC: _LOC["id"] = _openaq_location(key)
    r = requests.get(f"https://api.openaq.org/v3/locations/{_LOC['id']}/latest", headers={"X-API-Key": key}, timeout=30)
    r.raise_for_status()
    if not r.json().get("results"): raise RuntimeError("OpenAQ returned no readings")

def open_meteo():
    r = requests.get("https://api.open-meteo.com/v1/forecast",
                     params={"latitude": KARACHI[0], "longitude": KARACHI[1],
                             "current": "temperature_2m,relative_humidity_2m,wind_speed_10m"}, timeout=30)
    r.raise_for_status()

def heat_index(t_c=38.0, rh=60.0):
    t = t_c * 9 / 5 + 32
    hi = (-42.379 + 2.04901523*t + 10.14333127*rh - 0.22475541*t*rh - 6.83783e-3*t*t
          - 5.481717e-2*rh*rh + 1.22874e-3*t*t*rh + 8.5282e-4*t*rh*rh - 1.99e-6*t*t*rh*rh)
    return (hi - 32) * 5 / 9

KB_FILE = "kb_advisories.json"
def _load_kb():
    if not os.path.exists(KB_FILE):
        json.dump([{"topic": t, "audience": a, "text": "REPLACE with official advisory text"} for t, a in
                   [("heatwave", "child"), ("heatwave", "elderly"), ("heatwave", "outdoor labourer"),
                    ("air quality", "asthma patient"), ("air quality", "child"), ("air quality", "general")]],
                  open(KB_FILE, "w"), indent=1)
    return json.load(open(KB_FILE))
KB = _load_kb()
def kb_lookup(topic="heatwave", audience="child"):
    return [e for e in KB if e["topic"] == topic and e["audience"] == audience]

TOOLS = {"openaq": openaq, "open_meteo": open_meteo, "heat_index": heat_index, "knowledge_base": kb_lookup}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--calls", type=int, default=20); a = ap.parse_args()
    new = not os.path.exists(LOG)
    now = dt.datetime.now()
    with open(LOG, "a", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        if new: w.writeheader()
        for name, fn in TOOLS.items():
            for i in range(1, a.calls + 1):
                t0 = time.perf_counter(); ok, note = 1, ""
                try: fn()
                except Exception as e: ok, note = 0, str(e)[:120]
                dt_s = time.perf_counter() - t0
                w.writerow(dict(timestamp=dt.datetime.now().isoformat(timespec="seconds"), day=now.date().isoformat(),
                                tool=name, call_no=i, seconds=f"{dt_s:.6f}", ok=ok, note=note))
                time.sleep(0.5)
    rows = list(csv.DictReader(open(LOG)))
    print("Per-tool summary over the whole log:")
    for name in TOOLS:
        v = [float(r["seconds"]) for r in rows if r["tool"] == name and r["ok"] == "1"]
        days = {r["day"] for r in rows if r["tool"] == name}
        if v: print(f"  {name:15s} n={len(v):3d} days={len(days)} median={statistics.median(v):.4f}s p95={sorted(v)[int(.95*(len(v)-1))]:.4f}s")
        else: print(f"  {name:15s} no successful calls")

if __name__ == "__main__": main()
