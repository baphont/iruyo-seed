# IRUYO Seed 0.2

[繁體中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**AI を中核に、OS が自らの開発と進化にどこまで関われるかを探ります。**

IRUYO Seed は Linux を基盤とした実験的なオープンソース OS です。モデルの推論、システムのソースコード編集、隔離テスト、バージョン管理を 1 台の仮想マシンに統合しています。開発者は稼働中の OS で生成されたコードを確認し、変更後のデスクトップを試してから適用を決められます。

目標は、ユーザーが自然言語で伝えた要望をもとに、OS が変更の計画、実装、検証を行い、個人向けのブランチを継続的に保守できるようにすることです。

[JC.IRUYO](https://iruyo.jc-factory.net/ja/) · [MIT](LICENSE) · [問題を報告](https://github.com/baphont/iruyo-seed/issues)

## 開発状況

**0.2 · 開発者向けプレビュー · x86-64 Linux / QEMU**　Local 版ではデスクトップ表示に関する 2 つのタスクで、オフライン推論、コード生成、隔離テスト、適用、復元を検証しました。OS 全体の自律的な開発と保守は研究段階です。

| エディション | 用途 | 実行条件 |
| --- | --- | --- |
| `core` | 最小構成のデスクトップと複数ファイルを変更するダッシュボードの例 | 標準ではオフライン。例の実行にモデルは不要 |
| `studio` | リソースの一覧と F3 診断画面 | Core と同じビルド手順でディスクは独立 |
| `local` | ローカルモデルによるコード生成と検証 | 仮想 NIC なし、ログイン不要。GGUF モデルを 2 つ用意 |

> 空の仮想ディスクを使用し、ソースからビルドしてください。ISO、実機用インストーラー、構築済みディスク、モデルの重みは付属しません。4 言語の文書は同じプログラムを対象としています。0.2 の画面は繁体字中国語です。

## システム構成

| コンポーネント | 実装と権限の範囲 |
| --- | --- |
| [ビルドと起動](tools/vm.py) | ホストがイメージを構築し、QEMU が Linux カーネルと initramfs を読み込みます。ローカル推論と変更版のテストはゲスト内で実行します。 |
| [デスクトップとサービス](guest/) | Python と Cairo で Linux フレームバッファーに描画します。ユーザー空間の起動処理、メイン画面、サービスを版ごとに保存します。 |
| [ローカル推論](system/local.py) | llama.cpp が Qwen3 と Qwen2.5-Coder を順次読み込みます。前者が対象タスクを選ぶか、対象外と判定します。後者は選択された仕様に従って Python 関数を生成します。 |
| [保守と隔離](system/manager.py) | 保守プロセスが下書き、検証、試用を管理します。候補版は独立した PID・ネットワーク名前空間で実行します。[起動処理](system/drop.py)で UID 1000 に権限を落とし、リソースを制限します。 |
| [バージョン管理](system/revisions.py) | 上流の基点と個人の変更を版ごとに保存します。適用時には下書きの親と試用した版の識別値を照合します。 |

Local 版の生成対象は `panel.py` の関数本体です。表示欄への接続は Seed が行います。カーネル、ドライバー、認証、保守、復旧環境は編集対象外で、別途ビルドが必要です。

## 開発ロードマップ

- **変更範囲の拡張**　単一の関数から、複数ファイルにまたがる変更の計画、実装、回帰テストへと対象を広げます。
- **ローカルとクラウドの連携**　プロジェクト、差分、検証結果を引き継ぎ、オフラインで進めた作業を保持できる仕組みを研究します。
- **個人向けブランチの保守**　現在の 3 方向マージを基に、上流の更新と独自機能を長期的に両立させる方法を検討します。

## ビルドと起動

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

**Core の操作**　F4 で「系統維護」を開き、F7 で付属の変更例を読み込みます。左右キーで差分を確認し、F8 で試用します。F9 でバックアップを作成して適用します。Esc → F1 で現行版に戻り、F10 で終了します。

## ローカル推論の設定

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

モデルの変更時は `MODEL_IMAGE` に新しいパスを指定します。F4 → Tab でタスクを選択し、F7 で繁体字中国語の定型依頼を実行します。F6 は英語入力に対応します。推論には CPU 3 スレッドと 2,048 トークンのコンテキストを使用します。

## 技術検証

[関数の検証](system/assertions.py)ではタスクごとに 5 ケースを実行します。失敗した場合は 1 回だけ再生成できます。2 つのタスクは同じ表示欄を使うため、後から適用した変更が前のものを置き換えます。

| コマンド | 検証項目 | 入力と期待値 |
| --- | --- | --- |
| `bash tools/seed.sh test local` | 24 時間を超える累積稼働時間 | 90,061 秒 → `25:01:01` |
| `bash tools/seed.sh test local --ram-test` | 空きメモリーを GiB に換算し、小数第 2 位まで表示 | 1,536 MiB → `1.50 GiB` |

[仮想マシンのテスト](tools/vm.py)は QEMU Monitor Protocol（QMP）で試用、適用、再起動、復元を検証します。[パーティション](tests/partitions.py)と[ワークフロー](tests/workflow.py)の計 11 項目で破損時の復旧、競合、版の識別、模擬ログインなどを確認します。分類を誤る場合があるため、適用前に差分を確認してください。

## 復元と更新

F4 → D で最新の下書きを開きます。新しい下書きは前のものを置き換えます。B はバックアップに戻す操作、R は出荷時のデスクトップに戻す操作です。Enter で確定します。アカウント情報は残ります。[SYSTEM、BACKUP、FACTORY](system/disk.py) は各 8 MiB で同じ仮想ディスク上にあります。別の場所にもバックアップを用意してください。カーネル、ドライバー、復旧環境は別途ビルドします。

配布側は未変更のソースで `bash tools/seed.sh release core --sequence 2` を実行します。利用側は別の信頼できる経路で SHA-256 を確認し、`bash tools/seed.sh run core --update /path/to/update-2.json SHA256` で起動して U を押します。旧版、個人の変更、新版の 3 つを比較し、競合時は停止します。同じエディション、互換形式、より大きな連番が必要です。適用は手動です。

## Codex 連携（任意）

core または studio のビルド前に CODEX_BIN に静的リンク版 Linux x86-64 実行ファイルの絶対パスを指定します。`bash tools/seed.sh run core --online` で起動し、F4 → F5 で[デバイス認証](https://developers.openai.com/codex/auth/)を開始します。F6 で入力して Enter を押すと、[Codex exec](https://developers.openai.com/codex/noninteractive/) が**依頼と編集対象のソース一式**を送信し、契約の利用枠を消費します。認証情報を含むディスクは暗号化されていません。共有しないでください。Codex 0.179.0 でオフライン検証のみ実施しました。実アカウントでの認証と生成は未検証です。隔離しても生成コードの安全性は保証できません。

OpenAI とは独立したプロジェクトです。MIT ライセンスは本リポジトリの独自コードに適用されます。イメージを配布する際は依存ソフトのライセンスも確認してください。
