"""Download ThemeParks.wiki daily ride history for Universal Orlando's parks.

Uses /v1/entity/{park}/history/daily, one row per ride per day with operating and
down minutes and standby wait min/median/mean/p90/max. Writes data/history_daily.csv.

How far back you can read depends on your ThemeParks.wiki plan: 7 days with no key,
30 on Free, 400 on Pro, the full archive (back to July 2021) on Business.
Set THEMEPARKS_API_KEY to send a key; leave it unset for the no-key window.
Usage: python themeparks_history.py [FROM YYYY-MM-DD] [TO YYYY-MM-DD]
"""
import csv, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

PARKS = {
    "Universal Studios Florida": "eb3f4560-2383-4a36-9152-6b3e5ed6bc57",
    "Islands of Adventure": "267615cc-8943-4c2a-ae2c-5da728ca591f",
    "Epic Universe": "12dbb85b-265f-44e6-bccf-f1faa17211fc",
}
BASE = "https://api.themeparks.wiki/v1/entity/"
KEY = os.environ.get("THEMEPARKS_API_KEY")
FIELDS = ["park", "ride_id", "ride", "entity_type", "date", "operating_minutes", "down_minutes",
          "scheduled_minutes", "wait_min", "wait_median", "wait_mean", "wait_p90", "wait_max",
          "inpark_wait_mean", "inpark_wait_p90", "first_operating_utc", "last_closed_utc"]


def get(url):
    while True:
        req = urllib.request.Request(url, headers={"User-Agent": "universal-wait-history", **({"x-api-key": KEY} if KEY else {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = json.loads(e.read() or b"{}")
            err = body.get("error", {})
            if e.code == 429:
                wait = int(err.get("retryAfter") or e.headers.get("Retry-After") or 60)
                print(f"rate limited, waiting {wait}s", file=sys.stderr)
                time.sleep(wait + 1)
                continue
            if e.code == 403 and err.get("type") == "HISTORY_WINDOW_EXCEEDED":
                return {"window_start": err.get("earliestAllowedDate")}
            raise


def main():
    start = sys.argv[1] if len(sys.argv) > 1 else "2021-07-03"
    end = sys.argv[2] if len(sys.argv) > 2 else (date.today() - timedelta(days=1)).isoformat()
    os.makedirs("data", exist_ok=True)
    out = os.path.join("data", "history_daily.csv")
    n = 0
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for park, pid in PARKS.items():
            url = BASE + pid + "/history/daily?" + urllib.parse.urlencode({"from": start, "to": end})
            while url:
                d = get(url)
                if "window_start" in d:  # plan does not reach back this far: start at the earliest allowed day
                    print(f"{park}: plan allows history from {d['window_start']}", file=sys.stderr)
                    url = BASE + pid + "/history/daily?" + urllib.parse.urlencode({"from": d["window_start"], "to": end})
                    continue
                for e in d.get("entities", []):
                    for day in e.get("days", []):
                        s, ip = day.get("standby") or {}, (day.get("inParkHours") or {})
                        ips = ip.get("standby") or {}
                        w.writerow([park, e.get("id"), e.get("name"), e.get("entityType"), day.get("date"),
                                    day.get("operatingMinutes"), day.get("downMinutes"), ip.get("scheduledMinutes"),
                                    s.get("min"), s.get("p50"), s.get("mean"), s.get("p90"), s.get("max"),
                                    ips.get("mean"), ips.get("p90"), day.get("firstOperatingAt"), day.get("lastClosedAt")])
                        n += 1
                url = d.get("next")
                print(f"{park}: through {d.get('range', {}).get('to')}")
    print(f"Wrote {n} ride-days to {out}")


if __name__ == "__main__":
    main()
