#!/usr/bin/env python3
"""STEP 1 — READ-ONLY survey of the Lexicon library. Writes <work>/library.json and <work>/survey.txt.
Usage: python3 -I survey.py [--work tidy-work]"""
import sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import argparse, collections, json, os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lexapi

ap = argparse.ArgumentParser(); ap.add_argument("--work", default="tidy-work"); a = ap.parse_args()
work = pathlib.Path(a.work); work.mkdir(exist_ok=True)

F = ["id", "title", "artist", "genre", "year", "bpm", "label", "location", "tags", "type"]
tracks = [t for t in lexapi.all_tracks(F) if t.get("type") in ("0", 0, None)]
print(f"read {len(tracks)} tracks; reading playlists...", flush=True)

in_pl, n_pl = set(), 0
SKIP = re.compile(r"^(history|lexicon|recorded|untitled)", re.I)
for node, path in lexapi.walk(lexapi.playlist_tree()):
    if node["type"] == "2" and not SKIP.search(node["name"]) and "Tidy Genres" not in path:
        ids = lexapi.playlist_track_ids(node["id"]); n_pl += 1
        in_pl.update(ids)
for t in tracks:
    t["inPlaylist"] = t["id"] in in_pl
    t["onDisk"] = os.path.exists(t["location"]) if t.get("location") else False
json.dump(tracks, open(work / "library.json", "w", encoding="utf-8"))

def pct(n): return f"{n} ({100*n/len(tracks):.0f}%)"
g = collections.Counter((t.get("genre") or "").strip() for t in tracks)
variants = collections.Counter()
for k, n in g.items():
    variants[re.sub(r"[^a-z0-9]", "", k.lower())] += 1
dec = collections.Counter((t.get("year") or 0) // 10 * 10 for t in tracks)
lines = [
    f"Tracks: {len(tracks)}   Your playlists: {n_pl}",
    f"No genre:            {pct(g[''])}",
    f"No year:             {pct(sum(1 for t in tracks if not t.get('year')))}",
    f"No artist:           {pct(sum(1 for t in tracks if not t.get('artist')))}",
    f"No BPM:              {pct(sum(1 for t in tracks if not t.get('bpm')))}",
    f"In none of your playlists: {pct(sum(1 for t in tracks if not t['inPlaylist']))}",
    f"File not found on disk (drive unplugged or moved): {pct(sum(1 for t in tracks if not t['onDisk']))}",
    f"Distinct genre spellings: {len(g)}  (e.g. 'Hip-Hop', 'hip hop', 'Hip Hop/Rap' all count separately)",
    "", "Top 40 genre spellings:"] + [f"  {n:6d}  {k or '(blank)'}" for k, n in g.most_common(40)] + \
    ["", "Tracks by decade (by year tag):"] + [f"  {d or 'unknown':>8}  {n}" for d, n in sorted(dec.items())]
open(work / "survey.txt", "w", encoding="utf-8").write("\n".join(lines))
print("\n".join(lines))
