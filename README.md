# Tidy My Crates

**Let Claude tidy your DJ library in Lexicon.** Built for open-format DJs with big, messy libraries.

Tidy My Crates is a free [Claude](https://claude.com) skill. It reads your whole [Lexicon](https://www.lexicondj.com) library and asks how you want it organised. Then it adds clean **Style / Decade / Clean-Dirty / Remix** tags to every track and builds a new **Tidy Genres** folder of playlists.

Your audio files, your file tags and your existing playlists are never touched, and every step can be undone.

> **Early version (v0.1).** It has been tested on one 45,000-track library. Back up first (Claude will make you), and please [open an issue](../../issues) if something goes wrong.

---

## What it does

1. **Survey.** Shows how many tracks you have, how many genre spellings (often thousands for what is really ~20 genres), how many tracks are missing a year, and how many sit in *none* of your playlists.
2. **Asks you 5 questions.** Which styles you play (23 open-format presets, including 6 kinds of House), which ones split by decade, clean-only lists, remixes separate, and the smallest playlist worth making.
3. **Classifies every track** from its genre tag and the artist's other tracks. For artists it can't place, Claude uses its own knowledge, and you check a sample.
4. **Trial on 200 tracks**, you check Lexicon, then it tags the rest.
5. **Builds the playlists**, e.g. *Tidy Genres > Hip Hop & R&B > 90s Hip Hop & R&B*, plus a "Needs sorting" list for the leftovers.

Then you export to Serato, Rekordbox or Traktor with Lexicon's own sync button, as usual.

## Safety promises

- Nothing is deleted. No audio file is moved, renamed or rewritten.
- Your file genre tags, your playlists, your tags and your cue points are left alone. It only **adds** new "Tidy" tags and a new "Tidy Genres" folder.
- Backup first, dry run before every write, a 200-track trial before everything.
- Every write has an undo that puts things back exactly as they were.

## What you need

- **Lexicon** with the Local API switched on: *Lexicon > Settings > Integrations > Local API*. Keep Lexicon open while you work.
- **Claude Code**: the **Code** tab in the [Claude desktop app](https://claude.com/download) (Mac or Windows), or the `claude` command line. The skill runs small scripts on your computer that talk to Lexicon, so it does **not** work in the claude.ai website chat.
- **Python 3.** Already on most Macs. On Windows, install it from [python.org](https://www.python.org/downloads/) and tick *"Add python.exe to PATH"*.
- Your music drives plugged in.

No coding. You just talk to Claude.

## Install

Download [**tidy-my-crates.zip**](../../releases/latest/download/tidy-my-crates.zip) and unzip it into your Claude skills folder, so you end up with:

- **Mac:** `~/.claude/skills/tidy-my-crates/SKILL.md`
- **Windows:** `C:\Users\<you>\.claude\skills\tidy-my-crates\SKILL.md`

Or paste one of these into a terminal:

**Mac (Terminal)**
```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills && curl -fsSL -o tidy-my-crates.zip https://github.com/jamescampbelldj-star/tidy-my-crates/releases/latest/download/tidy-my-crates.zip && unzip -o tidy-my-crates.zip && rm tidy-my-crates.zip
```

**Windows (PowerShell)**
```powershell
$d = "$env:USERPROFILE\.claude\skills"; New-Item -ItemType Directory -Force $d | Out-Null; Invoke-WebRequest https://github.com/jamescampbelldj-star/tidy-my-crates/releases/latest/download/tidy-my-crates.zip -OutFile "$d\tidy-my-crates.zip"; Expand-Archive -Force "$d\tidy-my-crates.zip" $d; Remove-Item "$d\tidy-my-crates.zip"
```

Then restart Claude.

## Start

Open Claude Code in a folder where it can keep its working files, for example a new folder called `Tidy My Crates` in Documents. Then say:

> Use the tidy-my-crates skill. Walk me through tidying my Lexicon library. I'm an open-format DJ.

Claude makes a `tidy-work` folder there. It holds the undo files, so keep it until you're happy with the result.

To update the skill later, run the install command again.

## Honest limits

- Claude's knowledge of artists is good, not perfect. Underground and regional music lands in "Needs sorting" more often.
- Years on reissues and compilations can be wrong, so a 1979 song might show up in the 2010s.
- It organises what's already in Lexicon. Files on your drives that Lexicon doesn't know about need a separate import pass (ask Claude).
- Tested on Mac. Windows should work but hasn't been tried yet. Reports welcome.

## Files

- [`tidy-my-crates/SKILL.md`](tidy-my-crates/SKILL.md): the instructions Claude follows.
- [`tidy-my-crates/scripts/`](tidy-my-crates/scripts/): the Python scripts (standard library only, nothing to install).
- [`tidy-my-crates/references/`](tidy-my-crates/references/): the style presets, how classification works, and what each script touches.
- [`docs/DJ-guide.md`](docs/DJ-guide.md): a one-page guide for DJs.

## Licence

MIT. See [LICENSE](LICENSE). Not affiliated with or endorsed by Lexicon, Serato, Rekordbox, Traktor or Anthropic.
