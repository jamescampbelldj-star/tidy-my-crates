# Tidy My Crates
*Let Claude tidy your DJ library in Lexicon.*
*For open-format DJs with big, messy libraries.*

## What it does
Reads your whole Lexicon library, asks how you want it organised, then adds clean **Style / Decade / Clean-Dirty / Remix** tags and builds a new **Tidy Genres** folder of playlists. Your files, your tags and your existing playlists are never touched, and every step has an undo.

## What you need
- **Lexicon** (with the Local API switched on: Settings > Integrations).
- **Claude desktop app** (Code tab) on Mac or Windows, plus **Python 3**.
- The **tidy-my-crates** skill (a folder you drop into Claude's skills folder, or upload as a zip).
- Your music drives plugged in.
No coding. You just talk to Claude.

## The 6 steps (Claude walks you through them)
1. **Back up** Lexicon (and your Serato `_Serato_` folders if you use Serato).
2. **Survey**: how many tracks, how many genre spellings, how many tracks sit in *no* playlist.
3. **Choose your structure**: tick the styles you play, pick which split by decade, clean-only lists, remixes separate.
4. **Review**: Claude shows how it classified things; you sanity-check a sample. Artists it can't place go to "Needs sorting".
5. **Trial on 200 tracks**, check Lexicon, then tag the lot.
6. **Build the playlists**, then export to Serato/Rekordbox from Lexicon's own button.

## Say this to start
> "Use the tidy-my-crates skill. Walk me through tidying my Lexicon library. I'm an open-format DJ."

## Safety promises
Nothing deleted. No file moved or renamed. File genre tags untouched. Your playlists untouched. Dry run before every write, trial before everything, undo for every step.

## Honest limits
- Claude's knowledge of artists is good, not perfect; underground and regional music gets more "Needs sorting".
- Years on reissues can be wrong, so a 1979 song may land in the 2010s.
- It organises what's in Lexicon. Files on your drives that Lexicon doesn't know about need a separate import pass (ask Claude).
