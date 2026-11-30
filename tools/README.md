# Black Sheep website

Plain static HTML, CSS and JavaScript for GitHub Pages. No framework, no packages, no trackers.

## Edit and build

    python3 tools/build.py          # rewrites index.html, en/, tr/, get/
    python3 -m http.server 8080     # then open http://localhost:8080/en/

Run the build after changing anything below, and commit the generated pages with it.
Do not edit the generated HTML by hand.

| What | Where |
|---|---|
| Landing, modal, game and /get copy (EN + TR) | `tools/strings.py` |
| Legal and support texts | `tools/legal/{en,tr}/*.html` |
| Page markup | `tools/build.py` |
| Styles (inlined into each page by the build) | `assets/css/` |
| Scripts | `assets/js/` |
| Sound: when and how loud (`audio.js`, triggers in `game.js`); landing pages only | `assets/js/` |
| Sound files (from kara-koyun `assets/audio/`): AAC `.m4a` + Vorbis `.ogg`, music 96 kbps, effects 64 kbps mono | `assets/audio/` |
| The playable level (campaign level 1; `eq` and `x` signs are supported) | `assets/data/level-1.json` |

## Android launch

Set `ANDROID_LIVE: true` in `assets/js/config.js` (the Play URL is already there). No rebuild is needed:
the Google Play buttons become links, the "SOON" pill and "coming soon" copy switch, and `/get` sends Android
phones to Google Play.

## Do not break

The stores and AdMob point at `/app-ads.txt`, `/en|tr/privacy.html`, `/en|tr/terms.html`, `/en|tr/support.html`,
`/en/privacy-request.html` and `/tr/kvkk.html`.

## Publishing warning

`make publish-site` in the kara-koyun repo rsyncs its `docs-site/` over this repository **with `--delete`**
and pushes to `main`. Run as it is, it would remove this site and `app-ads.txt`. Change or retire that target
before using it again; legal text updates now go into `tools/legal/` here.
