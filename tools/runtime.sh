#!/bin/bash
# Run only this trusted packager. No guest-supplied build step is executed on the host.
set -euo pipefail
out=$1
mkdir -p "$out"
out=$(realpath "$out")
: "${KERNEL:?set KERNEL to a readable x86_64 Linux image}"
: "${MODDIR:?set MODDIR to the matching lib/modules/VERSION directory}"
bb=${BUSYBOX:-/bin/busybox}
font=${FONT:-/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc}
test -f "$font"
if [ -n "${CODEX_BIN:-}" ];then
    [[ "$CODEX_BIN" = /* ]] && test -x "$CODEX_BIN" || exit 2
fi
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir "$tmp/root"
cd "$tmp/root"
mkdir -p bin dev proc sys run tmp var/seed etc/fonts etc/ssl/certs lib64 modules usr/bin usr/lib/python3/dist-packages usr/share/fonts os
cp -L "$bb" bin/busybox
chmod 755 bin/busybox
ln -s busybox bin/sh
ver=$(/usr/bin/python3 -c 'import sys; print("python%d.%d"%sys.version_info[:2])')
cp -L /usr/bin/python3 usr/bin/python3
cp -L /usr/bin/unshare usr/bin/unshare
cp -L /etc/ssl/certs/ca-certificates.crt etc/ssl/certs/
printf 'hosts: files dns\n' >etc/nsswitch.conf
printf '127.0.0.1 localhost seed\n' >etc/hosts
cp -r "/usr/lib/$ver" usr/lib/
cp -r /usr/lib/python3/dist-packages/cairo usr/lib/python3/dist-packages/
cp -L "$font" usr/share/fonts/NotoSansCJK-Regular.ttc
echo '<fontconfig><dir>/usr/share/fonts</dir><cachedir>/tmp/fonts</cachedir></fontconfig>' >etc/fonts/fonts.conf
printf 'root:x:0:0:root:/:/bin/sh\nseed:x:1000:1000:seed:/tmp:/bin/sh\ncodex:x:1001:1001:codex:/var/seed/account:/bin/sh\n' >etc/passwd
printf 'root:x:0:\nseed:x:1000:\ncodex:x:1001:\n' >etc/group
for i in hid hid-generic usbhid psmouse e1000; do
    f=$(find "$MODDIR" -name "$i.ko*" -print -quit)
    case "$f" in
        *.ko.zst) zstd -dq "$f" -o "modules/$i.ko";;
        *.ko.xz) xz -dc "$f" >"modules/$i.ko";;
        *.ko) cp "$f" modules/;;
        *) echo "missing $i module" >&2;exit 1;;
    esac
done
for f in usr/bin/* usr/lib/python3/dist-packages/cairo/*.so usr/lib/"$ver"/lib-dynload/*.so;do
    ldd "$f" 2>/dev/null || :
done | awk '/=> \// {print $3}'|sort -u|while read -r f;do cp -L --parents "$f" .;done
cp -L --parents /lib64/ld-linux-x86-64.so.2 .
if [ -n "${CODEX_BIN:-}" ];then cp -L "$CODEX_BIN" usr/bin/codex; chmod 755 usr/bin/codex;fi
find . -print0 | cpio --null -o --quiet -H newc --owner=0:0 |gzip -1 >"$tmp/runtime.gz"
cp "$KERNEL" "$out/linux"
mv "$tmp/runtime.gz" "$out/runtime.gz"
printf '%s\n' "$ver" >"$out/python.version"
du -h "$out/linux" "$out/runtime.gz"
