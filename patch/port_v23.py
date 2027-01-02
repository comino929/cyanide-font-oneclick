#!/usr/bin/env python3
"""v23: keep the A13 Legacy (iPad 9) SpringBoard restart behind its ~25 s teardown."""
p = "ci_build.sh"
s = open(p).read()
old = "https://aka.doubaocdn.com/s/vWUDqQJFvK"
new = "https://aka.doubaocdn.com/s/bFg7YChVfX"
assert old in s
s = s.replace(old, new, 1)
s = s.replace("download v22 patch", "download v23 patch", 1)
s = s.replace("apply v22 patch (Cyanide 2.0.14 + WQ Files-style cache cleaner)",
              "apply v23 patch (Cyanide 2.0.14 + WQ cache cleaner + iPad 9 respring crash fix)", 1)
open(p, "w").write(s)
print("wired v23 CI (iPad 9 A13 Legacy respring delay fix)")
