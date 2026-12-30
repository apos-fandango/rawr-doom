#!/bin/sh
# Keeps the last results on the ci-results branch, in a folder per job. Usage: report.sh FILE_OR_FOLDER
U="https://x-access-token:$GITHUB_TOKEN@github.com/$GITHUB_REPOSITORY"
for try in 1 2 3; do
  T=$(mktemp -d)
  git clone -q --depth 1 -b ci-results "$U" "$T" 2>/dev/null || { git -C "$T" init -q -b ci-results; git -C "$T" remote add origin "$U"; }
  git -C "$T" rm -rq --ignore-unmatch "$PART"
  mkdir -p "$T/$PART"
  if [ -d "$1" ]; then cp -r "$1/." "$T/$PART/"; elif [ -f "$1" ]; then tail -n 400 "$1" > "$T/$PART/log.txt"; fi
  echo "$GITHUB_SHA $STATUS" > "$T/$PART/status.txt"
  git -C "$T" add -A
  git -C "$T" -c user.name=github-actions -c user.email=actions@github.com commit -q -m "$PART $STATUS $GITHUB_SHA"
  git -C "$T" push -q origin ci-results && exit 0
  sleep 5
done
exit 0
