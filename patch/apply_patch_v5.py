#!/usr/bin/env python3
"""v5: drop the bundled font name from the one-tap row title."""
import pathlib, sys
p = pathlib.Path(sys.argv[1]) / "Cyanide/LaraViewController.m"
s = p.read_text(encoding="utf-8")
old = 'c.text = @"⚡️ 一键替换全部字体（小可奶酪体）";'
new = 'c.text = @"⚡️ 一键替换全部字体";'
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new), encoding="utf-8")
print("v5 done")
