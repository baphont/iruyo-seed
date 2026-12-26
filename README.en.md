# IRUYO Seed 0.2

[繁體中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**An experiment in how an operating system can participate in its own development.**

IRUYO Seed is an open-source operating system built on Linux. Model inference, editable system sources, isolated testing and version management run inside the same virtual machine. Developers can review generated code and run a candidate desktop from the system they are using, then decide whether to install it.

Our goal is to let users describe a requirement in natural language and have the OS plan, implement, verify and maintain the change as part of their own branch.

[JC.IRUYO](https://iruyo.jc-factory.net/en/) · [MIT](LICENSE) · [Report an issue](https://github.com/baphont/iruyo-seed/issues)

## Project status

**0.2 · Developer preview · x86-64 Linux / QEMU** — Local has demonstrated offline inference, code generation, isolated testing, installation and rollback for two desktop display tasks. Autonomous maintenance of the entire OS remains a research goal.

| Edition | Purpose | Runtime |
| --- | --- | --- |
| `core` | Minimal desktop with a bundled multi-file dashboard patch | Offline by default. The example uses no model. |
| `studio` | Resource dashboard and F3 diagnostics | Same build process as Core, separate disks |
| `local` | Generate and verify desktop code with two local models | No virtual NIC or account. Supply two GGUF models. |

> Build from source using empty virtual disks. No ISO, hardware installer, prebuilt disk or model weights are included. All four guides cover the same program. The 0.2 guest UI is in Traditional Chinese.

## System architecture

| Component | Implementation and boundaries |
| --- | --- |
| [Build and boot](tools/vm.py) | QEMU loads the Linux kernel and initramfs. The host assembles the image and starts the VM. Local inference and candidate tests run in the guest. |
| [Desktop and services](guest/) | Python and Cairo render to the Linux framebuffer. Each revision retains the user-space startup sequence, desktop and services. |
| [Local inference](system/local.py) | llama.cpp loads Qwen3 and Qwen2.5-Coder sequentially. Qwen3 selects a supported task or declines it. The coder receives the selected specification and generates a Python function. |
| [Maintenance](system/manager.py) | The manager handles drafts, checks and trials. The [launcher](system/drop.py) drops privileges to UID 1000 and applies resource limits. Candidates run in separate PID and network namespaces. |
| [Revisions](system/revisions.py) | Each version records the upstream base and the local tree. Installation checks the draft parent and the identity of the version that passed the trial. |

Local generates the function body in `panel.py`. Seed connects it to the display field. The kernel, drivers, authentication, maintenance and recovery components are outside the editable tree and require separate builds.

## Research roadmap

- **Broader changes.** Extend generation from one function to planning, implementing and regression-testing changes across files.
- **Local and cloud collaboration.** Carry the same project, changes and test results across both environments while preserving offline progress.
- **Personal branches.** Build on three-way merging to maintain local features across upstream releases.

## Build and run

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

**Core workflow.** Press F4 to open maintenance (系統維護), then F7 for the bundled patch. Review the diff with the arrow keys. F8 starts a trial. F9 backs up the previous version and installs the change. Esc → F1 returns to the current desktop. F10 powers off.

## Local inference setup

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

Choose a fresh `MODEL_IMAGE` path to change models. F4 → Tab selects a preset. F7 submits it in Traditional Chinese. F6 supports typed English. Inference uses three CPU threads and a 2,048-token context.

## Technical validation

The [function checks](system/assertions.py) run five cases per task and allow one regeneration after a failed check. Both tasks use the same display field. Applying a second task replaces the first.

| Command | Behavior under test | Input and expected output |
| --- | --- | --- |
| `bash tools/seed.sh test local` | Cumulative uptime beyond 24 hours | 90,061 seconds → `25:01:01` |
| `bash tools/seed.sh test local --ram-test` | Available memory in GiB with two decimal places | 1,536 MiB → `1.50 GiB` |

The [VM tests](tools/vm.py) use QEMU Monitor Protocol (QMP) to exercise trial, installation, reboot and rollback. The 11 [partition](tests/partitions.py) and [workflow](tests/workflow.py) tests cover recovery from corruption, merge conflicts, revision identity and simulated login. The classifier can select the wrong task. Review the diff before installation.

## Recovery and updates

Under F4, D reopens the latest draft. A new draft replaces it. B restores the backup and R resets the desktop to factory settings. Confirm either with Enter. Account data persists. [SYSTEM, BACKUP and FACTORY](system/disk.py) are three 8 MiB partitions on one virtual disk. Keep separate backups. The kernel, drivers and recovery environment must be rebuilt separately.

From clean sources, a maintainer can run `bash tools/seed.sh release core --sequence 2`. Verify the digest through a trusted independent channel. Boot with `bash tools/seed.sh run core --update /path/to/update-2.json SHA256` and press U. Seed compares the previous base, your edits and the new release. Overlapping edits stop the merge. Updates require the same edition, compatible format and a higher sequence. Installation is manual.

## Optional Codex integration

Set CODEX_BIN to an absolute path to a Linux x86-64 static executable before building core or studio. Use `bash tools/seed.sh run core --online`, then F4 → F5 for [device login](https://developers.openai.com/codex/auth/). F6 and Enter submit your request **and the editable source tree** via [Codex exec](https://developers.openai.com/codex/noninteractive/) using subscription quota. Credentials stay on an unencrypted virtual disk. Do not distribute it. Version 0.2 used Codex 0.179.0 for offline checks. Live authentication and paid requests were not tested. Guest isolation cannot guarantee that generated code is safe.

Seed is an independent project, unaffiliated with OpenAI. The MIT license covers the original source here. Check third-party licenses separately before distributing any images.
