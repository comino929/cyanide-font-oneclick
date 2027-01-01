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
    want_family = t[0]["name"].getDebugName(1)
    got_family = o[0]["name"].getDebugName(1)
    assert want_family == got_family, f"family name changed: {got_family!r} != {want_family!r}"
    check_head_checksums(out)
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
