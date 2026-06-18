#!/usr/bin/env python3
"""
Fetch REAL data for the ERCOT dashboard and write ercot-dashboard/_data.json.

  - Demand:      EIA API v2 (real ERCOT hourly demand).  Free key required.
  - Temperature: Open-Meteo archive API (no key), load-weighted Texas metros.
  - Price:       modeled from the REAL demand (EIA does not publish ERCOT prices).

USAGE
-----
1. Get a free EIA API key (instant): https://www.eia.gov/opendata/register.php
2. Run, passing the key by env var or flag:

       EIA_API_KEY=YOURKEY python fetch_real_data.py
       #   ...or...
       python fetch_real_data.py --key YOURKEY [--days 365]

3. Rebuild the page:

       python build_html.py        # bakes the real data into index.html

Only the Python standard library is used (urllib, json) - no pip installs.
"""
import os, sys, json, time, argparse, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone

EIA_URL = "https://api.eia.gov/v2/electricity/rto/region-data/data/"
OM_URL  = "https://archive-api.open-meteo.com/v1/archive"

# Load-weighted ERCOT metros (approx share of state load)
METROS = [
    ("Houston",     29.76, -95.37, 0.30),
    ("Dallas-FW",   32.78, -96.80, 0.32),
    ("Austin",      30.27, -97.74, 0.14),
    ("San Antonio", 29.42, -98.49, 0.14),
    ("West TX",     31.86, -102.37, 0.10),  # Permian / load growth
]

def _get(url, params):
    q = urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url + "?" + q, headers={"User-Agent": "ercot-dash"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def fetch_demand(key, start, end):
    """Real ERCOT hourly demand (GW) keyed by UTC 'YYYY-MM-DDTHH'."""
    out, offset = {}, 0
    while True:
        params = {
            "api_key": key, "frequency": "hourly", "data[0]": "value",
            "facets[respondent][]": "ERCO", "facets[type][]": "D",
            "start": start.strftime("%Y-%m-%dT%H"),
            "end":   end.strftime("%Y-%m-%dT%H"),
            "sort[0][column]": "period", "sort[0][direction]": "asc",
            "offset": offset, "length": 5000,
        }
        js = _get(EIA_URL, params)
        rows = js.get("response", {}).get("data", [])
        if not rows:
            break
        for row in rows:
            v = row.get("value")
            if v is not None:
                out[row["period"]] = float(v) / 1000.0   # MWh -> GW
        offset += len(rows)
        if len(rows) < 5000:
            break
        time.sleep(0.3)
    if not out:
        sys.exit("ERROR: EIA returned no demand rows. Check your API key and date range.")
    return out

def fetch_temp(start, end):
    """Load-weighted hourly temp (F) keyed by UTC 'YYYY-MM-DDTHH'."""
    acc, wsum = {}, 0.0
    s, e = start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
    for name, lat, lon, w in METROS:
        js = _get(OM_URL, {
            "latitude": lat, "longitude": lon, "start_date": s, "end_date": e,
            "hourly": "temperature_2m", "temperature_unit": "fahrenheit",
            "timezone": "GMT",
        })
        times = js["hourly"]["time"]; temps = js["hourly"]["temperature_2m"]
        for t, val in zip(times, temps):
            if val is None:
                continue
            k = t[:13]                      # 'YYYY-MM-DDTHH'
            acc[k] = acc.get(k, 0.0) + w * val
        wsum += w
        time.sleep(0.3)
    return {k: v / wsum for k, v in acc.items()}

def season(m):
    return "Winter" if m in (12,1,2) else "Spring" if m in (3,4,5) else "Summer" if m in (6,7,8) else "Fall"

def build(demand, temp):
    keys = sorted(set(demand) & set(temp))
    if len(keys) < 24*30:
        sys.exit(f"ERROR: only {len(keys)} aligned hours; need a wider window.")
    # group by day
    days = {}
    for k in keys:
        d = k[:10]
        days.setdefault(d, {"dem": [], "tmp": []})
        days[d]["dem"].append(demand[k]); days[d]["tmp"].append(temp[k])
    dates = sorted(days)
    peak = [round(max(days[d]["dem"]), 1) for d in dates]
    atmp = [round(sum(days[d]["tmp"]) / len(days[d]["tmp"]), 1) for d in dates]
    seasons = [season(int(d[5:7])) for d in dates]
    # price modeled from REAL demand (convex + scarcity)
    alld = [demand[k] for k in keys]
    cap = max(alld) * 1.02
    def price_of(dm):
        u = min(dm / cap, 1.0)
        p = 18 + (u ** 11) * 95
        if u > 0.92:
            p += (u - 0.92) * 9000
        return min(max(p, 9), 5000)
    hourly_price = [price_of(demand[k]) for k in keys]
    # daily avg/max price
    dp = {}
    for k in keys:
        dp.setdefault(k[:10], []).append(price_of(demand[k]))
    avgp = [round(sum(dp[d]) / len(dp[d]), 1) for d in dates]
    maxp = [round(max(dp[d]), 0) for d in dates]
    daily = dict(date=dates, peakDemand=peak, avgPrice=avgp, maxPrice=maxp, avgTemp=atmp)
    # seasonal hourly load profile
    prof = {}
    for s in ["Winter","Spring","Summer","Fall"]:
        buckets = [[] for _ in range(24)]
        for k in keys:
            if season(int(k[5:7])) == s:
                buckets[int(k[11:13])].append(demand[k])
        prof[s] = [round(sum(b)/len(b), 1) if b else 0 for b in buckets]
    scatter = [{"t": atmp[i], "d": peak[i], "s": seasons[i]} for i in range(len(dates))]
    sp = sorted(hourly_price, reverse=True); N = 240; H = len(sp)
    dur = [{"pct": round(100*i/N, 2), "price": round(sp[int(i/N*(H-1))], 0)} for i in range(N)]
    kpi = dict(peak=round(max(alld),1), avgPrice=round(sum(hourly_price)/H,1),
               maxPrice=round(max(hourly_price),0), twh=round(sum(alld)/1000,1),
               hrsAbove1000=int(sum(p>1000 for p in hourly_price)),
               avgDemand=round(sum(alld)/len(alld),1))
    meta = dict(real=True,
                source=f"Real ERCOT demand (EIA) + temperature (Open-Meteo), {dates[0]} to {dates[-1]}; price modeled from real demand")
    return dict(daily=daily, profile=prof, scatter=scatter, duration=dur, kpi=kpi, meta=meta)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", default=os.environ.get("EIA_API_KEY"))
    ap.add_argument("--days", type=int, default=365)
    a = ap.parse_args()
    if not a.key:
        sys.exit("ERROR: set EIA_API_KEY env var or pass --key. Get one free: https://www.eia.gov/opendata/register.php")
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(days=a.days)
    print(f"Fetching EIA ERCOT demand {start:%Y-%m-%d} .. {end:%Y-%m-%d} ...")
    demand = fetch_demand(a.key, start, end)
    print(f"  {len(demand)} hours of real demand.")
    print("Fetching Open-Meteo temperature ...")
    temp = fetch_temp(start, end)
    print(f"  {len(temp)} hours of temperature.")
    data = build(demand, temp)
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "_data.json"), "w") as f:
        json.dump(data, f)
    print("Wrote _data.json (real). Now run:  python build_html.py")

if __name__ == "__main__":
    main()
