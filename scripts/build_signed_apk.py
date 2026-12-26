#!/usr/bin/env python3
"""Build a signed Open-Flix APK from the apktool-decompiled sources.

Steps:
  1. Assemble classes.dex from smali/ with smali 3.0.9.
  2. Patch a base APK (the upstream v3.8.0 APK by default) at the ZIP level:
     replace AndroidManifest.xml (version fields and targetSdkVersion, default
     27), classes.dex and every assets/ / lib/ / unknown/ file that exists in
     this repo; copy every other entry unchanged.
  3. Zipalign, then sign with the committed fork key (signing/openflix-release.jks).

The output is dist/OpenFlix_v<version>.apk and the version files are kept in
sync (apktool.yml, assets/enhancer.js, NMSettingsController.smali).
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
from patch_axml_version import patch_version  # noqa: E402

TOOL_JARS = {
    "smali-3.0.9.jar": "https://maven.google.com/com/android/tools/smali/smali/3.0.9/smali-3.0.9.jar",
    "smali-util-3.0.9.jar": "https://maven.google.com/com/android/tools/smali/smali-util/3.0.9/smali-util-3.0.9.jar",
    "smali-dexlib2-3.0.9.jar": "https://maven.google.com/com/android/tools/smali/smali-dexlib2/3.0.9/smali-dexlib2-3.0.9.jar",
    "guava-33.4.0-jre.jar": "https://repo1.maven.org/maven2/com/google/guava/guava/33.4.0-jre/guava-33.4.0-jre.jar",
    "jcommander-1.82.jar": "https://repo1.maven.org/maven2/com/beust/jcommander/1.82/jcommander-1.82.jar",
    # smali runtime dependencies (from the smali 3.0.9 POM)
    "antlr-3.5.2.jar": "https://repo1.maven.org/maven2/org/antlr/antlr/3.5.2/antlr-3.5.2.jar",
    "antlr-runtime-3.5.2.jar": "https://repo1.maven.org/maven2/org/antlr/antlr-runtime/3.5.2/antlr-runtime-3.5.2.jar",
    "stringtemplate-3.2.1.jar": "https://repo1.maven.org/maven2/org/antlr/stringtemplate/3.2.1/stringtemplate-3.2.1.jar",
}
TOOLS_DIR = Path(os.environ.get("OPENFLIX_TOOLS_DIR", Path.home() / ".cache" / "openflix-tools"))


def load_signing_config():
    cfg = {}
    for line in (ROOT / "signing" / "signing.properties").read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip()
    return cfg


def ensure_tools():
    TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, url in TOOL_JARS.items():
        p = TOOLS_DIR / name
        if not p.exists() or p.stat().st_size < 1000:
            print(f"==> Downloading {name}")
            urllib.request.urlretrieve(url, p)
        paths.append(str(p))
    return ":".join(paths)


def assemble_dex(out_path: Path):
    classpath = ensure_tools()
    print("==> Assembling classes.dex from smali/")
    subprocess.run(
        [
            "java", "-cp", classpath,
            "com.android.tools.smali.smali.Main",
            "assemble", str(ROOT / "smali"), "-o", str(out_path),
        ],
        check=True,
    )


def patch_base_apk(base_apk: Path, out_apk: Path, classes_dex: Path, version_name: str, version_code: int, target_sdk: int | None = None):
    with zipfile.ZipFile(base_apk, "r") as zi:
        manifest_bytes = zi.read("AndroidManifest.xml")
        manifest = patch_version(manifest_bytes, version_name, version_code, target_sdk)
        existing = set(zi.namelist())

    replacements = {
        "AndroidManifest.xml": manifest,
        "classes.dex": classes_dex.read_bytes(),
    }
    additions = {}
    # launcher icons live in the compiled APK at the same res/mipmap-* paths;
    # only .png files may be copied verbatim (the .xml ones are binary there)
    for p in sorted((ROOT / "res").glob("mipmap-*/*.png")):
        rel = p.relative_to(ROOT).as_posix()
        if rel in existing:
            replacements[rel] = p.read_bytes()
        else:
            additions[rel] = p.read_bytes()

    for prefix in ("assets/", "lib/", "unknown/"):
        folder = ROOT / prefix
        if not folder.exists():
            continue
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                rel = p.relative_to(ROOT).as_posix()
                if rel in existing:
                    replacements[rel] = p.read_bytes()
                else:
                    additions[rel] = p.read_bytes()

    remove = {
        n for n in existing
        if n.startswith("META-INF/") and n.upper().endswith((".SF", ".RSA", ".DSA", ".EC", ".MF"))
    }
    # mirror deletions: base entries under the replaced trees that no longer
    # exist in the repo (e.g. the old nm_n_logo.jpg) must not ship
    remove.update(
        n for n in existing
        if n.startswith(("assets/", "lib/", "unknown/")) and not (ROOT / n).is_file()
    )
    with zipfile.ZipFile(base_apk, "r") as zi, zipfile.ZipFile(out_apk, "w") as zo:
        for item in zi.infolist():
            if item.filename in remove:
                continue
            data = replacements.get(item.filename)
            if data is None:
                data = zi.read(item.filename)
            copy = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            copy.compress_type = item.compress_type
            copy.external_attr = item.external_attr
            copy.create_system = item.create_system
            zo.writestr(copy, data)
        for name, data in additions.items():
            copy = zipfile.ZipInfo(name)
            copy.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(copy, data)




def sync_version_files(version_name: str, version_code: int):
    yml = ROOT / "apktool.yml"
    yml.write_text(re.sub(r"^  versionCode: .*", f"  versionCode: {version_code}", yml.read_text(), flags=re.M))
    yml.write_text(re.sub(r"^  versionName: .*", f"  versionName: {version_name}", yml.read_text(), flags=re.M))
    enhancer = ROOT / "assets" / "enhancer.js"
    enhancer.write_text(re.sub(r"^  const NM_VERSION = '.*';", f"  const NM_VERSION = '{version_name}';", enhancer.read_text(), flags=re.M))
    enhancer.write_text(re.sub(r"^  const NM_BUILD = .*;", f"  const NM_BUILD = {version_code};", enhancer.read_text(), flags=re.M))
    ctrl = ROOT / "smali" / "com" / "reactnativecommunity" / "webview" / "NMSettingsController.smali"
    ctrl.write_text(re.sub(r"Attached metadata: OpenFlix v[0-9.]* ", f"Attached metadata: OpenFlix v{version_name} ", ctrl.read_text()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version-name", required=True)
    ap.add_argument("--version-code", type=int, required=True)
    ap.add_argument("--base", help="Base APK to patch (default: cached upstream v3.8.0 APK)")
    ap.add_argument("--out", help="Output signed APK path")
    ap.add_argument("--target-sdk", type=int, default=27, help="targetSdkVersion to set in the manifest (default: 27, so the APK installs on Android 9+ devices)")
    args = ap.parse_args()

    out = Path(args.out) if args.out else ROOT / "dist" / f"OpenFlix_v{args.version_name}.apk"
    out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="openflix-build-") as tmp:
        tmpdir = Path(tmp)
        classes_dex = tmpdir / "classes.dex"
        assemble_dex(classes_dex)

        base = Path(args.base) if args.base else ROOT / "base" / "OpenFlix_v3.8.0.apk"
        if args.base is None and not base.exists():
            raise SystemExit(
                "Base APK not found at " + str(base) + " (or pass --base <path>)."
            )

        unaligned = tmpdir / "unaligned.apk"
        aligned = tmpdir / "aligned.apk"
        patch_base_apk(base, unaligned, classes_dex, args.version_name, args.version_code, args.target_sdk)

        print("==> Zipaligning")
        subprocess.run(["zipalign", "-f", "-p", "4", str(unaligned), str(aligned)], check=True)

        cfg = load_signing_config()
        print(f"==> Signing with {cfg['keystore']} (alias {cfg['alias']})")
        subprocess.run(
            [
                "apksigner", "sign",
                "--ks", str(ROOT / cfg["keystore"]),
                "--ks-key-alias", cfg["alias"],
                "--ks-pass", f"pass:{cfg['storepass']}",
                "--key-pass", f"pass:{cfg['keypass']}",
                "--v1-signing-enabled", "true",
                "--v2-signing-enabled", "true",
                "--v3-signing-enabled", "true",
                "--out", str(out), str(aligned),
            ],
            check=True,
        )
        print("==> Verifying signature")
        subprocess.run(["apksigner", "verify", "--verbose", "--print-certs", str(out)], check=True)
        print(f"==> Done: {out} ({out.stat().st_size / 1024 / 1024:.2f} MB)")

    sync_version_files(args.version_name, args.version_code)


if __name__ == "__main__":
    main()
