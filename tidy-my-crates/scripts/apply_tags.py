#!/usr/bin/env python3
"""STEP 3 — ADD Tidy tags to tracks via Lexicon API. Never edits files, never removes a tag.
Creates tag categories "<prefix> Style / Decade / Version / Check" and adds the tracks' tags to them.
Remembers every track's ORIGINAL tag list in <work>/undo-tags.json so --undo restores it exactly.
  python3 -I apply_tags.py                 # dry run: says what it WOULD do
  python3 -I apply_tags.py --apply --trial # trial: ~200 spread-out tracks
  python3 -I apply_tags.py --apply         # everything
  python3 -I apply_tags.py --undo
"""
import sys
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import argparse, collections, csv, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lexapi

ap = argparse.ArgumentParser(); ap.add_argument("--work", default="tidy-work")
ap.add_argument("--prefix", default="Tidy"); ap.add_argument("--apply", action="store_true"); ap.add_argument("--trial", action="store_true"); ap.add_argument("--undo", action="store_true")
a = ap.parse_args(); work = pathlib.Path(a.work)
P = a.prefix
CATS = [f"{P} Style", f"{P} Decade", f"{P} Version", f"{P} Check"]
undo_path = work / "undo-tags.json"

def categories():
    return {c["label"]: c for c in lexapi.call("GET", "/tags")["data"]["categories"]}

if a.undo:
    u = json.load(open(undo_path, encoding="utf-8"))
    for tid, orig in u["original"].items():
        lexapi.call("PATCH", "/track", {"id": int(tid), "edits": {"tags": orig}})
    for cid in u.get("created_categories", []):   # only categories THIS tool created
        lexapi.call("DELETE", "/tag-category", {"id": cid})
    undo_path.unlink(); print(f"restored {len(u['original'])} tracks and removed the tag categories this tool created"); sys.exit()

rows = list(csv.DictReader(open(work / "proposals.csv", encoding="utf-8")))
def wanted(r):
    w = []
    if r["style"]: w.append((f"{P} Style", r["style"]))
    if r["decade"]: w.append((f"{P} Decade", r["decade"]))
    if r["version"]: w.append((f"{P} Version", r["version"]))
    if r["remix"]: w.append((f"{P} Version", "Remix"))
    if not r["style"]: w.append((f"{P} Check", "Needs sorting"))
    elif r["confidence"] == "low": w.append((f"{P} Check", "Check genre"))
    return w
if a.trial:   # every Nth track so the sample spans the whole library
    step = max(1, len(rows) // 200); rows = rows[::step]
need = collections.Counter(l for r in rows for l in wanted(r))
print(f"{len(rows)} tracks, {sum(need.values())} tag assignments, {len(need)} distinct tags")
for (c, l), n in sorted(need.items())[:60]: print(f"  {c}: {l}  x{n}")
if not a.apply:
    print("\nDRY RUN — nothing was changed. Add --apply to write (back up Lexicon first)."); sys.exit()

prev = json.load(open(undo_path, encoding="utf-8")) if undo_path.exists() else {}
original, created = prev.get("original", {}), prev.get("created_categories", [])
cats = categories()
for c in CATS:
    if c not in cats and any(k[0] == c for k in need):
        created.append(lexapi.call("POST", "/tag-category", {"label": c})["id"])
json.dump({"original": original, "created_categories": created}, open(undo_path, "w", encoding="utf-8"))   # save undo info immediately
cats = categories()
tagid = {}
for c in CATS:
    if c in cats:
        have = {}
        existing = lexapi.call("GET", "/tags")["data"]
        tag_by_id = {t["id"]: t["label"] for t in existing.get("tags", [])} if "tags" in existing else {}
        suffix = f" ({c.split()[-1].lower()})"
        for tid in cats[c]["tags"]:
            lab = tag_by_id.get(tid) or ""
            tagid[(c, lab)] = tid
            if lab.endswith(suffix): tagid[(c, lab[:-len(suffix)])] = tid
all_labels = {t["label"] for t in lexapi.call("GET", "/tags")["data"].get("tags", [])}
for (c, l) in need:
    if (c, l) not in tagid:
        label = l
        if label in all_labels:   # Lexicon needs tag names to be unique across the whole library
            label = f"{l} ({c.split()[-1].lower()})"
        res = lexapi.call("POST", "/tag", {"categoryId": cats[c]["id"], "label": label})
        all_labels.add(label)
        tagid[(c, l)] = res.get("id") or res["data"]["id"]
current = {str(t["id"]): t.get("tags", []) for t in lexapi.all_tracks(["id", "tags"])}
for n, r in enumerate(rows, 1):
    tid = str(r["id"])
    original.setdefault(tid, current.get(tid, []))
    ids = sorted(set(current.get(tid, [])) | {tagid[w] for w in wanted(r)})
    lexapi.call("PATCH", "/track", {"id": int(tid), "edits": {"tags": ids}})
    if n % 1000 == 0: print(n, "tagged", flush=True)
    if n % 200 == 0: json.dump({"original": original, "created_categories": created}, open(undo_path, "w", encoding="utf-8"))
json.dump({"original": original, "created_categories": created}, open(undo_path, "w", encoding="utf-8"))
print(f"tagged {len(rows)} tracks. Undo any time with: apply_tags.py --undo")
