#!/usr/bin/env python3
"""v23: keep the A13 Legacy (iPad 9) SpringBoard restart behind its ~25 s teardown,
and download the patch with retries plus a backup mirror URL."""
p = "ci_build.sh"
s = open(p).read()
old = 'curl -fL --retry 3 -o /tmp/v21.diff.gz "https://aka.doubaocdn.com/s/vWUDqQJFvK" || fail "download v22 patch"'
new = ('for v23url in "https://aka.doubaocdn.com/s/bFg7YChVfX" "https://aka.doubaocdn.com/s/TZaUf9cLMC"; do '
       'curl --http1.1 -fL --retry 5 --retry-all-errors --retry-delay 2 --connect-timeout 20 --max-time 180 '
       '-o /tmp/v21.diff.gz "$v23url" && break; sleep 3; done || fail "download v23 patch"')
assert old in s
s = s.replace(old, new, 1)
s = s.replace("apply v22 patch (Cyanide 2.0.14 + WQ Files-style cache cleaner)",
              "apply v23 patch (Cyanide 2.0.14 + WQ cache cleaner + iPad 9 respring crash fix)", 1)
open(p, "w").write(s)
print("wired v23 CI (iPad 9 A13 Legacy respring delay fix)")
