#!/bin/bash
set -uo pipefail

LOG="$PWD/build.log"
: > "$LOG"
exec > >(tee -a "$LOG") 2>&1

commit_log() {
  if [ -f "$LOG" ]; then
    cp "$LOG" build-log.txt
    git config user.name "github-actions[bot]"
    git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
    git add build-log.txt || true
    git commit -m "[skip ci] build log" || true
    git push || true
  fi
}

fail() { echo "ERROR: $*"; commit_log; exit 1; }

echo "== xcode =="
xcodebuild -version || fail "no xcodebuild"
xcrun --sdk iphoneos --show-sdk-version || true

echo "== fetch upstream =="
curl -fL --retry 3 -o cyanide.tar.gz "https://github.com/kolbicz/Cyanide-terminus/archive/6b49e3adb77658cd686d55f0d99272f6faa92cf7.tar.gz" || fail "download upstream"
rm -rf src && mkdir -p src
tar -xzf cyanide.tar.gz --strip-components=1 -C src || fail "extract upstream"

echo "== apply patches =="
python3 patch/apply_patch.py src || fail "apply patch v1"
python3 patch/apply_patch_v2.py src || fail "apply patch v2"
cp patch/v2/font_merge.h patch/v2/font_merge.m src/Cyanide/tweaks/ || fail "copy font_merge"
python3 - <<'PYFIX' || fail "fix font_merge"
p = "src/Cyanide/tweaks/font_merge.m"
s = open(p, encoding="utf-8").read()
old = "    __autoreleasing NSString *e = nil, *n = nil;"
new = "    __autoreleasing NSString *e = nil;\n    __autoreleasing NSString *n = nil;"
assert s.count(old) == 1
s = s.replace(old, new)
old2 = """    uint16_t *offPtr = (uint16_t *)offs.mutableBytes;
    for (NSUInteger s = 0; s + 1 < segCount; s++) {
        uint16_t gidIdx = offPtr[s];
        offPtr[s] = (uint16_t)((segCount - s) * 2 + (size_t)gidIdx * 2);
    }"""
new2 = """    uint8_t *offB = (uint8_t *)offs.mutableBytes;
    for (NSUInteger s = 0; s + 1 < segCount; s++) {
        uint16_t gidIdx = fm_rd16(offB + s * 2);
        fm_wr16(offB + s * 2, (uint16_t)((segCount - s) * 2 + (size_t)gidIdx * 2));
    }"""
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, new2)
open(p, "w", encoding="utf-8").write(s)
print("fixed autoreleasing declarations and format4 offsets")
PYFIX

echo "== fonts =="
mkdir -p fonts
curl -fL --retry 3 -o fonts/xiaoke-nailao.ttf "https://aka.doubaocdn.com/s/dTj0wJKgUR" || fail "fetch ttf"
shasum -a 256 fonts/xiaoke-nailao.ttf

echo "== font merge tests =="
xcrun clang -fobjc-arc -fmodules -I src/Cyanide/tweaks src/Cyanide/tweaks/font_merge.m tests/fontmerge_test.m -framework Foundation -o "$RUNNER_TEMP/fontmerge_test" || fail "fontmerge test compile"
python3 -m venv "$RUNNER_TEMP/ftenv" || fail "venv"
"$RUNNER_TEMP/ftenv/bin/pip" install --quiet --disable-pip-version-check fonttools || fail "pip fonttools"
TESTED=0
for TF in /System/Library/Fonts/SFNS.ttf /System/Library/Fonts/SFNSMono.ttf /System/Library/Fonts/PingFang.ttc /System/Library/Fonts/Supplemental/Songti.ttc /System/Library/Fonts/Helvetica.ttc /System/Library/Fonts/Menlo.ttc; do
  [ -f "$TF" ] || continue
  echo "-- test target $TF"
  "$RUNNER_TEMP/fontmerge_test" "$TF" fonts/xiaoke-nailao.ttf "$RUNNER_TEMP/merged_test.bin" || fail "fontmerge $TF"
  "$RUNNER_TEMP/ftenv/bin/python" tests/validate.py "$TF" fonts/xiaoke-nailao.ttf "$RUNNER_TEMP/merged_test.bin" || fail "validate $TF"
  TESTED=$((TESTED + 1))
done
echo "tested targets: $TESTED"
if [ "$TESTED" -eq 0 ]; then
  echo "WARNING: no known macOS target font found; skipping merge tests"
fi

echo "== build =="
( cd src && bash ./build.sh ) || fail "xcodebuild failed"
ls -l src/build/*.ipa || fail "no ipa"

echo "== package =="
IPA="$(ls src/build/Cyanide-*.ipa | head -n 1)"
rm -rf stage dist && mkdir -p stage dist
unzip -q "$IPA" -d stage || fail "unzip ipa"
APP="stage/Payload/Cyanide.app"
[ -d "$APP" ] || fail "no app in ipa"
cp fonts/xiaoke-nailao.ttf "$APP/xiaoke-nailao.ttf" || fail "copy ttf"
rm -f "$APP/PingFangUI.ttc" || true
rm -rf "$APP/_CodeSignature" "$APP/embedded.mobileprovision" || true
VERSION="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$APP/Info.plist")" || fail "version"
OUT="dist/Cyanide-FontOneClick-v2-${VERSION}.ipa"
( cd stage && zip -qry "../$OUT" Payload ) || fail "zip"
shasum -a 256 "$OUT" | tee dist/SHA256.txt

echo "== release =="
TAG="font-oneclick-v2-${VERSION}"
gh release delete "$TAG" --yes --cleanup-tag >/dev/null 2>&1 || true
gh release create "$TAG" "$OUT" dist/SHA256.txt \
  --title "Cyanide Font One-Click v2 (${VERSION}) — custom fonts, fallback merge, size fit" \
  --notes "Cyanide-terminus beta-11 (6b49e3a) + v2: import any TrueType font, auto-convert to system/italic/mono/clock/Chinese packages, missing glyphs filled from the system font, auto size fitting. Unsigned IPA." || fail "release failed"
echo "DONE $OUT"
commit_log
