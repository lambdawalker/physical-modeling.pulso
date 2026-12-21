#!/usr/bin/env bash
# Take the actual signed bundles from each installer disk image, not the app-only ZIP.
set -euo pipefail
root=$1
output=$2
version=$3
shift 3
[[ $# -ge 2 && $(($# % 2)) -eq 0 ]] || exit 1
work=$(mktemp -d)
mount="$work/mount"
trap 'if mount | grep -Fq " on $mount "; then hdiutil detach "$mount" || exit 1; fi; rm -rf "$work"' EXIT
app="$work/disk/Install Pulso.app"
resources="$app/Contents/Resources"
mkdir -p "$resources/Payload" "$app/Contents/MacOS"
cp "$root/pulso-suite.json" "$resources/"
while [[ $# -gt 0 ]]; do
    disk=$1
    suffix=$2
    shift 2
    product=$(basename "$disk" | cut -d- -f1)
    product_version=$(basename "$disk" | cut -d- -f2)
    hdiutil attach -readonly -quiet -nobrowse -mountpoint "$mount" "$disk"
    source="$mount/Install $product.app/Contents/Resources/Payload"
    for bundle in "$product.app" "$product$suffix.vst3" "${product}Multi$suffix.vst3" "$product-$product_version.clap" "${product}Multi-$product_version.clap"; do
        if [[ "$bundle" == *.clap && ! -d "$source/$bundle" ]]; then continue; fi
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
