# Security Policy

## Supported versions

| Version | Supported |
| ------- | --------- |
| 3.8.1 (code 30801) | ✅ |
| < 3.8.1 | ❌ |

## Reporting a vulnerability

Please report security issues privately via GitHub Security Advisories on this
repository (`Security` → `Report a vulnerability`). Do not open public issues
for vulnerabilities.

## Signing key

This fork ships its signing key in `signing/openflix-release.jks` and the
config in `signing/signing.properties`. The key is intentionally public so
builds are reproducible. Do not replace the keystore or alias once a release
has been published: Android only allows an APK to install over an older
version when both are signed with the same certificate.

## Privacy

The app is ad-free and privacy-hardened: no location tracking, no background
audio capture, no media projection, and no third-party trackers in the UI
code paths.
