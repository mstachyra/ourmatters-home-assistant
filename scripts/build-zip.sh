#!/usr/bin/env bash
# Buduje dist/ourmatters.zip do ręcznej instalacji: rozpakowany w katalogu konfiguracji HA
# tworzy custom_components/ourmatters. Pakuje stan z ostatniego commita, nie zmiany robocze.
#
#   bash scripts/build-zip.sh [oczekiwana wersja, np. 0.4.0]
set -euo pipefail
cd "$(dirname "$0")/.."

first() { sed -nE "s/$1/\1/p" "$2" | head -n 1; }
manifest="$(first '^ *"version": "([^"]+)".*' custom_components/ourmatters/manifest.json)"
package="$(first '^ *"version": "([^"]+)".*' ha-card/package.json)"
card="$(first '^const VERSION = "([^"]+)".*' ha-card/src/ourmatters-card.ts)"
expected="${1:-$manifest}"
if [[ -z "$manifest" || "$manifest" != "$expected" || "$package" != "$expected" || "$card" != "$expected" ]]; then
  echo "❌ Różne wersje: oczekiwana $expected, manifest.json $manifest, package.json $package, karta $card" >&2
  exit 1
fi

mkdir -p dist
rm -f dist/ourmatters.zip
dir=custom_components/ourmatters
# Prefiks dotyczy tylko plików licencji, a ścieżki z HEAD są już pełne.
git archive --format=zip -o dist/ourmatters.zip \
  --prefix="$dir/" --add-file=LICENSE --add-file=THIRD_PARTY_LICENSES \
  --prefix= HEAD "$dir"
echo "✅ dist/ourmatters.zip, wersja $manifest"
