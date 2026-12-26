# IRUYO Seed 0.2

[繁體中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**Try a desktop change before you keep it.** IRUYO Seed boots a small Linux desktop in QEMU. Inspect a diff, try the new desktop, and keep the previous version available for recovery.

[JC.IRUYO](https://iruyo.jc-factory.net/en/) · [MIT](LICENSE) · [Report an issue](https://github.com/baphont/iruyo-seed/issues)

> Source release for x86-64 Linux. Build it locally. There is no ISO, hardware installer, VM disk, model or account in this repository. Start with empty virtual disks. The guest UI is in Traditional Chinese regardless of the host locale.

## First run

1. Build **core** below. No account or model is needed. F4 opens maintenance (系統維護). F7 loads a bundled dashboard example without calling AI.
2. Review the diff with the arrow keys. F8 starts a trial. F9 saves a backup and applies the change. Esc followed by F1 returns to the current desktop. F10 shuts down.
3. **studio** starts with that dashboard installed. Press F3 for diagnostics. **local** runs two offline models and has no virtual NIC. Each edition uses separate disks.

## Build

Ubuntu 24.04 x86-64 · Python 3.12 · Linux 6.8 generic · KVM · QEMU · OVMF

`git python3-cairo fonts-noto-cjk busybox-static cpio gzip zstd xz-utils e2fsprogs util-linux ca-certificates qemu-system-x86 qemu-system-gui`

Use a normal user account. Substitute your paths, including a combined OVMF firmware image, a readable kernel and matching module directory. The kernel needs built-in virtio-blk, ext4, initramfs, framebuffer and namespace support. Allocate 4 vCPUs and 8 GiB RAM. Each persistent data disk has a logical size of 20 GiB. Use local storage that supports sparse files.

```bash
git clone https://github.com/baphont/iruyo-seed.git
cd iruyo-seed
export SEED_RUNTIME="$HOME/.local/share/iruyo-seed02"
export SEED_BIOS=/path/to/OVMF.fd
export KERNEL=/path/to/readable/vmlinuz
export MODDIR=/lib/modules/6.8.0-155-generic
export BUSYBOX=/usr/bin/busybox
export FONT=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc
# export CODEX_BIN=/absolute/path/to/codex
bash tools/runtime.sh "$SEED_RUNTIME"
python3 -IB tests/partitions.py
python3 -IB tests/workflow.py
bash tools/seed.sh test core
bash tools/seed.sh test studio
bash tools/seed.sh run core
```

Tests use disposable 512 MiB data disks. Screenshots and logs go to the check-* directories under SEED_RUNTIME. Run mode keeps changes. Only run one instance of an edition at a time.

## Offline models

Keep the previous environment variables. Supply a llama.cpp Linux CPU build with llama-completion and the libraries listed in tools/vm.py (tested with libllama.so.0.0.8500). Verify both hashes before creating the read-only model disk.

- [Qwen3 1.7B Q4_K_M](https://huggingface.co/ggml-org/Qwen3-1.7B-GGUF) · SHA-256 `d2387ca2dbfee2ffabce7120d3770dadca0b293052bc2f0e138fdc940d9bc7b5`
- [Qwen2.5-Coder 1.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/tree/main) · SHA-256 `cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046`

```bash
export CHAT_MODEL=/path/to/Qwen3-1.7B-Q4_K_M.gguf
export CODE_MODEL=/path/to/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf
export LLAMA_DIR=/path/to/llama
sha256sum "$CHAT_MODEL" "$CODE_MODEL"
CODEX_BIN='' bash tools/runtime.sh "$SEED_RUNTIME/offline"
bash tools/seed.sh models
bash tools/seed.sh test local
bash tools/seed.sh test local --ram-test
bash tools/seed.sh run local
```

Choose a fresh MODEL_IMAGE path to change models. F4 → Tab switches the F7 task between uptime formatting and available memory conversion. F6 accepts typed English. The chat model selects a task or declines it. The coder fills in a function in panel.py. The framework connects it to one shared display field and runs five cases with at most one rewrite. Review the diff even if the checks pass. Models load sequentially inside the VM with three CPU threads and a 2,048-token context.

## Recovery and updates

Under F4, D reopens the latest draft. A new draft replaces it. B restores the backup and R resets the desktop to factory settings. Confirm either with Enter. Account data persists. SYSTEM, BACKUP and FACTORY are three 8 MiB partitions on one virtual disk. Keep separate backups. The kernel, drivers and recovery environment must be rebuilt separately.

From clean sources, a maintainer can run `bash tools/seed.sh release core --sequence 2`. Verify the digest through a trusted independent channel. Boot with `bash tools/seed.sh run core --update /path/to/update-2.json SHA256` and press U. Seed compares the previous base, your edits and the new release. Overlapping edits stop the merge. Updates require the same edition, compatible format and a higher sequence. Installation is manual.

## Optional Codex integration

Set CODEX_BIN to an absolute path to a Linux x86-64 static executable before building core or studio. Use `bash tools/seed.sh run core --online`, then F4 → F5 for [device login](https://developers.openai.com/codex/auth/). F6 and Enter submit your request **and the editable source tree** via [Codex exec](https://developers.openai.com/codex/noninteractive/) using subscription quota. Credentials stay on an unencrypted virtual disk. Do not distribute it. Version 0.2 used Codex 0.179.0 for offline checks. Live authentication and paid requests were not tested. Guest isolation cannot guarantee that generated code is safe.

Seed is an independent project, unaffiliated with OpenAI. The MIT license covers the original source here. Check third-party licenses separately before distributing any images.
