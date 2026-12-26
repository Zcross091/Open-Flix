# OpenFlix

<p align="center">
  <img src="art/icon.png" width="128" height="128" alt="OpenFlix logo" />
</p>

**OpenFlix** is a modernized, privacy-hardened Android APK (ad-free, Liquid Glass UI,
120Hz / VRR refresh-rate control, tablet support) built from decompiled sources
(Smali + JS assets).

- **Package:** `app.openflix.nmv2`
- **Version:** 3.8.1 (code 30801)
- **Target SDK:** 35 (Android 15), Min SDK 24
- **Languages:** Smali, JavaScript, HTML/CSS

## Features

- Automated ad-free startup bypass (verification bypassed natively).
- Redesigned Liquid Glass UI (floating glass dock, tri-mode themes).
- 60/90/120Hz and Dynamic VRR (variable refresh rate) control.
- Tablet & foldable support.
- In-app semver updater that reads GitHub Releases of this fork.

## Build from source

```bash
python3 scripts/build_signed_apk.py --version-name 3.8.1 --version-code 30801
```

Requires `java`, `apksigner` and `zipalign` on `PATH`. Output:
`dist/OpenFlix_v3.8.1.apk`.

The build patches a base APK (upstream v3.8.0, used only as the resource
scaffold). Place it at `~/.cache/openflix-tools/base_v3.8.0.apk` or pass
`--base <path>`.

The build:
1. assembles `classes.dex` from `smali/`,
2. patches the base APK with current `smali/`, `assets/`, `lib/` and `unknown/`
   files plus the version fields,
3. zipaligns,
4. signs with the committed key.

## Signing

This fork ships its signing key in `signing/openflix-release.jks`
(config in `signing/signing.properties`). The key is intentionally public so
builds are reproducible. Do not replace the keystore or alias once a release
has been published: Android only allows an APK to install over an older
version when both are signed with the same certificate.

> Upstream releases use a different signing key, so installing the first fork
> APK over an upstream-installed app requires uninstalling that app once.
> After that, every fork build updates in place via **Settings → App Updates**.

## In-app updates

The native and JS updaters check `https://api.github.com/repos/Zcross091/Open-Flix/releases`.
Publish a signed APK on a GitHub Release and the app offers it.

## Website

Project GitHub Pages site: https://zcross091.github.io/Open-Flix/

## Security

See [SECURITY.md](SECURITY.md).

## License

MIT — see [LICENSE](LICENSE).

## Links

- Repository: https://github.com/Zcross091/Open-Flix
- Releases: https://github.com/Zcross091/Open-Flix/releases
- Docs (llms.txt): [llms.txt](llms.txt)
