# Wiring the engine to Rokid Glasses (Android)

Status: plan only. Nothing here has run on a device yet. The glasses arrive around Dec 8-9.

## The loop we need on the phone

1. Wearer presses the glasses' AI button (or says a wake phrase).
2. Phone app asks the glasses to take a photo and receives the image bytes.
3. Phone app calls Claude with the photo + the wearer's goal (destination, question, mode).
4. Phone app shows 2-3 short lines on the glasses display, with a sound cue.

Steps 3-4's logic is done in `engine/` (Python). The Android app ports `engine/transitpulse/prompts.py`
word for word, so prompt changes we test in Python carry over.

## What the Rokid SDK appears to offer (verify in the official docs first)

Source quality matters here. Everything below comes from **developer tutorials and a community docs repo**,
not from Rokid's official reference, which needs a login. Sunny has developer access: please confirm each
item against the official CXR docs before we write the Android code.

| Need | Reported API (CXR-M, Android, `minSdk 28`) | Source |
|---|---|---|
| Add the SDK | Maven repo `https://maven.rokid.com/repository/maven-public/`, dependency `com.rokid.cxr:client-m:<version>` (tutorials use 1.0.1; community docs list 1.0.8) | cnblogs tutorial (Oct 2025), buildwithfenna/rokid-docs |
| Connect to glasses | `CxrApi.getInstance().initBluetooth(context, device, callback)`, then `connectBluetooth(context, socketUuid, macAddress, callback)` | cnblogs tutorial |
| Take a photo | `CxrApi.getInstance().takeGlassPhoto(1920, 1080, 80, callback)`; tutorial says the result returns over Bluetooth in the AI scene. Parameter meaning and callback type are **not confirmed** | cnblogs tutorial, aliyun article |
| AI button | `setAiEventListener(...)` with `onAiKeyDown()`, `onAiKeyUp()`, `onAiExit()` | aliyun article |
| Show text | Custom view: a JSON layout (LinearLayout + TextView with an `id`), updated with `updateCustomView("[{action: update, id, props: {text}}]")`. The call that opens the view is not shown in the tutorial | cnblogs tutorial |
| Show text (simpler) | In the AI scene: `sendAsrContent(...)`, `sendTtsContent(...)` return `ValueUtil.CxrStatus` | aliyun article |

Open questions for the official docs or the workshop:
- Is our access CXR-M, or the newer public CXR-L? One 2026 article says CXR-M is now partner-only and CXR-L is
  the public phone SDK. If we only have CXR-L, the photo and display calls will differ.
- `takeGlassPhoto`: what the callback returns (byte array? file path?), and the largest size it allows.
- How long the photo takes to reach the phone over Bluetooth. This is the biggest latency unknown.

## Architecture choice for the demo

- Kotlin Android app, one screen: pick mode (Board / Sign / Guide), type or speak the destination, see a debug log.
- Claude call from the phone with the official Anthropic Java SDK (works from Kotlin). For the hackathon the API key
  lives in the app's local config, never in git. A real product would route through a small server instead.
- Photo size: ask the glasses for about 1920x1080. The engine shrinks to 1568 px on the long edge anyway, and
  a smaller transfer is faster.

## Plan to Dec 17

| Dates | Work | Done when |
|---|---|---|
| Dec 5-8 (no glasses) | Run `engine/eval.py` with a Claude key. Shoot 15-20 real photos (Penn Station boards, NYC parking signs, a landmark) and add them as cases. Tune the prompt. Pick the model by measured latency. | 85%+ of cases pass, median latency known |
| Dec 8-9 (glasses arrive) | Spike: connect, take one photo, receive bytes, print one line on the display. Measure photo transfer time. | One line shows on the glasses |
| Dec 10-12 | Android app: button -> photo -> Claude -> display. Board mode end to end. | Board Lock-On works on a real board |
| Dec 13-14 | Add the direction hint and Sign/Guide modes. Sound cue. Retry on "retake". | All three modes work |
| Dec 15-16 | Record the demo video at a real station. Fix what breaks. | 1-3 min video of one full flow |
| Dec 17 | Submit. | |
