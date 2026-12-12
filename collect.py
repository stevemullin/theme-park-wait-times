"""Collect posted wait times for Universal Orlando's three theme parks.

Run once per snapshot (GitHub Actions runs it on a schedule). Appends one row per
ride to data/YYYY-MM.csv. Standard library only, Python 3.9+.
Primary source: ThemeParks.wiki live API. Fallback: Queue-Times.com
("Powered by Queue-Times.com", https://queue-times.com).
"""
import csv, json, os, re, sys, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
PARKS = {
    # name: (ThemeParks.wiki entity id, Queue-Times park id)
    "Universal Studios Florida": ("eb3f4560-2383-4a36-9152-6b3e5ed6bc57", 65),
    "Islands of Adventure": ("267615cc-8943-4c2a-ae2c-5da728ca591f", 64),
    "Epic Universe": ("12dbb85b-265f-44e6-bccf-f1faa17211fc", 334),
}
FIELDS = ["ts_utc", "ts_local", "park", "ride", "wait", "status", "source"]
UA = {"User-Agent": "universal-wait-times-collector"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def clean(name):
    name = re.sub(r"[™®©]", "", name or "")
    return re.sub(r"\s+", " ", name).strip(" !:")


def from_wiki(entity):
    rows = []
    for it in get(f"https://api.themeparks.wiki/v1/entity/{entity}/live").get("liveData", []):
        if it.get("entityType") != "ATTRACTION":
            continue
        status = (it.get("status") or "CLOSED").lower()
        wait = (it.get("queue") or {}).get("STANDBY", {}).get("waitTime")
        rows.append((clean(it.get("name")), wait if status == "operating" else None, status))
    return rows, "themeparks_wiki"


def from_queue_times(pid):
    rows = []
    for land in get(f"https://queue-times.com/parks/{pid}/queue_times.json").get("lands", []):
        for r in land.get("rides", []):
            is_open = bool(r.get("is_open"))
            rows.append((clean(r.get("name")), r.get("wait_time") if is_open else None, "operating" if is_open else "closed"))
    return rows, "queue_times"


def main():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    local = now.astimezone(ET)
    out = []
    for park, (entity, qt) in PARKS.items():
        try:
            rows, src = from_wiki(entity)
        except Exception as e:
            print(f"{park}: ThemeParks.wiki failed ({e}); trying Queue-Times", file=sys.stderr)
            try:
                rows, src = from_queue_times(qt)
            except Exception as e2:
                print(f"{park}: Queue-Times failed too ({e2})", file=sys.stderr)
                continue
        out += [[now.isoformat(), local.isoformat(), park, n, w, s, src] for n, w, s in rows]
        print(f"{park}: {len(rows)} rides via {src}")
    if not out:
        sys.exit("No data collected")
    path = os.path.join("data", local.strftime("%Y-%m") + ".csv")
    os.makedirs("data", exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(FIELDS)
        w.writerows(out)
    print(f"Wrote {len(out)} rows to {path}")


if __name__ == "__main__":
    main()
