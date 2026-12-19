#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

version=panvk-kbase-v26.3.1
release="https://github.com/zenithblue-oss/panvk-kbase-android/releases/download/$version"
out="${1:-build/a05-panvk-kbase}"
archive="$out/Mesa-PanVK-Android-v26.3.1-795ca7ff.adpkg.zip"
source="https://raw.githubusercontent.com/zenithblue-oss/panvk-kbase-android/7f33aa71"
mesa="https://raw.githubusercontent.com/mirror/mesa/5a07217f034b3e50d8c7c7794f97a2df1742613b"

mkdir -p "$out"
curl -L --fail --silent --show-error -o "$archive" \
  "$release/Mesa-PanVK-Android-v26.3.1-795ca7ff.adpkg.zip"
echo "0c61ef0cdd5c9314715c4a0cc34a5929dbd727ce7a30545b947577e83600b900  $archive" \
  | sha256sum -c -
unzip -oq "$archive" -d "$out"
echo "62c2b3f98ca987d5ab50b6f01e2d2c1c5b3ee995fe93666aa5da9415f65c3348  $out/libvulkan_panfrost.so" \
  | sha256sum -c -

curl -L --fail --silent --show-error -o "$out/NOTICE.md" "$source/NOTICE.md"
{
  cat "$out/NOTICE.md"
  printf '\n## Exact release provenance\n\n'
  cat "$out/SOURCE.json"
  printf '\n'
  cat "$out/VALIDATION.json"
  printf '\n## Mesa license texts (Mesa 5a07217f)\n'
  for license in Apache-2.0 BSL-1.0 GPL-1.0-or-later GPL-2.0-only MIT SGI-B-2.0; do
    printf '\n### %s\n\n' "$license"
    curl -L --fail --silent --show-error "$mesa/licenses/$license"
  done
  printf '\n### Linux syscall note\n\n'
  curl -L --fail --silent --show-error "$mesa/licenses/exceptions/Linux-Syscall-Note"
  printf '\n### Vendored kbase UAPI notices\n'
  for license in GPL-2.0.txt Linux-syscall-note.txt MIT.txt; do
    printf '\n#### %s\n\n' "$license"
    curl -L --fail --silent --show-error "$source/LICENSES/$license"
  done
  printf '\n## Per-file Mesa copyright and SPDX notices\n\n'
  printf 'Mesa source: https://gitlab.freedesktop.org/mesa/mesa/-/tree/5a07217f034b3e50d8c7c7794f97a2df1742613b\n'
  printf 'Binary SHA-256: 62c2b3f98ca987d5ab50b6f01e2d2c1c5b3ee995fe93666aa5da9415f65c3348\n'
} > "$out/NOTICES.txt"

printf 'PanVK driver: %s/libvulkan_panfrost.so\n' "$out"
printf 'PanVK notices: %s/NOTICES.txt\n' "$out"
