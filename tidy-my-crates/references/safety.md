# What each script touches

| Script | Reads | Writes | Undo |
|---|---|---|---|
| `survey.py` | all tracks, playlist membership, whether files exist | `tidy-work/library.json`, `survey.txt` only | delete `tidy-work/` |
| `classify.py` | `tidy-work/` files only | `tidy-work/proposals.csv` etc. | delete the files |
| `apply_tags.py --apply` | tracks' tags | Lexicon: new tag categories "Tidy Style / Decade / Version / Check"; adds those tags to tracks | `--undo` restores each track's original tag list (saved in `undo-tags.json`) and deletes the Tidy categories |
| `build_playlists.py --apply` | proposals | Lexicon: a new folder "Tidy Genres" with sub-folders and playlists | `--undo` deletes exactly the ids saved in `undo-playlists.json` |
| `disco_crate.py --apply` | `library.json`, bitrates, hit list | Lexicon: a new folder "Ultimate Disco" with playlists | `--undo` deletes exactly the ids saved in `undo-disco.json` |

Never touched: audio files, file tags (ID3/genre), the DJ's existing playlists/folders/tags/cue points, Serato/Rekordbox data.

## Backup checklist (step 0)
- Lexicon backup made (Settings > Backup) or data folder copied.
- Serato users: copy each drive's `_Serato_` folder (e.g. to `_Serato_ backup <date>`).
- DJ knows undo exists and where `tidy-work/` lives (the undo files are in it — don't delete it until happy).

## If something goes wrong
1. Stop. Don't retry in a loop.
2. Run the relevant `--undo`.
3. If Lexicon looks wrong after that, restore the step-0 backup.
