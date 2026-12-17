# How a track gets its style

Ladder, first hit wins (confidence in brackets):
1. The track's genre text matches a style's keywords, whole words only (high). "Hip-Hop / R&B" -> Hip Hop & R&B. Order in `styles.json` matters: specific styles before broad ones ("Afro House" must hit House before "Dance").
2. Claude's judgement of the artist, from `artist-styles.csv` (medium).
3. The artist's other classified tracks: if the artist has 3+ tracks and 70%+ agree (medium).
4. Nothing -> "Needs sorting" (the DJ's to-do list).

Decade comes from the year tag. Known weakness: reissues/compilations carry the re-release year, so a 1979 song can show as 2010s. Mention it; a later pass can look years up on MusicBrainz (free, 1 request/second, resumable) and ignore a lookup that is 2+ decades off the artist's era.

Version: "(Clean)" in the title -> Clean; "(Dirty)/(Explicit)" -> Dirty; unmarked stays blank. Remix: remix/rmx/bootleg/rework/flip/VIP in the title. Edits ("Intro Edit", "Radio Edit") are NOT remixes.

## Improving results
- Change the rules, not single tracks: add keywords to a style in `styles.json`, or add rows to `artist-styles.csv`, then re-run `classify.py` (it is read-only and fast).
- Commercial vs underground house is a judgement call the DJ should make: ask whether chart artists / big remixes should be a separate "Commercial House & Dance" style.
- Re-run `apply_tags.py` after changes only on a fresh trial — it adds tags, so wrong earlier tags stay until `--undo`.
