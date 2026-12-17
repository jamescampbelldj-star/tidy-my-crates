#!/usr/bin/env python3
"""STEP 4 — BUILD a new "Tidy Genres" folder of playlists via Lexicon's API. Only adds; your playlists are untouched.
Reads <work>/proposals.csv and <work>/config.json. Remembers what it made in <work>/undo-playlists.json.
  python3 -I build_playlists.py            # dry run (prints the plan)
  python3 -I build_playlists.py --apply
  python3 -I build_playlists.py --undo     # deletes only the playlists/folder this script made
config.json keys: styles, decade_styles, min_playlist (default 25), split_clean (bool), remix_separate (bool)"""
import sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import argparse, collections, csv, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lexapi

ap = argparse.ArgumentParser(); ap.add_argument("--work", default="tidy-work")
ap.add_argument("--folder", default="Tidy Genres"); ap.add_argument("--apply", action="store_true"); ap.add_argument("--undo", action="store_true")
a = ap.parse_args(); work = pathlib.Path(a.work); undo = work / "undo-playlists.json"
TOP = a.folder
if a.undo:
    ids = json.load(open(undo, encoding="utf-8"))["ids"]
    lexapi.call("DELETE", "/playlists", {"ids": ids}); undo.unlink(); print(f"removed {len(ids)} playlists/folders"); sys.exit()

cfg = json.load(open(work / "config.json", encoding="utf-8-sig")) if (work / "config.json").exists() else {}
MIN = cfg.get("min_playlist", 25); split_clean = cfg.get("split_clean", False); remix_sep = cfg.get("remix_separate", False)
rows = list(csv.DictReader(open(work / "proposals.csv", encoding="utf-8")))
DEC_ORDER = ["50s", "60s", "70s", "80s", "90s", "2000s", "2010s", "2020s"]
plan = []   # (folder, name, [rows])
def add(folder, name, lst, force=False):
    if lst and (force or len(lst) >= MIN): plan.append((folder, name, lst))
styles = collections.OrderedDict()
for r in rows:
    if r["style"]: styles.setdefault(r["style"], []).append(r)
for st, lst in styles.items():
    is_dec = any(r["decade"] for r in lst)
    main = [r for r in lst if not (remix_sep and r["remix"])]
    if is_dec:
        small = []
        for d in DEC_ORDER:
            sub = [r for r in main if r["decade"] == d]
            if len(sub) >= MIN:
                add(st, f"{d} {st}", sub)
                if split_clean: add(st, f"{d} {st} - Clean", [r for r in sub if r["version"] == "Clean"])
            else: small += sub
        small += [r for r in main if not r["decade"]]
        add(st, f"{st} - other / undated", small)
    else:
        add(st, st, main)
        if split_clean: add(st, f"{st} - Clean", [r for r in main if r["version"] == "Clean"])
    if remix_sep: add(st, f"{st} - Remixes", [r for r in lst if r["remix"]])
add("Check", "Needs sorting (no clues)", [r for r in rows if not r["style"]], force=True)
for fo, nm, lst in plan: print(f"  {fo:28s} {nm:48s} {len(lst):6d}")
print(f"\n{len(plan)} playlists in {len({p[0] for p in plan})} folders")
if not a.apply:
    print("DRY RUN — nothing was changed. Add --apply to create them."); sys.exit()
if undo.exists(): sys.exit("Already built once. Run --undo first if you want to rebuild.")
made = []
def mk(name, typ, parent):
    pid = lexapi.call("POST", "/playlist", {"name": name, "type": typ, "parentId": parent})["data"]["id"]
    made.append(pid); json.dump({"ids": made}, open(undo, "w", encoding="utf-8")); return pid
top = mk(TOP, "1", lexapi.root_id()); folders = {}
for fo, nm, lst in plan:
    if fo not in folders: folders[fo] = mk(fo, "1", top)
    pid = mk(nm, "2", folders[fo])
    ids = [int(r["id"]) for r in sorted(lst, key=lambda r: (r["artist"].lower(), r["title"].lower()))]
    for k in range(0, len(ids), 500): lexapi.call("PATCH", "/playlist-tracks", {"id": pid, "trackIds": ids[k:k + 500]})
print("done. Undo any time with: build_playlists.py --undo")
