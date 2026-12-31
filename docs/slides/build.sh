#!/usr/bin/env bash
# Builds docs/slides/lipisetu.pdf. Fails on LaTeX errors, missing letters or text that does not fit.
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
for _ in 1 2; do
  xelatex -interaction=nonstopmode -halt-on-error -output-directory="$out" lipisetu.tex >"$out/run.txt" || { tail -25 "$out/run.txt"; exit 1; }
done
if grep -E 'Missing character|Overfull' "$out/lipisetu.log"; then echo "FAIL: see the lines above"; bad=1; fi
cp "$out/lipisetu.pdf" lipisetu.pdf
[ -z "${bad:-}" ] && echo "OK: lipisetu.pdf"
