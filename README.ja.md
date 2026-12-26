# IRUYO Seed 0.2

[繁體中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**デスクトップの変更を、保存する前に試せます。** IRUYO Seed は QEMU で起動する小さな Linux デスクトップです。変更箇所を確認し、実際に操作してから採用を決められます。

[JC.IRUYO](https://iruyo.jc-factory.net/ja/) · [MIT](LICENSE) · [問題を報告](https://github.com/baphont/iruyo-seed/issues)

> x86-64 Linux 向けのソースコードです。ISO、実機用インストーラー、仮想ディスク、モデルは付属しません。空の仮想ディスクから始めてください。0.2 の画面はホストの言語にかかわらず繁体字中国語です。

## 初めて使うとき

1. 下の手順で **core** をビルドします。ログインもモデルも不要です。F4 で「系統維護」を開き、F7 で同梱のダッシュボードの例を読み込みます。この操作で AI は呼び出されません。
2. 左右キーで差分を確認し、F8 で試します。F9 でバックアップを作って適用します。元の画面に戻るには Esc → F1、終了は F10 です。
3. **studio** はダッシュボードを搭載済みです。F3 で診断画面を開きます。**local** は仮想ネットワークカードを持たず、2 つのモデルをオフラインで使います。各版のディスクは独立しています。

## ビルド

Ubuntu 24.04 x86-64 · Python 3.12 · Linux 6.8 generic · KVM · QEMU · OVMF

`git python3-cairo fonts-noto-cjk busybox-static cpio gzip zstd xz-utils e2fsprogs util-linux ca-certificates qemu-system-x86 qemu-system-gui`

一般ユーザーで実行します。パスは手元の環境に合わせて変更してください。統合版 OVMF、読み取り可能なカーネルと同じ版のモジュールを用意します。カーネルには virtio-blk、ext4、initramfs、フレームバッファー、名前空間のサポートが必要です。仮想 CPU は 4 コア、メモリーは 8 GiB。保存用ディスクの論理容量は 20 GiB です。スパースファイル対応のストレージを推奨します。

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

テストでは毎回 512 MiB の一時データディスクを使います。画像とログは SEED_RUNTIME 内の check-* に保存されます。run は変更を保持します。同じ版を同時に複数起動しないでください。

## オフラインモデル

上記の環境変数を引き継ぎます。Linux CPU 版 llama.cpp の llama-completion と tools/vm.py に記載のライブラリが必要です。検証時は libllama.so.0.0.8500 を使用しました。読み取り専用モデルディスクを作る前に、両方のハッシュを照合してください。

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

モデルを替えるときは MODEL_IMAGE に新しいパスを指定します。F4 → Tab で稼働時間の表示と空きメモリーの単位変換を切り替え、F7 で実行します。F6 は英語入力用です。会話モデルが依頼を分類し、対象外なら停止します。コードモデルは panel.py の関数を補完します。表示欄は 1 つで、各タスクを 5 ケースで検査し、書き直しは最大 1 回です。必ず差分を確認してください。モデルはゲスト内で順番に読み込み、CPU 3 スレッド、コンテキスト長 2,048 トークンで実行します。

## 復元と更新

F4 → D で最新の下書きを開きます。新しい下書きは前のものを置き換えます。B はバックアップに戻す操作、R は出荷時のデスクトップに戻す操作です。Enter で確定します。アカウント情報は残ります。SYSTEM、BACKUP、FACTORY は各 8 MiB で同じ仮想ディスク上にあります。別の場所にもバックアップを用意してください。カーネル、ドライバー、復旧環境は別途ビルドします。

配布側は未変更のソースで `bash tools/seed.sh release core --sequence 2` を実行します。利用側は別の信頼できる経路で SHA-256 を確認し、`bash tools/seed.sh run core --update /path/to/update-2.json SHA256` で起動して U を押します。旧版、個人の変更、新版の 3 つを比較し、競合時は停止します。同じエディション、互換形式、より大きな連番が必要です。適用は手動です。

## Codex 連携（任意）

core または studio のビルド前に CODEX_BIN に静的リンク版 Linux x86-64 実行ファイルの絶対パスを指定します。`bash tools/seed.sh run core --online` で起動し、F4 → F5 で[デバイス認証](https://developers.openai.com/codex/auth/)を開始します。F6 で入力して Enter を押すと、[Codex exec](https://developers.openai.com/codex/noninteractive/) が**依頼と編集対象のソース一式**を送信し、契約の利用枠を消費します。認証情報を含むディスクは暗号化されていません。共有しないでください。Codex 0.179.0 でオフライン検証のみ実施しました。実アカウントでの認証と生成は未検証です。隔離しても生成コードの安全性は保証できません。

OpenAI とは独立したプロジェクトです。MIT ライセンスは本リポジトリの独自コードに適用されます。イメージを配布する際は依存ソフトのライセンスも確認してください。
