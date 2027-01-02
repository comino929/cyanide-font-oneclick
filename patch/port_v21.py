#!/usr/bin/env python3
"""Point ci_build.sh at Cyanide 2.0.14 (upstream 0fa214e) and apply the combined
v21 custom diff (all font one-click customization on top of 2.0.14)."""
p = "ci_build.sh"
s = open(p).read()
OLD = "6b49e3adb77658cd686d55f0d99272f6faa92cf7"
NEW = "0fa214eeda6a3bfe45324e26f2b358b38c8d9b06"
assert OLD in s
s = s.replace(OLD, NEW)
start = s.index('echo "== apply patches =="')
end = s.index('echo "== fonts =="')
block = '''echo "== apply patches =="
curl -fL --retry 3 -o /tmp/v21.diff.gz "https://aka.doubaocdn.com/s/to39IkTSSS" || fail "download v21 patch"
gzip -dc /tmp/v21.diff.gz | patch -p1 -d src || fail "apply v21 patch (Cyanide 2.0.14 customization)"

'''
s = s[:start] + block + s[end:]
# Update release title/notes wording for the 2.0.14 port (best effort).
s = s.replace('Cyanide Font One-Click (${VERSION}) — 修复中文苹方 TTC 仍显示方框',
              'Cyanide Font One-Click (${VERSION}) — 移植官方 2.0.14（Beta 12）+ 中文一键换字体')
open(p, "w").write(s)
print("wired v21 CI on Cyanide 2.0.14")
