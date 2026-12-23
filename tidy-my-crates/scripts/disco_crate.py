#!/usr/bin/env python3
"""Build an "Ultimate Disco" folder: 70s/80s hits, one BEST DJ version of each. Only adds; nothing else is touched.
Reads <work>/library.json (run survey.py first), references/disco-hits.txt and optional <work>/disco-hits-extra.txt
(same format). Writes <work>/disco-picks.csv, disco-review.csv, disco-missing.txt and undo-disco.json.
  python3 -I disco_crate.py            # dry run
  python3 -I disco_crate.py --apply
  python3 -I disco_crate.py --undo     # deletes only what this script made"""
import sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import argparse, collections, csv, json, pathlib, re, unicodedata
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lexapi

# (pattern, points, label). Matched against the text left over once song title and artist are removed.
SCORES = [
    (r"quanti[sz]ed?|qntz|re ?drum(?:med)?|fixed tempo|steady tempo", 40, "quantized"),
    (r"intro|dj edit", 30, "intro"),
    (r"extended|12 inch|12 (?:mix|version|single)|long version|full length|disco (?:mix|version)|club (?:mix|version)", 20, "extended"),
    (r"outro", 5, "outro"),
    (r"radio edit|single (?:edit|version)|7 inch", -5, "radio edit"),
    (r"short|quick hit|quickie|snip|qh", -25, "short edit"),
    (r"dub", -25, "dub"),
]
REMIX = r"remix|rmx|bootleg|rework|flip|vip|re ?edit|house|tech|mashup|mash up|blend|vs|segue|transition|trap|moombahton|nu disco|techno"
NEVER = (r"karaoke|tribute|made famous|in the style of|cover|acapp?ella|a capp?ella|acap|instrumental|live|medley|megamix|"
         r"re ?recorded|rerecorded|slowed|8d|sample|loop|interlude|commentary|demo|drumless|stems?")
VERSION_WORDS = set("""version mix edit original remaster remastered single album radio extended club disco long short full length intro outro
clean dirty explicit quantized quantised quantize redrum redrummed drum re dj 12 7 inch part pt 1 2 feat ft featuring with bpm stereo mono
the and a remix rmx bootleg rework flip vip house live acapella acappella instrumental karaoke dub hd hq hype""".split())
LOSSLESS = {".wav", ".aif", ".aiff", ".flac", ".alac"}

def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c)).lower()
    s = re.sub(r"['’‘`]", "", s).replace("&", " and ")
    s = re.sub(r"\b((?:[a-z]\.){2,})", lambda m: m.group(1).replace(".", "") + " ", s)      # Y.M.C.A. -> ymca
    s = re.sub(r'(\d)\s*(?:"|”|\'\')', r"\1 inch ", s)
    w = re.sub(r"[^\w]+|_", " ", s).split()
    return " ".join("and" if x == "n" else x[:-1] if len(x) > 4 and x.endswith("ing") else x for x in w)

def word(rx, text): return re.search(rf"(?<!\w)(?:{rx})(?!\w)", text)

def load_hits(work):
    hits = []
    for p in (HERE.parent / "references/disco-hits.txt", work / "disco-hits-extra.txt"):
        if not p.exists(): continue
        for n, line in enumerate(open(p, encoding="utf-8-sig"), 1):
            line = line.strip()
            if not line or line.startswith("#"): continue
            f = [x.strip() for x in line.split("|")]
            if len(f) != 3 or not f[2].isdigit(): sys.exit(f"{p} line {n}: expected artist|title|year")
            hits.append({"artist": f[0].split(";")[0], "title": f[1].split(";")[0], "year": int(f[2]),
                         "artists": [set(norm(a).split()) - {"the", "and"} for a in f[0].split(";")],
                         "titles": sorted({norm(t) for t in f[1].split(";")}, key=len, reverse=True)})
    return hits

def title_forms(title):
    """The title itself, without brackets, and the part after an "Artist - " prefix."""
    out = []
    for t in [title] + ([title.split(" - ", 1)[1]] if " - " in title else []):
        for v in (t, re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", t)):
            if norm(v) and norm(v) not in out: out.append(norm(v))
    return out

def drop_the(s): return s[4:] if s.startswith("the ") else s

def match_title(forms, hit):
    for alias in hit["titles"]:
        a = drop_the(alias)
        for f in map(drop_the, forms):
            if f == a: return alias
            if f.startswith(a + " ") and all(w in VERSION_WORDS or w.isdigit() for w in f[len(a):].split()): return alias
    return None

def leftovers(t, alias=""):
    """Version wording: whatever is in the title and file name besides the song and artist."""
    stem = re.split(r"[\\/]", t.get("location") or "")[-1].rsplit(".", 1)[0]
    s = f" {norm(t.get('title'))} | {norm(stem)} "
    names = [drop_the(alias), norm(t.get("artist"))]
    for x in sorted(filter(None, names), key=len, reverse=True): s = s.replace(f" {x} ", "  ")
    return s

def rate(t, alias=""):
    """-> (kind, score, reasons). kind: main (can be the pick), remix (alternate only), never."""
    s = leftovers(t, alias); pts, why = 0, []
    for rx, p, label in SCORES:
        if word(rx, s): pts += p; why.append(label)
    loc = (t.get("location") or "").lower(); br = t.get("bitrate") or 0
    if br > 5000: br //= 1000
    if any(loc.endswith(e) for e in LOSSLESS): pts += 10; why.append("lossless")
    elif br >= 315: pts += 8; why.append("320k")
    elif 0 < br < 190: pts -= 20; why.append(f"low bitrate {br}k")
    if t.get("inPlaylist"): pts += 4; why.append("already in your playlists")
    if t.get("onDisk") is False: return "never", pts, why + ["file not found"]
    m = word(NEVER, s)
    if m: return "never", pts, why + [m.group(0)]
    m = word(REMIX, s)
    if m: return "remix", pts, why + [m.group(0)]
    return "main", pts, why

def plan(tracks, hits):
    by_word = collections.defaultdict(list)          # first title word -> hits, so big libraries stay quick
    for h in hits:
        for first in {drop_the(a).split()[0] for a in h["titles"]}: by_word[first].append(h)
    found = collections.defaultdict(list); used = set()
    for t in tracks:
        forms = title_forms(t.get("title") or "")
        who = set(norm(f"{t.get('artist') or ''} {t.get('title') or ''}").split())
        cands = {id(h): h for f in forms for h in by_word.get((drop_the(f).split() or [""])[0], [])}.values()
        best = None
        for h in cands:
            if not any(a <= who for a in h["artists"]): continue
            alias = match_title(forms, h)
            if alias and (best is None or len(alias) > len(best[1])): best = (h, alias)
        if best: found[id(best[0])].append((t, *rate(t, best[1]))); used.add(t["id"])
    picks, alts, missing = [], [], []; seen = set()
    for h in hits:
        vs = sorted(found.get(id(h), []), key=lambda v: (-v[2], v[0]["id"]))
        main = [v for v in vs if v[1] == "main"]
        if main and main[0][0]["id"] not in seen:
            seen.add(main[0][0]["id"]); picks.append((h, *main[0]))
        elif not main: missing.append((h, vs))
        alts += [(h, *v) for v in vs if v[1] != "never" and not (main and v is main[0])]
    review = {}
    for t in tracks:                                  # disco-tagged 70s/80s songs the hit list doesn't know
        g = norm(t.get("genre")); y = int(t.get("year") or 0)
        if t["id"] in used or not 1970 <= y <= 1989 or not word("disco|boogie|funk|philly", g) or word("house|nu disco", g): continue
        k, p, why = rate(t, title_forms(t.get("title") or "") [-1] if t.get("title") else "")
        if k != "main": continue
        # rate() above hides words that belong to the song title, so score the bracketed version text too
        p += sum(pt for rx, pt, _ in SCORES if word(rx, norm(" ".join(re.findall(r"[(\[]([^)\]]*)", t.get("title") or "")))))
        key = (norm(t.get("artist")), title_forms(t.get("title") or "x")[-1])
        if key not in review or p > review[key][1]: review[key] = (t, p, why)
    return picks, alts, missing, list(review.values())

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", default="tidy-work"); ap.add_argument("--folder", default="Ultimate Disco")
    ap.add_argument("--apply", action="store_true"); ap.add_argument("--undo", action="store_true")
    a = ap.parse_args(); work = pathlib.Path(a.work); undo = work / "undo-disco.json"
    if a.undo:
        if not undo.exists(): sys.exit("Nothing to undo.")
        ids = json.load(open(undo, encoding="utf-8"))["ids"]
        lexapi.call("DELETE", "/playlists", {"ids": ids}); undo.unlink(); print(f"removed {len(ids)} playlists/folders"); return
    if not (work / "library.json").exists(): sys.exit("Run survey.py first.")
    tracks = json.load(open(work / "library.json", encoding="utf-8"))
    if not any("bitrate" in t for t in tracks):       # survey.py doesn't read bitrate; use it if this Lexicon offers it
        try:
            br = {t["id"]: t.get("bitrate") for t in lexapi.all_tracks(["id", "bitrate"])}
            for t in tracks: t["bitrate"] = br.get(t["id"])
        except (SystemExit, KeyError, TypeError): pass
    if not any(t.get("bitrate") for t in tracks): print("(no bitrate info available: ranking on version names and file type)")
    picks, alts, missing, review = plan(tracks, load_hits(work))
    bpm = lambda t: float(t.get("bpm") or 0)
    picks.sort(key=lambda p: bpm(p[1])); alts.sort(key=lambda p: (p[0]["artist"].lower(), p[0]["title"].lower()))
    review.sort(key=lambda r: ((r[0].get("artist") or "").lower(), (r[0].get("title") or "").lower()))
    with open(work / "disco-picks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["role", "hit", "year", "track id", "artist", "title", "bpm", "score", "why"])
        for role, rows in (("PICK", picks), ("other version", alts)):
            for h, t, k, p, why in rows:
                w.writerow([role, f"{h['artist']} - {h['title']}", h["year"], t["id"], t.get("artist"), t.get("title"), t.get("bpm"), p, ", ".join(why)])
    with open(work / "disco-review.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["track id", "artist", "title", "year", "genre", "bpm"])
        for t, p, why in review: w.writerow([t["id"], t.get("artist"), t.get("title"), t.get("year"), t.get("genre"), t.get("bpm")])
    with open(work / "disco-missing.txt", "w", encoding="utf-8") as f:
        for h, vs in missing:
            note = "" if not vs else "   (you only have: " + "; ".join(f"{v[0].get('title')} [{v[3][-1]}]" for v in vs[:3]) + ")"
            f.write(f"{h['artist']} - {h['title']} ({h['year']}){note}\n")
    lists = [("Ultimate Disco - Best Versions", [p[1] for p in picks]),
             ("70s Disco", [p[1] for p in picks if p[0]["year"] < 1980]),
             ("80s Disco & Boogie", [p[1] for p in picks if p[0]["year"] >= 1980]),
             ("Other versions & remixes", [p[1] for p in alts]),
             ("To review - more 70s-80s disco", [r[0] for r in review])]
    for h, t, k, p, why in picks: print(f"  {h['year']}  {bpm(t):6.1f}  {t.get('artist')} - {t.get('title')}   [{', '.join(why) or 'plain version'}]")
    n = lambda l: sum(1 for p in picks if l in p[4])
    print(f"\n{len(picks)} hits picked: {n('quantized')} quantized, {n('intro')} intro, {n('extended')} extended. {len(missing)} hits missing (disco-missing.txt).")
    for nm, l in lists: print(f"  {a.folder} > {nm:36s} {len(l):5d}")
    if not a.apply: print("DRY RUN — nothing was changed. Add --apply to create the folder."); return
    if undo.exists(): sys.exit("Already built once. Run --undo first if you want to rebuild.")
    root = lexapi.root_id()
    if any(node["name"] == a.folder for node, _ in lexapi.walk(lexapi.playlist_tree())):
        sys.exit(f'You already have something called "{a.folder}". Pick another name with --folder.')
    made = []
    def mk(name, typ, parent):
        pid = lexapi.call("POST", "/playlist", {"name": name, "type": typ, "parentId": parent})["data"]["id"]
        made.append(pid); json.dump({"ids": made}, open(undo, "w", encoding="utf-8")); return pid
    top = mk(a.folder, "1", root)
    for nm, l in lists:
        if not l: continue
        pid = mk(nm, "2", top); ids = list(dict.fromkeys(t["id"] for t in l))
        for k in range(0, len(ids), 500): lexapi.call("PATCH", "/playlist-tracks", {"id": pid, "trackIds": ids[k:k + 500]})
        got = len(lexapi.playlist_track_ids(pid))
        print(f"  made {nm}: {got} tracks" + ("" if got == len(ids) else f"  WARNING: expected {len(ids)}"))
    print("done. Undo any time with: disco_crate.py --undo")

if __name__ == "__main__": main()
