#!/bin/sh
# Regenerate spaced for the Crystal line from the realme trees and the phone's own (masked) tree and GPT, then compare with the
# real Crystal device repo and print every difference.
# Usage: proof/crystal.sh ANDROID_DEVICE ANDROID_KERNEL FDT GPT OUT REAL_REPO [OURS_DIR...]
set -e
here=$(cd "$(dirname "$0")/.." && pwd)
dev=$1 ker=$2 fdt=$3 gpt=$4 out=$5 real=$6
shift 6
ours=""
for d in "$@"; do ours="$ours --ours $d"; done
python3 -I "$here/bringup.py" spaced --line crystal --android-device "$dev" --android-kernel "$ker" --title "realme 8i" --maintainer DrtSinX98 --project 21690 \
	--fdt "$fdt" --gpt "$gpt" $ours --out "$out" >/dev/null
python3 -I "$here/proof/crystal_check.py" "$out" "$real"
python3 -I "$here/bringup.py" spaced --line crystal --android-device "$dev" --android-kernel "$ker" --title "realme 8i" --maintainer DrtSinX98 --project 21690 \
	--fdt "$fdt" --gpt "$gpt" $ours --out "$out.again" >/dev/null
diff -r "$out" "$out.again" && echo "deterministic: two runs, no difference"
rm -rf "$out.again"
