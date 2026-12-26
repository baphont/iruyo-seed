#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export SEED_RUNTIME=${SEED_RUNTIME:-$HOME/.local/share/iruyo-seed02}
root=$SEED_RUNTIME
mkdir -p "$root"
export MODEL_IMAGE=${MODEL_IMAGE:-$root/models.ext4}
case "$1" in
 models)
   : "${CHAT_MODEL:?}" "${CODE_MODEL:?}"
   [ ! -e "$MODEL_IMAGE" ] || exit 2
   tmp=$(mktemp -d)
   trap 'rm -rf -- "$tmp" "$tmp.img"' EXIT
   cp "$CHAT_MODEL" "$tmp/chat.gguf"
   cp "$CODE_MODEL" "$tmp/coder.gguf"
   chmod 644 "$tmp"/*.gguf
   chmod 755 "$tmp"
   size=$(( $(du -sm "$tmp" | cut -f1) + 384 ))
   truncate -s "${size}M" "$tmp.img"
   mkfs.ext4 -q -F -m 0 -L SEED-MODELS -d "$tmp" "$tmp.img"
   mv "$tmp.img" "$MODEL_IMAGE";;
 test|run|release) exec python3 -EBs tools/vm.py "$@";;
 *) exit 2;;
esac
