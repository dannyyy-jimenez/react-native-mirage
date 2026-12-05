# Public multilingual paragraph reference

The shared fixture uses fixed app-content crops declared in
`fixtures/typography/paragraph/cases.json`. It emits native `onLayout` and
`onTextLayout` events with the `MIRAGE_PARAGRAPH` prefix. Keep line strings
verbatim, including spaces and combining marks. Callback text is logical
order. Assess visual bidi ordering and ligature appearance from pixels as
well. The last two regions are holdouts and should be treated separately
when tuning the renderer.

Stage the native app and the matching Mirage font manifest:

```sh
app=$(mktemp -d)
bash reference/typography/paragraph/stage.sh "$app"
```

The script verifies DejaVu Sans from `dejavu-fonts-ttf@2.37.3`, M PLUS 1p
Regular, and Noto Emoji, plus their license notices. The latter two come
from pinned Google Fonts paths. Font files live in the temporary directory
and the manifest pins their SHA-256 digests. Use that manifest with
`MIRAGE_FONT_MANIFEST` when rendering the fixture in Mirage.

For native capture, install the staged app's npm dependencies and launch
the SDK 53 project in the matching Expo Go build. Configure a 402 × 874 dp
viewport at 3× and font scale 1, portrait and light appearance. Use the
iPhone 16 Pro simulator with Expo Go 2.33.17 or the Android 15 emulator
with Expo Go 2.33.22. Record package versions, source and font digests,
native React Native version, Fabric status, full PNG and the callbacks.
The profile callback reports the actual viewport and display density.

- iOS capture uses `xcrun simctl io <udid> screenshot ios.png`. Dismiss
  Expo tool overlays and verify the fixture marker and all ten cards.
- Android capture uses `python3 reference/typography/paragraph/capture_android.py <output-dir>`.
  It expects the staged Expo app running through Metro on port 8793 with
  logs at `<output-dir>/metro.log`. It requires ten layout and ten line
  callbacks, the unobstructed fixture marker and stable app-content pixels.

The emoji region uses Noto Emoji as a monochrome sequence control. The
native iOS capture visibly paints monochrome glyphs. Any platform that
uses an OS emoji fallback should have that limitation recorded for the
region. Whole-screen images also include system chrome. Only the fixed
region manifest is scored.
