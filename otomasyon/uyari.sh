#!/usr/bin/env bash
# Uyarıları depoda issue olarak açar, GitHub da e-posta gönderir. Aynı başlık açıksa yenisini açmaz.
# Bütün mağazalar okunabildiyse, artık geçerli olmayan uyarıları kapatır.
set -euo pipefail
[ -s "$UYARI_DOSYASI" ] || exit 0
acik=$(gh issue list --state open --author "app/github-actions" --limit 200 --json number,title)
jq -c '.uyarilar[]' "$UYARI_DOSYASI" | while read -r u; do
  baslik=$(jq -r .baslik <<<"$u")
  jq -e --arg b "$baslik" 'any(.[]; .title == $b)' <<<"$acik" >/dev/null ||
    gh issue create --title "$baslik" --body "$(jq -r .metin <<<"$u")" --assignee "$GITHUB_REPOSITORY_OWNER"
done
if [ "$(jq .tamam "$UYARI_DOSYASI")" = true ]; then
  jq -r --slurpfile u "$UYARI_DOSYASI" '[$u[0].uyarilar[].baslik] as $b | .[] | select(.title as $t | $b | index($t) | not) | .number' <<<"$acik" |
    while read -r n; do gh issue close "$n" --comment "Çözüldü." </dev/null; done
fi
