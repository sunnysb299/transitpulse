# TransitPulse AIUI agent

Runs on the glasses. Look at a board or sign, press, and read the answer.

## Controls

| Gesture | Does |
|---|---|
| Press | Take a photo and answer (or, in Board mode with no destination, ask for one) |
| Swipe up | Next item: Board, Sign, Guide, Switch AI, Run bench |
| Swipe down | Say your destination (saved for next time) |
| Back | Exit |

The header shows which AI is answering: `A:Rokid` (Rokid's built-in model) or `B:Claude` (our server).

## Two AI options, one switch

- **A, Rokid built-in** (`BACKEND = 'rokid'` in `lib/config.js`): uses AIUI's `LanguageModel` with the photo
  attached as an image. No server, no key. Rokid's docs don't say which model runs or whether it works on
  U.S. accounts.
- **B, Claude** (`BACKEND = 'claude'`): sends the photo to `engine/server.py`, which calls Claude with a strict
  answer format. Needs the server running at a public `https://` address, plus `API_BASE` and `TEAM_TOKEN` in
  `lib/config.js`. Don't commit a real token. Set it in AIUI Studio's code tab.

Both use the same prompt, ported from `engine/transitpulse/prompts.py` into `lib/prompts.js`. Change them together.

## Compare A vs B (the bench)

Swipe up to **Run bench** and press. It runs every case in `lib/cases.js` through both AIs and shows a score and
median time for each, such as `A rokid 5/8 3.1s | B claude 7/8 4.2s`. Per-case details go to the console.

To add real photos (we need about 10 real boards):
1. Put the photo in `assets/bench/`.
2. In `lib/cases.js`, add an `import` line like the existing ones and a case with the destination, the time
   the photo was taken, and the text that must appear (track and time).

## Load it in AIUI Studio

From Rokid's [official quick start](https://github.com/yodaos-project/AIUI/blob/main/documentation/0-guide/quickstart/quickstart.en-US.md):
1. Sign in at https://aiui-global.rokid.com/.
2. Import: **GitHub import** with repo `sunnysb299/transitpulse`, and pick the `aiui-agent` directory. You can
   also use **Local import** on this folder.
3. **Preview** under Device Simulation. Swipe to Run bench, press, and wait for the score.
4. On the glasses: **Build & Review > Package AIX**. Then in the Hi Rokid app, go to **Settings > Developer >
   Update glasses resource package**. Open it with "Hi Rokid, open TransitPulse."

## Not verified yet (written from the docs, not run)

- Whether the built-in model accepts images on our account, and how well it reads a busy board.
- Whether the browser simulator offers a camera. The bench uses bundled photos, so it doesn't need one.
- Whether `wx.request` sends the photo bytes as a raw body, as the docs suggest.
- Photo `mimeType` from the glasses: the official scanner sample gets WebP. The server accepts WebP and JPEG.
- Text size on the real display. The 26-character line limit follows Rokid's monochrome spec (480 px wide,
  24 px monospace), but nobody has seen it on the glasses yet.
- For store publishing (not needed for the hackathon), the server domain must be on the Rokid developer
  console allowlist.
