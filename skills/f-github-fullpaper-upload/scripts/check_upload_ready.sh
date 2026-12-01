#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <path-to-paper-dir-inside-full-paper>" >&2
  exit 2
fi

PAPER_DIR="$1"
if [[ ! -d "$PAPER_DIR" ]]; then
  echo "ERROR: directory not found: $PAPER_DIR" >&2
  exit 1
fi

echo "== Checking $PAPER_DIR =="

# 1. Required top-level files/dirs
for req in README.md DATASETS.md manuscript/main.tex manuscript/main.pdf; do
  if [[ ! -e "$PAPER_DIR/$req" ]]; then
    echo "FAIL: missing required path: $req" >&2
    exit 1
  fi
done
echo "PASS: required files present"

# 2. Forbidden secret or raw-data filenames
BAD_FILES=$(find "$PAPER_DIR" -type f \( \
  -name ".env" -o -name "*.env" -o -name "credentials.json" -o -name "*.pem" -o -name "*.key" -o -name "config.toml" \
  -o -name "*.pt" -o -name "*.pth" -o -name "*.ckpt" -o -name "*.onnx" -o -name "*.h5" -o -name "*.safetensors" \
  -o -name "*.npz" -o -name "*.npy" -o -name "*.aux" -o -name "*.bbl" -o -name "*.fls" -o -name "*.fdb_latexmk" \
  -o -name ".DS_Store" \))
if [[ -n "$BAD_FILES" ]]; then
  echo "FAIL: forbidden files detected:" >&2
  echo "$BAD_FILES" >&2
  exit 1
fi
echo "PASS: no forbidden secrets, raw data, or LaTeX build artifacts"

# 3. Large file check (>50MB)
LARGE_FILES=$(find "$PAPER_DIR" -type f -size +50M)
if [[ -n "$LARGE_FILES" ]]; then
  echo "FAIL: files exceeding 50MB:" >&2
  echo "$LARGE_FILES" >&2
  exit 1
fi
echo "PASS: all files <= 50MB"

# 4. Clean temporary directory LaTeX rebuild check
TMPD=$(mktemp -d)
trap 'rm -rf "$TMPD"' EXIT
cp -r "$PAPER_DIR/manuscript/"* "$TMPD/"
(cd "$TMPD" && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex > /dev/null 2>&1)
if [[ ! -s "$TMPD/main.pdf" ]]; then
  echo "FAIL: clean rebuild did not produce main.pdf" >&2
  exit 1
fi
echo "PASS: clean directory latexmk rebuild succeeded ($(wc -c < "$TMPD/main.pdf") bytes)"

# 5. Regenerate SHA256SUMS.txt
(cd "$PAPER_DIR" && find . -type f -not -name "SHA256SUMS.txt" -not -name ".DS_Store" | sed 's|^\./||' | sort | xargs shasum -a 256 > SHA256SUMS.txt)
echo "PASS: SHA256SUMS.txt updated ($(wc -l < "$PAPER_DIR/SHA256SUMS.txt") files)"
