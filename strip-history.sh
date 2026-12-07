#!/usr/bin/env bash
# Shrink the repository by removing large files from its HISTORY, not just its working tree.
#
# Two things ride along in every clone even though neither is in the current build: veyra-tarot.zip,
# and the first, oversized version of Veyra's artwork. Together they are about 14 MB of a 18 MB
# .git, and git keeps them forever because a commit that once contained a file always contains it.
#
# This rewrites every commit, so afterwards:
#   - the push must be forced
#   - every other clone of this repo must be re-cloned or hard-reset; pulling will not work
# A backup branch is made first, so nothing is lost until you delete it.
#
#   bash strip-history.sh          # show what would go
#   bash strip-history.sh --run    # do it
set -e
cd "$(dirname "$0")"

echo "Largest objects in history now:"
git rev-list --objects --all \
  | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' \
  | awk '$1=="blob"{print $3, $4}' | sort -rn | head -10 \
  | awk '{printf "  %6.2f MB  %s\n", $1/1048576, $2}'
echo "  .git is currently $(du -sh .git | cut -f1)"

if [ "$1" != "--run" ]; then
    echo
    echo "Nothing changed. Run 'bash strip-history.sh --run' to strip them."
    exit 0
fi

git branch -f backup-before-strip
echo "Backup branch 'backup-before-strip' made. Stripping..."

FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch -f --prune-empty --index-filter '
  git rm -q --cached --ignore-unmatch veyra-tarot.zip
  for f in assets/veyra/chest.png assets/veyra/neutral.png assets/veyra/point.png \
           assets/veyra/present.png assets/veyra/wink.png; do
    sha=$(git ls-files -s -- "$f" 2>/dev/null | awk "{print \$2}")
    if [ -n "$sha" ] && [ "$(git cat-file -s $sha)" -gt 1000000 ]; then
      git rm -q --cached --ignore-unmatch -- "$f"
    fi
  done
' --tag-name-filter cat -- --all

rm -rf .git/refs/original
git reflog expire --expire=now --all
git gc --prune=now --aggressive

echo
echo ".git is now $(du -sh .git | cut -f1)"
ls assets/veyra/ >/dev/null && echo "Her artwork is still here, at its current size."
echo
echo "Now push it:   git push --force origin HEAD:main"
echo "Every other clone (a Codespace, another machine) must then be re-cloned, or:"
echo "   git fetch origin && git reset --hard origin/main"
echo "When you are happy:   git branch -D backup-before-strip"
