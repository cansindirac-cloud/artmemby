#!/usr/bin/env bash
# Şifreli Etsy iznini otomasyon-durum dalına yazar. Dalda her zaman tek commit durur.
set -euo pipefail
[ -s "$ETSY_TOKEN_DOSYASI" ] || exit 0
nesne=$(git hash-object -w "$ETSY_TOKEN_DOSYASI")
eski=$(git rev-parse -q --verify FETCH_HEAD:etsy.enc || true)
[ "$nesne" = "$eski" ] && exit 0
agac=$(printf '100644 blob %s\tetsy.enc\n' "$nesne" | git mktree)
export GIT_AUTHOR_NAME="github-actions[bot]" GIT_AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
git push -qf origin "$(git commit-tree "$agac" -m 'Şifreli Etsy izni'):refs/heads/otomasyon-durum"
