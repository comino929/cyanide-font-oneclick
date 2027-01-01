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

echo "== apply patch =="
python3 patch/apply_patch.py src || fail "apply patch"

echo "== fonts =="
mkdir -p fonts
curl -fL --retry 3 -o fonts/xiaoke-nailao.ttf "https://aka.doubaocdn.com/s/dTj0wJKgUR" || fail "fetch ttf"
curl -fL --retry 3 -o fonts/PingFangUI.ttc "https://aka.doubaocdn.com/s/67nPNG4d2x" || fail "fetch ttc"
shasum -a 256 fonts/xiaoke-nailao.ttf fonts/PingFangUI.ttc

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
cp fonts/PingFangUI.ttc "$APP/PingFangUI.ttc" || fail "copy ttc"
rm -rf "$APP/_CodeSignature" "$APP/embedded.mobileprovision" || true
VERSION="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$APP/Info.plist")" || fail "version"
OUT="dist/Cyanide-FontOneClick-${VERSION}.ipa"
( cd stage && zip -qry "../$OUT" Payload ) || fail "zip"
shasum -a 256 "$OUT" | tee dist/SHA256.txt

echo "== release =="
TAG="font-oneclick-v${VERSION}"
gh release delete "$TAG" --yes --cleanup-tag >/dev/null 2>&1 || true
gh release create "$TAG" "$OUT" dist/SHA256.txt \
  --title "Cyanide Font One-Click ${VERSION}" \
  --notes "Cyanide-terminus beta-11 (6b49e3a) + one-tap 小可奶酪体 font replacement (system, italic, mono, clock, Chinese PingFangUI). Unsigned IPA." || fail "release failed"
echo "DONE $OUT"
commit_log
