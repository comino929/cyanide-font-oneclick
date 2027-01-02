#!/usr/bin/env python3
"""Make the GitHub release title/body bilingual and use patch/release-notes-latest.md."""
p = "ci_build.sh"
s = open(p).read()
old_title = "Cyanide Font One-Click (${VERSION}) — 移植官方 2.0.14（Beta 12）+ 中文一键换字体"
new_title = "Cyanide Font OneClick (${VERSION}) — 一键换字体 / One-Tap Font Replacer (Cyanide 2.0.14 port)"
assert old_title in s
s = s.replace(old_title, new_title, 1)
start = s.index('  --notes "')
term = '" || fail "release failed"'
end = s.index(term, start) + len(term)
s = s[:start] + '  --notes-file patch/release-notes-latest.md || fail "release failed"' + s[end:]
open(p, "w").write(s)
print("wired bilingual release notes")
