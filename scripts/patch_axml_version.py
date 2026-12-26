#!/usr/bin/env python3
"""Patch versionCode / versionName inside a compiled AndroidManifest.xml (AXML).

Used by the ZIP-level build pipeline so resources.arsc and all other compiled
resources stay byte-identical to the base APK (which keeps delta patches tiny).
"""
import struct
import sys
from pathlib import Path


def parse_string_pool(chunk: bytes):
    (chunk_type, header_size, chunk_size) = struct.unpack_from("<HHI", chunk, 0)
    assert chunk_type == 0x0001, "first chunk must be the string pool"
    string_count, style_count, flags, strings_start, styles_start = struct.unpack_from(
        "<IIIII", chunk, 8
    )
    offsets = struct.unpack_from(f"<{string_count}I", chunk, header_size)
    strings = []
    for off in offsets:
        pos = strings_start + off
        if flags & 0x100:  # UTF-8
            raise NotImplementedError("UTF-8 string pool not supported")
        char_len = struct.unpack_from("<H", chunk, pos)[0]
        strings.append(chunk[pos + 2:pos + 2 + char_len * 2].decode("utf-16le", "replace"))
    return {
        "header_size": header_size,
        "chunk_size": chunk_size,
        "string_count": string_count,
        "style_count": style_count,
        "flags": flags,
        "strings_start": strings_start,
        "styles_start": styles_start,
        "offsets": list(offsets),
        "strings": strings,
        "styles_blob": chunk[styles_start:chunk_size] if styles_start else b"",
    }


def build_string_pool(pool, strings):
    flags = pool["flags"]
    header_size = pool["header_size"]
    body = bytearray()
    offsets = []
    for s in strings:
        offsets.append(len(body))
        enc = s.encode("utf-16le")
        body += struct.pack("<H", len(s)) + enc + b"\x00\x00"
    while len(body) % 4:
        body += b"\x00"
    strings_start = header_size + 4 * len(strings)
    styles_start = strings_start + len(body) if pool["styles_blob"] else 0
    chunk_size = styles_start + len(pool["styles_blob"]) if styles_start else strings_start + len(body)
    header = struct.pack(
        "<HHIIIIII",
        0x0001, header_size, chunk_size,
        len(strings), pool["style_count"], flags, strings_start, styles_start,
    )
    assert header_size == 28, header_size
    return header + struct.pack(f"<{len(offsets)}I", *offsets) + bytes(body) + pool["styles_blob"]


def patch_version(axml: bytes, version_name: str, version_code: int, target_sdk: int | None = None) -> bytes:
    (chunk_type, header_size, chunk_size) = struct.unpack_from("<HHI", axml, 0)
    assert chunk_type == 0x0003, "not an AXML file"
    pool = parse_string_pool(axml[8:])
    pool_end = 8 + pool["chunk_size"]

    strings = list(pool["strings"])
    name_idx = None
    for i, s in enumerate(strings):
        if s and s.replace(".", "").isdigit() and "." in s:
            strings[i] = version_name
            name_idx = i
            break
    if name_idx is None:
        name_idx = len(strings)
        strings.append(version_name)
    old_pkg = "app.netmirror.nmv2"
    new_pkg = "app.openflix.nmv2"
    for i, s in enumerate(strings):
        if s == old_pkg or s.startswith(old_pkg + "."):
            strings[i] = new_pkg + s[len(old_pkg):]
    new_pool_chunk = build_string_pool(pool, strings)
    rest = axml[pool_end:]
    data = bytearray(axml[:8] + new_pool_chunk + rest)
    struct.pack_into("<I", data, 4, len(data))

    # Patch versionCode / versionName attribute in start-element chunks.
    pos = 8 + len(new_pool_chunk)
    while pos + 8 <= len(data):
        ctype, hsize, csize = struct.unpack_from("<HHI", data, pos)
        if csize < 8 or pos + csize > len(data):
            break
        if ctype == 0x0102:  # RES_XML_START_ELEMENT_TYPE
            attr_start, attr_size, attr_count = struct.unpack_from("<HHH", data, pos + hsize + 8)
            assert attr_size == 20, attr_size
            base = pos + hsize + attr_start
            for i in range(attr_count):
                a = base + i * attr_size
                _, name_ref, raw_ref, tv_size, tv_res0, tv_type, tv_data = struct.unpack_from(
                    "<IIIHBBI", data, a
                )
                attr_name = strings[name_ref] if name_ref < len(strings) else ""
                if attr_name == "versionCode":
                    struct.pack_into("<I", data, a + 16, version_code)
                elif attr_name == "versionName":
                    struct.pack_into("<I", data, a + 8, name_idx)
                    struct.pack_into("<HBBI", data, a + 12, tv_size, tv_res0, 0x03, name_idx)
                elif attr_name == "targetSdkVersion" and target_sdk is not None:
                    struct.pack_into("<I", data, a + 16, target_sdk)
        pos += csize
    return bytes(data)


def patch_apk(in_apk: Path, out_apk: Path, version_name: str, version_code: int, target_sdk: int | None = None):
    with zipfile.ZipFile(in_apk, "r") as zi:
        axml = zi.read("AndroidManifest.xml")
        patched = patch_version(axml, version_name, version_code, target_sdk)
        with zipfile.ZipFile(out_apk, "w") as zo:
            for item in zi.infolist():
                data = patched if item.filename == "AndroidManifest.xml" else zi.read(item.filename)
                copy = zipfile.ZipInfo(item.filename, date_time=item.date_time)
                copy.compress_type = item.compress_type
                copy.external_attr = item.external_attr
                copy.create_system = item.create_system
                zo.writestr(copy, data)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print("usage: patch_axml_version.py <in.apk> <out.apk> <versionName> <versionCode>")
        sys.exit(1)
    import zipfile
    patch_apk(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
