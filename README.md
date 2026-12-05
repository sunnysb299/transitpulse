# TransitPulse (Team Glance)

Hands-free travel guide for Rokid Glasses. You look at a departure board, sign or landmark; the glasses show
the one thing you need, like `Trenton - Trk 9` / `6:42 PM - On time`.

Built for the Rokid Glasses hackathon (build due Dec 17, 2026).

## What's here

- `engine/`: the photo -> Claude -> two-line answer step, in Python. Works without the glasses.
  - Modes: `board` (Board Lock-On, with a fixed direction hint only when the photo shows one), `sign` (Sign Decoder
    and translation), `guide` (Tourist Guide).
  - The model must answer in a fixed JSON shape, say "not found" instead of guessing a track, and ask for a retake
    when the photo is unreadable.
- `engine/samples/`: synthetic test photos (fictional data) and the cases they should pass. Replace with real photos.
- `engine/server.py`: small HTTPS API around the engine, so the glasses never hold the Claude key.
- `aiui-agent/`: the glasses app as a Rokid AIUI agent (JavaScript). Import it in AIUI Studio. See its README.
- `docs/android-plan.md`: how this connects to the glasses through Rokid's SDK, what's verified and what isn't, and
  the day-by-day plan.

## Run it

```bash
cd engine
pip install -r requirements.txt
ant auth login            # or: export ANTHROPIC_API_KEY=...
python -m pytest -q tests # offline tests, no key needed
python eval.py            # scores every sample case against Claude, prints latency
python -m transitpulse samples/board_clear.jpg --mode board --dest Trenton --time "Fri 6:31 PM"
```

Settings: `TP_MODEL` (default `claude-opus-5-5`) and `TP_EFFORT` (default `low`, for speed).
