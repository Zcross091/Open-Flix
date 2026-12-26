# OpenFlix

<p align="center">
  <img src="art/icon.png" width="128" height="128" alt="OpenFlix logo" />
</p>

<p align="center">
  <a href="https://github.com/Zcross091/Open-Flix/releases/latest"><img src="https://img.shields.io/github/v/release/Zcross091/Open-Flix?style=for-the-badge" alt="Latest release" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Zcross091/Open-Flix?style=for-the-badge" alt="License: AGPL-3.0" /></a>
  <img src="https://img.shields.io/badge/Android-8.1%2B%20(API%2027)-3DDC84?style=for-the-badge&logo=android&logoColor=white" alt="Android 8.1+ (API 27)" />
</p>

**OpenFlix** is an ad-free, privacy-hardened Android streaming APK with a redesigned
Liquid Glass UI, 60/90/120Hz + Dynamic VRR display control, and full tablet support.
It is built from apktool-decompiled sources (Smali + JavaScript assets) and is
maintained by [Zcross091](https://github.com/Zcross091).

- 🌐 Website: https://zcross091.github.io/Open-Flix/
- ⬇️ Download: https://github.com/Zcross091/Open-Flix/releases
- 📦 Package: `app.openflix.nmv2`

## Specifications

| | |
| :--- | :--- |
| **App name** | OpenFlix |
| **Package** | `app.openflix.nmv2` |
| **Current version** | 3.8.1 (versionCode 30801) |
| **Platform** | Android 8.1+ (API 27) — Target SDK 27, Min SDK 24 |
| **Form factors** | Phones, tablets & foldables |
| **Display** | 60Hz / 90Hz / 120Hz / Dynamic VRR (variable refresh rate) |
| **UI** | Liquid Glass floating dock, Grey Dark / AMOLED Dark / Light themes |
| **License** | AGPL-3.0 (see [LICENSE](LICENSE)) |
| **Maintainer** | [Zcross091](https://github.com/Zcross091) |

## Features

- **Automated ad-free startup** — verification/ad interruptions are bypassed natively;
  no manual browser hops.
- **Liquid Glass UI** — floating glass pill dock, tri-mode themes
  (Grey Dark, pure-black AMOLED Dark, Light), animated settings & library.
- **Display engine** — 60/90/120Hz modes plus Dynamic VRR: boosts to the panel's
  max refresh rate on touch, drops to the lowest supported rate when idle.
- **Tablet & foldable ready** — responsive breakpoints, multi-density support.
- **Privacy-hardened** — no location tracking, no background audio capture, no
  media projection, no trackers (see [SECURITY.md](SECURITY.md)).
- **In-app updates** — the native + JS updaters check this repo's GitHub Releases
  and offer the new signed APK in-app (**Settings → App Updates**).

## Branding

The OpenFlix play-ring logo (gradient ribbon forming an “O” with a play tip,
*Open* in white + *Flix* in gradient, “STREAMING SERVICE” subtitle) is used as:

- the **launcher icon** in every density (`res/mipmap-*/ic_launcher*.png`,
  including the adaptive-icon foreground),
- the **startup animation logo** (`assets/openflix_logo.jpg`, shown by
  `assets/nm_intro.html`),
- the **in-app header icon** (`NM_APP_ICON_URI` in `assets/enhancer.js`).

Logo sources live in `art/openflix-logo-source.png` (master) and
`art/openflix-symbol.png` (symbol only). Regenerate every derived asset with:

```bash
python3 scripts/generate_openflix_logo.py   # requires Pillow
```

## Build from source

```bash
python3 scripts/build_signed_apk.py --version-name 3.8.1 --version-code 30801
# custom output: add  --out dist/my.apk
```

**Requirements:** `java`, `apksigner`, `zipalign` and `python3` on `PATH`
(`Pillow` only for regenerating the logo). Output: `dist/OpenFlix_v3.8.1.apk`.

The build (`scripts/build_signed_apk.py`):

1. assembles `classes.dex` from `smali/` (smali 3.0.9, auto-downloaded),
2. patches the base APK stored in this repo at `base/OpenFlix_v3.8.0.apk`
   (used only as the resource scaffold) with the current `smali/`,
   `assets/`, `lib/` and `unknown/` files (mirroring deletions),
   `res/mipmap-*/*.png` launcher icons,
   and the `versionName`/`versionCode`/package fields plus
   `targetSdkVersion` in the compiled manifest
   (`scripts/patch_axml_version.py`),
3. zipaligns and signs with the committed fork key (below), then verifies.

By default the build sets `targetSdkVersion` to **27** (Android 8.1+), so the
single universal APK (all four ABIs: arm64-v8a, armeabi-v7a, x86, x86_64)
installs on Android 9+ devices and up. Override with `--target-sdk N`.

> **Note:** `base/OpenFlix_v3.8.0.apk` is ~51 MB, so Git may warn about large
> files — that is expected; no Git LFS is required.

## CI / CD

| Workflow | Trigger | Result |
| :--- | :--- | :--- |
| [`build.yml`](.github/workflows/build.yml) | every push, any branch | builds + signs the APK (version from `apktool.yml`) and uploads it as a workflow artifact |
| [`release.yml`](.github/workflows/release.yml) | push of a `v*` tag | builds the signed APK for that version and creates a GitHub Release with it attached |
| [`update-badges.yml`](.github/workflows/update-badges.yml) | schedule / release events | regenerates the Liquid Glass badge SVGs in `art/badges/` |

To cut a release:

```bash
git tag v3.8.2 && git push origin v3.8.2
```

The tag drives the build: `3.8.2` → versionName `3.8.2`, versionCode `30802`
(`major*10000 + minor*100 + patch`). The release workflow attaches
`dist/OpenFlix_v3.8.2.apk` to a new GitHub Release, which is exactly what the
in-app updater offers to existing installs.

## Signing & in-app updates

This fork ships its signing key in `signing/openflix-release.jks`
(config in `signing/signing.properties`) so builds are reproducible.
**Never replace this keystore or alias** once a release has been published:
Android only installs an APK over an older version when both are signed with
the same certificate.

- The updaters in `smali/` (`NMUpdateManager`, `NMDownloadManager`) and
  `assets/enhancer.js` check `Zcross091/Open-Flix` GitHub Releases
  (API with `.atom` / `expanded_assets` fallbacks).
- Publishing a signed APK on a new release is all it takes for installed apps
  to be offered the update in place — same package, same data, no uninstall.

> Installing the first fork build over an app signed with a *different* key
> (e.g. an older upstream install) requires uninstalling that app once.

## Project structure

```
smali/                  app code (incl. webview bridge, updaters, display engine)
assets/                 enhancer.js, intro/offline pages, openflix_logo.jpg, fonts
res/                    resources incl. mipmap-* launcher icons
base/                   base scaffold APK used by the build
art/                    logo sources + generated badges
scripts/                build_signed_apk.py, patch_axml_version.py,
                        generate_openflix_logo.py, badge generator
signing/                committed signing key + config
docs/                   GitHub Pages site (Fluent/Fabric CSS)
.github/workflows/      build.yml, release.yml, update-badges.yml
```

## Website

The GitHub Pages site lives in [`docs/`](docs/index.html) (Fluent / Fabric CSS
from Microsoft's CDN) and is served at https://zcross091.github.io/Open-Flix/
when Pages is enabled with the `main` branch `/docs` source.

## Security

See [SECURITY.md](SECURITY.md) for supported versions, how to report a
vulnerability privately, and the (intentionally public) signing-key notes.

## License

**AGPL-3.0** — see [LICENSE](LICENSE). Copyright © 2026 Zcross091.

Under the AGPL, anyone who forks or redistributes OpenFlix must license their
version under the AGPL as well and provide its source code — credit to the
original author must be preserved.

## Links

- Repository: https://github.com/Zcross091/Open-Flix
- Releases: https://github.com/Zcross091/Open-Flix/releases
- Website: https://zcross091.github.io/Open-Flix/
- Machine-readable summary: [llms.txt](llms.txt)
