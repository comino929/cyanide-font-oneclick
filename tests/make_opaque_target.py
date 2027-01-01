#!/usr/bin/env python3
"""Make a copy of a TTC/TTF with glyf/loca table tags renamed, so it has the
same layout as an iOS 18+ PingFangUI.ttc (no readable outline tables) while
keeping its TTC header, face offsets and name tables intact."""
import struct
import sys


def main():
    src, dst = sys.argv[1], sys.argv[2]
    data = bytearray(open(src, "rb").read())
    if data[:4] == b"ttcf":
        count = struct.unpack(">I", data[8:12])[0]
        offsets = struct.unpack(">" + "I" * count, data[12:12 + 4 * count])
    else:
        offsets = [0]
    changed = 0
    for base in offsets:
        n = struct.unpack(">H", data[base + 4:base + 6])[0]
        for i in range(n):
            rec = base + 12 + i * 16
            tag = bytes(data[rec:rec + 4])
            if tag == b"glyf":
                data[rec:rec + 4] = b"xgyl"
                changed += 1
            elif tag == b"loca":
                data[rec:rec + 4] = b"xoca"
                changed += 1
    if not changed:
        raise SystemExit("no glyf/loca tables found")
    open(dst, "wb").write(data)
    print(f"opaque target: {len(offsets)} faces, renamed {changed} outline tables")


if __name__ == "__main__":
    main()
