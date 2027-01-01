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
    print(f"faces={len(o)} cmap0={len(cm0)} source_kept={kept}/{len(src_cps)} "
          f"out={limit} bytes faces_ok=True")
    print("OPAQUE VALID")


if __name__ == "__main__":
    main()
