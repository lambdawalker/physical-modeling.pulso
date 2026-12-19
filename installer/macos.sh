#!/usr/bin/env bash
# Take the actual signed bundles from each installer disk image, not the app-only ZIP.
set -euo pipefail
root=$1
output=$2
version=$3
work=$(mktemp -d)
mount="$work/mount"
trap 'if mount | grep -Fq " on $mount "; then hdiutil detach "$mount" || exit 1; fi; rm -rf "$work"' EXIT
app="$work/disk/Install Pulso.app"
resources="$app/Contents/Resources"
mkdir -p "$resources/Payload" "$app/Contents/MacOS"
cp "$root/pulso-suite.json" "$resources/"
for disk in "$root"/*.dmg; do
    product=$(basename "$disk" | cut -d- -f1)
    hdiutil attach -readonly -quiet -nobrowse -mountpoint "$mount" "$disk"
    source="$mount/Install $product.app/Contents/Resources/Payload"
    suffix=$(uv run python -c 'import json, sys
matches = [p for p in json.load(sys.stdin) if p["name"] == sys.argv[1]]
assert len(matches) == 1
print(matches[0].get("bundleSuffix", ""))' "$product" < "$root/pulso-suite.json")
    for bundle in "$product.app" "$product$suffix.vst3" "${product}Multi$suffix.vst3"; do
        target="$resources/Payload/$bundle"
        ditto "$source/$bundle" "$target"
        lipo "$target/Contents/MacOS/${bundle%.*}" -verify_arch arm64 x86_64
        codesign --verify --deep --strict "$target"
    done
    hdiutil detach -quiet "$mount"
done
for arch in arm64 x86_64; do
    swiftc -O -target "$arch-apple-macosx11.0" "$(dirname "$0")/Installer.swift" -o "$work/$arch"
done
lipo -create "$work/arm64" "$work/x86_64" -output "$app/Contents/MacOS/Setup"
plist="$app/Contents/Info.plist"
plutil -create xml1 "$plist"
plutil -insert CFBundleIdentifier -string music.pulso.suite.setup "$plist"
plutil -insert CFBundleName -string "Install Pulso" "$plist"
plutil -insert CFBundleExecutable -string Setup "$plist"
plutil -insert CFBundlePackageType -string APPL "$plist"
plutil -insert CFBundleVersion -string "$version" "$plist"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
hdiutil create -quiet -ov -volname "Pulso $version" -srcfolder "$work/disk" -format UDZO "$output"
