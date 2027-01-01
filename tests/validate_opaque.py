#!/usr/bin/env python3
"""Checks the TTC produced from an opaque (hvgl-style, no glyf) system target."""
import os
import sys
from fontTools.ttLib import TTFont, TTCollection


def load(path):
    with open(path, "rb") as f:
        sig = f.read(4)
    if sig == b"ttcf":
        return TTCollection(path, lazy=True).fonts
    return [TTFont(path, lazy=True)]


def check_head_checksums(path):
    """Every face's head directory checksum must be computed with
    checkSumAdjustment = 0 (CoreText/fontd rejects fonts otherwise)."""
    data = open(path, "rb").read()
    if data[:4] == b"ttcf":
        n = int.from_bytes(data[8:12], "big")
        offsets = [int.from_bytes(data[12 + 4 * i:16 + 4 * i], "big") for i in range(n)]
    else:
        offsets = [0]
    for base in offsets:
        nt = int.from_bytes(data[base + 4:base + 6], "big")
        for i in range(nt):
            rec = base + 12 + i * 16
            if data[rec:rec + 4] == b"head":
                csum = int.from_bytes(data[rec + 4:rec + 8], "big")
                off = int.from_bytes(data[rec + 8:rec + 12], "big")
                ln = int.from_bytes(data[rec + 12:rec + 16], "big")
                head = data[off:off + ln]
                zeroed = head[:8] + b"\0\0\0\0" + head[12:]
                zeroed += b"\0" * ((4 - len(zeroed) % 4) % 4)
                actual = sum(int.from_bytes(zeroed[j:j + 4], "big")
                             for j in range(0, len(zeroed), 4)) & 0xFFFFFFFF
                assert actual == csum, f"head checksum {actual:#x} != directory {csum:#x}"
                break


def main():
    original, out, source = sys.argv[1:4]
    t = load(original)
    o = load(out)
    s = load(source)[0]
    assert len(o) == len(t), f"face count {len(o)} != {len(t)}"
    src_cps = set(s.getBestCmap() or [])
    cm0 = o[0].getBestCmap() or {}
    assert src_cps, "source cmap is empty"
    kept = sum(1 for c in src_cps if c in cm0)
    assert kept >= 6000, f"only {kept} source characters survived"
    for idx in (0, min(1, len(t) - 1), len(t) - 1):
        Want = t[idx]["name"].getDebugName(6) or t[idx]["name"].getDebugName(4)
        Got = o[idx]["name"].getDebugName(6) or o[idx]["name"].getDebugName(4)
        assert Want and Want == Got, f"face {idx} name {Got!r} != {Want!r}"
    assert len(o[0].getGlyphOrder()) == o[0]["maxp"].numGlyphs
    for name in o[0].getGlyphOrder():
        _ = o[0]["glyf"][name]
    limit = os.path.getsize(out)
    assert limit > 0
    check_head_checksums(out)
    print(f"faces={len(o)} cmap0={len(cm0)} source_kept={kept}/{len(src_cps)} "
          f"out={limit} bytes faces_ok=True")
    print("OPAQUE VALID")


if __name__ == "__main__":
    main()
