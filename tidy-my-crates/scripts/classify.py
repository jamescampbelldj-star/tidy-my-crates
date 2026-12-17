#!/usr/bin/env python3
"""STEP 2 — READ-ONLY. Propose a style / decade / version for every track. Writes <work>/proposals.csv,
<work>/unresolved-artists.csv (for Claude to judge), and <work>/proposal-summary.txt.
Reads <work>/config.json (written after the interview) and optional <work>/artist-styles.csv (artist,style).
Usage: python3 -I classify.py [--work tidy-work]"""
import sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import argparse, collections, csv, json, pathlib, re, unicodedata

HERE = pathlib.Path(__file__).resolve().parent
ap = argparse.ArgumentParser(); ap.add_argument("--work", default="tidy-work"); a = ap.parse_args()
work = pathlib.Path(a.work)
tracks = json.load(open(work / "library.json", encoding="utf-8"))
catalog = json.load(open(HERE.parent / "references/styles.json", encoding="utf-8"))["styles"]
cfg = json.load(open(work / "config.json", encoding="utf-8-sig")) if (work / "config.json").exists() else {}
active = cfg.get("styles") or [s["name"] for s in catalog]
catalog = [s for s in catalog if s["name"] in active]
decade_styles = set(cfg.get("decade_styles", [s["name"] for s in catalog if s["decade"]]))
DECADES = [(1950, "50s"), (1960, "60s"), (1970, "70s"), (1980, "80s"), (1990, "90s"), (2000, "2000s"), (2010, "2010s"), (2020, "2020s")]

def decade(y):
    y = int(y or 0)
    if y < 1950 or y > 2035: return ""
    return [d for lo, d in DECADES if y >= lo][-1]

def kw_re(s):
    return re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(k) for k in s["keywords"]) + r")(?![a-z0-9])")
rules = [(s["name"], kw_re(s)) for s in catalog]

def fold(t):   # "Reggaetón" / "Électro" match the plain keywords "reggaeton" / "electro"
    out, base = [], ""   # strip accents from Latin letters only (Japanese/Korean/Cyrillic marks are kept)
    for c in unicodedata.normalize("NFD", t or ""):
        if unicodedata.combining(c) and base and base < "\u0250": continue
        out.append(c)
        if not unicodedata.combining(c): base = c
    return unicodedata.normalize("NFC", "".join(out))

def by_genre(text):
    text = fold(text)
    parts = [p.strip().lower() for p in re.split(r"[;,/|]+(?!\s*r)", text or "") if p.strip()] or []
    for p in parts + [(text or "").lower()]:
        for name, rx in rules:
            if rx.search(p): return name
    return ""

def lead_artist(a):
    a = fold(a).lower()
    return re.split(r"\s+(?:feat\.?|ft\.?|featuring|x|&|vs\.?|and|with)\s+|,|;", a)[0].strip()

curated = {}
if (work / "artist-styles.csv").exists():
    for r in csv.reader(open(work / "artist-styles.csv", encoding="utf-8-sig")):
        if len(r) >= 2 and r[1].strip() in {s["name"] for s in catalog}: curated[fold(r[0].strip()).lower()] = r[1].strip()

rows = []
for t in tracks:
    text = f"{t.get('title','')}"
    st = by_genre(t.get("genre"))
    rows.append({"id": t["id"], "artist": t.get("artist") or "", "title": t.get("title") or "", "genre": t.get("genre") or "",
                 "year": t.get("year") or 0, "bpm": t.get("bpm") or 0, "style": st, "source": "genre tag" if st else "",
                 "confidence": "high" if st else "", "decade": decade(t.get("year")),
                 "version": "Clean" if re.search(r"\(\s*[^)]*clean[^)]*\)|\bclean\b", text, re.I) else
                            "Dirty" if re.search(r"\(\s*[^)]*(dirty|explicit)[^)]*\)", text, re.I) else "",
                 "remix": "Remix" if re.search(r"(?<![a-z])(remix|rmx|bootleg|rework|flip|vip)(?![a-z])", text, re.I) else ""})

# pass 2: Claude's artist judgements, then an artist's own majority style
seen = collections.defaultdict(collections.Counter)
for r in rows:
    if r["style"]: seen[lead_artist(r["artist"])][r["style"]] += 1
for r in rows:
    if r["style"]: continue
    k = lead_artist(r["artist"])
    if k in curated:
        r["style"], r["source"], r["confidence"] = curated[k], "artist judgement (Claude)", "medium"
    elif k and sum(seen[k].values()) >= 3:
        s, n = seen[k].most_common(1)[0]
        if n / sum(seen[k].values()) >= 0.7:
            r["style"], r["source"], r["confidence"] = s, "artist's other tracks", "medium"
for r in rows:
    if r["style"] not in decade_styles: r["decade"] = r["decade"] if r["style"] in decade_styles else ""
    if not r["style"]: r["confidence"] = "none"
fields = list(rows[0].keys())
with open(work / "proposals.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows)

un = collections.defaultdict(list)
for r in rows:
    if not r["style"] and r["artist"]: un[lead_artist(r["artist"])].append(r["title"])
with open(work / "unresolved-artists.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["artist", "tracks", "sample titles"])
    for k, v in sorted(un.items(), key=lambda x: -len(x[1])):
        w.writerow([k, len(v), " | ".join(v[:3])])

c = collections.Counter(r["style"] or "(needs sorting)" for r in rows)
lines = [f"Tracks: {len(rows)}", "", "By style:"] + [f"  {n:6d}  {k}" for k, n in c.most_common()] + \
        ["", "By source: " + str(dict(collections.Counter(r["source"] or "none" for r in rows))),
         f"Unresolved artists (Claude can judge these): {len(un)}  -> {work/'unresolved-artists.csv'}"]
open(work / "proposal-summary.txt", "w", encoding="utf-8").write("\n".join(lines)); print("\n".join(lines))
