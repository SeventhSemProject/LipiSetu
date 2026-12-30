#!/usr/bin/env bash
# Downloads the frozen Nepali Wikipedia dump (1 December 2026) and checks its SHA-1.
# Do not switch to another dump: passage ids and judgements depend on this one.
set -euo pipefail
date=20261201
name=newiki-$date-pages-articles.xml.bz2
sha1=3df9c383451ca0d277b377c7efef7c2509d63d4b
dir=data/raw/newiki
mkdir -p "$dir"
if ! echo "$sha1  $dir/$name" | sha1sum --check --status 2>/dev/null; then
  if ! curl -fSL --retry 3 -o "$dir/$name" "https://dumps.wikimedia.org/newiki/$date/$name"; then
    echo "Could not download $name. Wikimedia removes old dumps after some months;" \
      "copy the file from a teammate into $dir/ instead." >&2
    exit 1
  fi
  echo "$sha1  $dir/$name" | sha1sum --check
fi
