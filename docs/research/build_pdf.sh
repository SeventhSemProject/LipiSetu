#!/usr/bin/env bash
# Build gap_report.pdf from gap_report.md.
# Needs: pandoc, xelatex, and the Noto Serif Devanagari font.
set -euo pipefail
cd "$(dirname "$0")"

python3 make_bib.py
[ -n "$(fc-list "Noto Serif Devanagari")" ] || { echo "Install the Noto Serif Devanagari font first." >&2; exit 1; }

pandoc gap_report.md -o gap_report.pdf \
  --citeproc --pdf-engine=xelatex \
  --lua-filter=pdf/report.lua --include-in-header=pdf/header.tex \
  -V papersize=a4 -V geometry:margin=2.2cm -V fontsize=11pt \
  -V colorlinks=true -V linkcolor=NavyBlue -V urlcolor=NavyBlue -V citecolor=NavyBlue 2>&1 | tee build.log
if grep -q "Missing character" build.log; then echo "Some letters are missing from the PDF." >&2; exit 1; fi
rm build.log
echo "Built gap_report.pdf"
