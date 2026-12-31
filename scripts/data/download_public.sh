#!/usr/bin/env bash
# Downloads the public datasets one at a time and checks them. See docs/data/DATA_CARD.md.
set -euo pipefail
hub=https://huggingface.co/datasets
fetch() { # SHA-256, output file, URL
  if ! echo "$1  $2" | sha256sum --check --status 2>/dev/null; then
    mkdir -p "$(dirname "$2")"
    curl -fSL --retry 3 -o "$2" "$3"
    echo "$1  $2" | sha256sum --check
  fi
}
fetch 8bdcc5957d701ea36b63c00c713b43bc30902774b70736737d480e77929de92c \
  data/raw/aksharantar/nep.zip "$hub/ai4bharat/Aksharantar/resolve/main/nep.zip"
unzip -qn data/raw/aksharantar/nep.zip -d data/raw/aksharantar/files
fetch 89380baef5b5912e9e5d43214a39bad81643b9c58cafe449c1b155296cb3405b \
  data/raw/nepali_flow_roman/train.parquet \
  "$hub/Boredoom17/Nepali-Flow-Roman/resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet"
fetch 2829002faf4c4930c3d411350c5f28be1b60da320fe9d1d49c0a5bef1f76b066 \
  data/raw/nepali_squad/train.parquet \
  "$hub/Bibek1129/nepali_SQuAD/resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet"
