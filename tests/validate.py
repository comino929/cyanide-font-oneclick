#!/usr/bin/env python3
"""Sanity-checks a font produced by fontmerge_adapt against its target/source."""
import sys
from fontTools.ttLib import TTFont, TTCollection


def load(path):
    with open(path, "rb") as f:
        sig = f.read(4)
    if sig == b"ttcf":
        return TTCollection(path, lazy=True).fonts
    return [TTFont(path, lazy=True)]


def main():
    target, source, out = sys.argv[1:4]
    t = load(target)
    s = load(source)[0]
    o = load(out)
    assert len(o) == len(t), f"face count {len(o)} != {len(t)}"
    src_cps = set(s.getBestCmap() or [])
    tgt_cps = set(t[0].getBestCmap() or [])
    common = sorted(c for c in (src_cps & tgt_cps) if c >= 0x20)
    missing = sorted(c for c in (tgt_cps - src_cps) if c >= 0x20)
    cm0 = o[0].getBestCmap() or {}
    have_common = sum(1 for c in common if c in cm0)
    have_missing = sum(1 for c in missing if c in cm0)
    print(f"faces={len(o)} cmap0={len(cm0)} common={have_common}/{len(common)} fallback={have_missing}/{len(missing)}")
    assert have_common > 0 or not common, "no source-covered character survived"

    # Force-parse glyphs in the first few faces to catch structural damage.
    for i, f in enumerate(o[: min(len(o), 4)]):
        glyf = f["glyf"]
        order = f.getGlyphOrder()
        assert len(order) == f["maxp"].numGlyphs, "maxp numGlyphs mismatch"
        for name in order:
            _ = glyf[name]
        print(f"face {i}: glyphs={len(order)} upm={f['head'].unitsPerEm} parsed ok")

    # A few Unicode lookups that should have an outline-bearing glyph.
    for cp in common[:50]:
        name = cm0.get(cp)
        if name:
            assert name != ".notdef"
    print("VALID")


if __name__ == "__main__":
    main()
