# TransitPulse AIUI agent

Runs on the glasses. Press = take a photo and get the answer. Swipe up = next mode (Board, Sign, Guide).
Swipe down = say your destination. Back = exit.

The agent sends the photo to our server (`engine/server.py`), which calls Claude. The Claude key never
goes on the glasses.

## Setup

1. Deploy `engine/server.py` somewhere with a public `https://` address, with `TP_TEAM_TOKEN` and Claude
   credentials set.
2. Copy `lib/config.example.js` to `lib/config.js` and fill in the address and token.
3. In AIUI Studio, use **Local import** on this `aiui-agent` folder. GitHub import also works, but
   `lib/config.js` is not in git, so you would have to add it in the Studio code tab.
4. Preview in Device Simulation, then Package AIX and update the glasses from the Hi Rokid app
   (Settings > Developer > Update glasses resource package).

## Not yet verified on a device

Written from Rokid's official AIUI docs and the official scanner sample, but not run yet. Check first:
- whether `localStorage` and `wx.speech.startRecognition` behave as written on the glasses;
- whether `wx.request` sends an ArrayBuffer body as raw bytes;
- whether a packaged agent can reach our server's domain;
- photo `mimeType`: the scanner sample gets WebP, and the server accepts WebP or JPEG.
