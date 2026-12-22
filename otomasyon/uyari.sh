#!/usr/bin/env bash
# Uyarıları depoda issue olarak açar, GitHub da e-posta gönderir. Aynı başlık açıksa yenisini açmaz.
set -euo pipefail
[ -s "$UYARI_DOSYASI" ] || exit 0
jq -c '.[]' "$UYARI_DOSYASI" | while read -r u; do
  baslik=$(jq -r .baslik <<<"$u")
  acik=$(gh issue list --state open --limit 200 --json title | jq --arg b "$baslik" 'any(.[]; .title == $b)')
  [ "$acik" = true ] || gh issue create --title "$baslik" --body "$(jq -r .metin <<<"$u")" --assignee "$GITHUB_REPOSITORY_OWNER"
done
