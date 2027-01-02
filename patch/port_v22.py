#!/usr/bin/env python3
"""Switch the wired patch to v22 (Cyanide 2.0.14 + WQ Files-style iOS 27 cache cleaner)."""
p = "ci_build.sh"
s = open(p).read()
old = "https://aka.doubaocdn.com/s/to39IkTSSS"
new = "https://aka.doubaocdn.com/s/vWUDqQJFvK"
assert old in s
s = s.replace(old, new, 1)
s = s.replace("download v21 patch", "download v22 patch", 1)
s = s.replace("apply v21 patch (Cyanide 2.0.14 customization)",
              "apply v22 patch (Cyanide 2.0.14 + WQ Files-style cache cleaner)", 1)
open(p, "w").write(s)
print("wired v22 CI (WQ Files-style cache cleaner)")
