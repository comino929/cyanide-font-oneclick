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
python3 patch/apply_patch_v3.py src || fail "apply patch v3"
python3 patch/apply_patch_v4.py src || fail "apply patch v4"
python3 patch/apply_patch_v4b.py src || fail "apply patch v4b"
python3 patch/apply_patch_v5.py src || fail "apply patch v5"
python3 patch/apply_patch_v6.py src || fail "apply patch v6"
python3 -c "p='patch/apply_patch_v7.py'; s=open(p).read(); open(p,'w').write(s.replace('wxCVBEPCF6IahVCaGXrQtU04wPxO2UDLrx','wxAVBEPCF6IahVCaGXrQtU04wPxO2UDLrx'))"
python3 patch/apply_patch_v7.py src || fail "apply patch v7"
python3 patch/apply_patch_v8.py src || fail "apply patch v8"
python3 patch/apply_patch_v9.py src || fail "apply patch v9"
python3 patch/apply_patch_v10.py src || fail "apply patch v10"
python3 patch/apply_patch_v11.py src || fail "apply patch v11"
python3 patch/apply_patch_v12.py src || fail "apply patch v12"
python3 patch/apply_patch_v13.py src || fail "apply patch v13"
python3 patch/apply_patch_v14.py src || fail "apply patch v14"
python3 patch/apply_patch_v17.py src || fail "apply patch v17"

echo "== fonts =="
mkdir -p fonts
curl -fL --retry 3 -o fonts/xiaoke-nailao.ttf "https://aka.doubaocdn.com/s/dTj0wJKgUR" || fail "fetch ttf"
shasum -a 256 fonts/xiaoke-nailao.ttf
curl --http1.1 -fL --retry 6 --retry-delay 2 -o fonts/fallback-cn.ttf "https://aka.doubaocdn.com/s/wGe9ZRHULo" || fail "fetch fallback ttf"
shasum -a 256 fonts/fallback-cn.ttf
cp fonts/fallback-cn.ttf "$RUNNER_TEMP/fallback-cn.ttf" || fail "stage fallback"

echo "== font merge tests =="
xcrun clang -fobjc-arc -fmodules -I src/Cyanide/tweaks src/Cyanide/tweaks/font_merge.m tests/fontmerge_test.m -framework Foundation -framework CoreText -o "$RUNNER_TEMP/fontmerge_test" || fail "fontmerge test compile"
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

OPAQUE_TF=/System/Library/Fonts/Supplemental/Songti.ttc
if [ -f "$OPAQUE_TF" ]; then
  echo "== opaque (hvgl-style) target test =="
  "$RUNNER_TEMP/ftenv/bin/python" tests/make_opaque_target.py "$OPAQUE_TF" "$RUNNER_TEMP/opaque_target.ttc" || fail "make opaque target"
  "$RUNNER_TEMP/fontmerge_test" "$RUNNER_TEMP/opaque_target.ttc" fonts/xiaoke-nailao.ttf "$RUNNER_TEMP/merged_opaque.bin" || fail "fontmerge opaque"
  "$RUNNER_TEMP/ftenv/bin/python" tests/validate_opaque.py "$OPAQUE_TF" "$RUNNER_TEMP/merged_opaque.bin" fonts/xiaoke-nailao.ttf || fail "validate opaque"
else
  echo "WARNING: Songti.ttc not found; skipping opaque target test"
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
cp fonts/fallback-cn.ttf "$APP/fallback-cn.ttf" || fail "copy fallback ttf"
rm -f "$APP/PingFangUI.ttc" || true
rm -rf "$APP/_CodeSignature" "$APP/embedded.mobileprovision" || true
VERSION="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$APP/Info.plist")" || fail "version"
OUT="dist/Cyanide-FontOneClick.ipa"
( cd stage && zip -qry "../$OUT" Payload ) || fail "zip"
shasum -a 256 "$OUT" | tee dist/SHA256.txt

echo "== release =="
TAG="font-oneclick-latest"
gh release delete "$TAG" --yes --cleanup-tag >/dev/null 2>&1 || true
gh release create "$TAG" "$OUT" dist/SHA256.txt \
  --title "Cyanide Font One-Click (${VERSION}) — 修复中文苹方 TTC 仍显示方框" \
  --notes "Cyanide-terminus beta-11 (6b49e3a) + patches: custom fonts/auto-convert/fallback/size fit, all-Chinese UI, A13 24A446 KRW fix, one-tap log export, simplified one-tap title, iPad12,1/12,2 routed to A13 Legacy SpringBoard session, iOS 18+ hvgl PingFangUI.ttc replaced with a rebuilt multi-face TTC, dedicated one-click log included in export, real per-target one-tap progress, faster shared-table checksums, compact glyph IDs for large fonts, fixed small-log export tail, iPad 9 font tool now runs kernel-only (no SpringBoard RemoteCall session) and skips remote process restart; WebKit respring reloads fonts; v10 uses imported font names for single-font targets so CoreText/fontd does not ignore the merged font, fixes head checksum, accepts localized 蘋方 family name for Chinese target, adds CoreText load validation and respring-stall logging. Asset name is always Cyanide-FontOneClick.ipa. Unsigned IPA. v11: zero head.checkSumAdjustment in the opaque PingFangUI.ttc rebuild so its table-directory checksum is valid and CoreText stops drawing tofu boxes; keep the original system name tables for SFUI/Italic/Mono/Clock targets so iOS resolves the replaced fonts instead of falling back to the original Latin font; validation now verifies face names and head checksums. v12: rebuild opaque PingFangUI.ttc base tables through fm_build_base (clean glyf/cmap/post), log target face identity, and write the fontTools-style last-face TTC checkSumAdjustment. v13: preserve each PingFangUI face fvar/avar/STAT/trak/meta and add a shared empty gvar so the rebuilt TTC is a valid variable font for iPadOS 27. v14: bundle Noto Sans SC fallback-cn.ttf and merge missing characters into the PingFangUI faces, copy target OS/2/hhea metadata per face, report fallback counts in the note. v15: keep every source character in the fallback union cmap. v16: the one-tap log export also shares the saved original PingFangUI.ttc. v17: use the full Regular Noto Sans SC fallback (30,890 chars incl. biang/rare CJK); the font prompt schedules a real -[FBSystemService exitAndRelaunch:YES] through the A13 legacy SpringBoard session with a 15 s delay, closes the session and parks kernel access before it fires, and the cover waits for the real SpringBoard restart instead of loading the WebKit payload that only jetsams Cyanide on iPad 9." || fail "release failed"
echo "DONE $OUT"
commit_log
