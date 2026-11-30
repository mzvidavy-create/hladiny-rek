"""Stáhne aktuální hydrologická data ČHMÚ a uloží je do jednoho souboru data/latest.json.
Spouští ho GitHub Actions každých 30 minut. Použití: python scripts/fetch.py <výstupní složka>"""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

BASE = os.environ.get("CHMI_BASE", "https://opendata.chmi.cz/hydrology/now").rstrip("/")
OUT = sys.argv[1] if len(sys.argv) > 1 else "site"
UA = {"User-Agent": "hladiny-rek-cr/1.0 (+GitHub Pages)"}

def get(url, tries=3):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if a == tries - 1: raise
            time.sleep(2 * (a + 1))

def num(v):
    try: return None if v in (None, "") else float(str(v).replace(",", "."))
    except ValueError: return None

meta_raw = get(f"{BASE}/metadata/meta1.json")
inner = meta_raw.get("data", {}).get("data", meta_raw.get("data", meta_raw))
head = inner["header"] if isinstance(inner["header"], list) else [h.strip() for h in inner["header"].split(",")]
meta = [dict(zip(head, row)) for row in inner["values"]]
meta = [m for m in meta if m.get("objID")]

def mins(dt):  # minuty od 1970 (UTC) – kratší zápis času
    return int(datetime.strptime(dt.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z").timestamp() // 60)

def station(m):
    oid = m["objID"]
    try: raw = get(f"{BASE}/data/{oid}.json")
    except Exception as e: return oid, {"err": str(e)[:120]}
    out = {}
    for ts in (raw.get("objList") or [{}])[0].get("tsList", []):
        k = ts.get("tsConID"); d = [x for x in ts.get("tsData", []) if num(x.get("value")) is not None]
        if not d: continue
        if k in ("H", "Q"):
            pts = d[::-1][::6][::-1]           # hodinové body, poslední měření vždy zahrnuto
            out[k] = [[mins(x["dt"]), num(x["value"])] for x in pts]
        elif k in ("TH", "T"):
            out["T"] = [d[-1]["dt"], num(d[-1]["value"])]
    return oid, out

with ThreadPoolExecutor(16) as ex:
    data = dict(ex.map(station, meta))

ok = sum(1 for v in data.values() if "H" in v or "Q" in v)
print(f"Stanic v metadatech: {len(meta)}, s daty: {ok}, chyb: {sum(1 for v in data.values() if 'err' in v)}")
if ok == 0: sys.exit("Žádná data – nasazení se přeskakuje, zůstane předchozí verze.")
os.makedirs(f"{OUT}/data", exist_ok=True)
with open(f"{OUT}/data/latest.json", "w", encoding="utf-8") as f:
    json.dump({"v": 2, "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": BASE,
               "meta": meta, "data": data}, f, ensure_ascii=False, separators=(",", ":"))
print("Zapsáno", f"{OUT}/data/latest.json", os.path.getsize(f"{OUT}/data/latest.json") // 1024, "kB")
