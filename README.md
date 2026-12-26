# IRUYO Seed 0.2

[繁體中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**一個可以試改、試跑、再還原的 Linux 桌面。** 在 QEMU 裡開機，按 F4 進入系統維護，就能先看程式差異和修改後的桌面，再決定是否套用。這是 JC.IRUYO 的獨立開源實驗，和 OpenAI 沒有隸屬關係。

[JC.IRUYO](https://iruyo.jc-factory.net/) · [MIT License](LICENSE) · [回報問題](https://github.com/baphont/iruyo-seed/issues)

> **先看這裡**　此儲存庫提供原始碼，沒有 ISO、Windows 安裝檔、模型權重或預建磁碟。需在 x86-64 Linux 環境自行建置。請先用空白虛擬磁碟試用，避免放入個人帳號或重要檔案。

四語說明適用同一套程式。0.2 桌面和維護選單使用繁體中文，不會隨主機語系切換。

## 第一次試用

1. 依下方建置步驟啟動 core，不用登入或下載模型。
2. 按 **F4 → F7**，查看預製範例如何把陽春桌面改成資源總覽。這一步沒有呼叫 AI。
3. **F8** 試跑。想保留修改就按 **F9**，想回原版就按 **Esc → F1**。按 **F10** 關機。
4. 想看模型在斷網環境修改程式，再建立 local。現階段只支援開機時間和記憶體換算兩種任務。

## 選擇版本

| 分支 | 用途 | 模型與連線 |
| --- | --- | --- |
| core | 陽春桌面，F7 套用預製資源面板範例 | 預設離線，可另裝 Codex 並手動連網 |
| studio | 預裝資源總覽與 F3 診斷頁 | 同 core，已套用範例，不必再按 F7 |
| local | F7 將繁中任務交給兩個本機模型，Tab 切換需求 | 強制無網卡，使用不含 Codex 的獨立啟動環境 |

## 從乾淨目錄建立

參照環境為 Ubuntu 24.04 x86-64、Python 3.12、QEMU、KVM、OVMF、Linux 6.8 generic。準備 python3-cairo、fonts-noto-cjk、busybox-static、cpio、gzip、zstd、xz-utils、e2fsprogs、util-linux、ca-certificates 與 qemu-system-x86、qemu-system-gui 與 git。執行前請依實際檔案位置調整下方路徑。需要可讀取的核心、同版模組、傳統 OVMF 合併韌體，核心需內建 virtio-blk、ext4、initramfs、framebuffer 和 namespace 支援。使用一般使用者執行。VM 分配 4 vCPU、8 GiB RAM。正式試用的資料碟邏輯容量 20 GiB，建議放在支援稀疏檔案的本機路徑。

```bash
git clone https://github.com/baphont/iruyo-seed.git
cd iruyo-seed
export SEED_RUNTIME="$HOME/.local/share/iruyo-seed02"
export SEED_BIOS=/path/to/OVMF.fd
export KERNEL=/path/to/readable/vmlinuz
export MODDIR=/lib/modules/6.8.0-155-generic
export BUSYBOX=/usr/bin/busybox
export FONT=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc
# 選配，需可執行的 Linux x86_64 靜態檔。省略則無法登入。
# export CODEX_BIN=/absolute/path/to/codex
bash tools/runtime.sh "$SEED_RUNTIME"
python3 -IB tests/partitions.py
python3 -IB tests/workflow.py
bash tools/seed.sh test core
bash tools/seed.sh test studio
bash tools/seed.sh run core
```

test 每次建新的暫存磁碟，使用 512 MiB 測試資料碟，自動關機後將圖像和文字紀錄放在 SEED_RUNTIME 的 check-* 子目錄。run 使用各自持久碟，同分支勿同時開啟。複製本目錄不會帶走個人設定或已安裝的變更。建置用的外部二進位、韌體和模型需自行準備。

## 雙模型版

使用 llama.cpp Linux CPU 版（測試庫 libllama.so.0.0.8500），需要 llama-completion 與 tools/vm.py 所列的 GGML 動態庫。模型唯讀掛載，先載入聊天模型分類，再釋放並載入程式模型。每次使用 3 個推理執行緒，2048 token 上下文，全程在客體執行。

- [Qwen3 1.7B Q4_K_M](https://huggingface.co/ggml-org/Qwen3-1.7B-GGUF) 的 SHA-256 為 d2387ca2dbfee2ffabce7120d3770dadca0b293052bc2f0e138fdc940d9bc7b5。
- [Qwen2.5-Coder 1.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/tree/main) 的 SHA-256 為 cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046。

```bash
export CHAT_MODEL=/path/to/Qwen3-1.7B-Q4_K_M.gguf
export CODE_MODEL=/path/to/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf
export LLAMA_DIR=/path/to/llama
sha256sum "$CHAT_MODEL" "$CODE_MODEL"
CODEX_BIN='' bash tools/runtime.sh "$SEED_RUNTIME/offline"
# 確認上方雜湊與兩個模型相符後再執行下一行
bash tools/seed.sh models
bash tools/seed.sh test local
bash tools/seed.sh test local --ram-test
bash tools/seed.sh run local
```

核對雜湊後再建模型碟。models 不覆寫現有映像。更換模型可指定另一個 MODEL_IMAGE 絕對路徑。聊天模型只能選擇時間、記憶體或拒絕，框架將選中的規格交給程式模型。模型寫 panel.py 函式內容，框架整理縮排和主視窗接線。兩項功能共用一個欄位，後套用的取代前一個。每項以五個案例驗收，測試失敗最多補寫一次。F6 可輸入英文，尚未整合注音。F7 內建繁中任務，不需鍵入指令。分類可能有誤，請檢閱差異。

## 維護與還原

F4 進維護區，D 檢閱保留的草稿，左右翻頁，F8 試跑，Esc 離開試跑，F9 確認套用，F1 回桌面，F10 關機。建立新草稿會取代舊草稿。B 回復備份、R 重置系統，兩者都需 Enter 確認，保留帳號資料。GPT 的 SYSTEM、BACKUP、FACTORY 各 8 MiB，儲存可編輯的啟動流程、主視窗、服務、檢查程式及其上游基底。更新先備份，寫入後讀回。出廠區限制寫入，仍與另兩區共用同一個映像，無法防止整顆碟遺失。核心、驅動、登入、維護與救援環境在外部 initramfs 或核心映像，須另行重建。此版本無實機安裝程式。

### 個人化更新

用維護者乾淨的來源執行 `bash tools/seed.sh release core --sequence 2` 產生該分支 JSON。使用者從可信的獨立管道核對 SHA-256，在啟動時以 `bash tools/seed.sh run core --update /path/to/update-2.json SHA256` 掛入，按 U 比對原始基底、現行個人版、上游新版。版本號須遞增，分支與格式須符合。獨立修改可以合併，重疊修改會顯示衝突檔名並停下。沒有自動安裝。雜湊用於檢查檔案一致性，來源身份仍需另行確認。不要直接以 git pull 取代執行中的維護程式。

### 選用帳號

手動以 `bash tools/seed.sh run core --online` 開啟網路。F4 → F5 使用 [裝置登入](https://developers.openai.com/codex/auth/)，QR 只有驗證網址。Codex 0.179.0 透過 [app-server](https://developers.openai.com/codex/app-server/) 處理登入。F6 輸入需求再按 Enter 才會送出需求與完整可編輯來源，使用 [Codex exec](https://developers.openai.com/codex/noninteractive/) 及訂閱額度。沒有 API Key 輸入。帳號保存在未加密的本機資料碟，勿分享。開發程式以另一使用者在無網路命名空間試跑，測試不能保證任意模型程式安全。實際登入和訂閱回合仍待另行驗證。

## 授權和範圍

僅本目錄自製程式使用隨附 MIT 授權。此專案獨立製作，沒有 OpenAI 官方背書。未附 Linux、BusyBox、Python、Cairo、Noto 字型、QEMU、OVMF、Codex、llama.cpp、模型權重或任何執行映像。若日後分送編譯映像，須另行核對各版本授權、著作權聲明和對應原始碼義務。勿加入密鑰、個人磁碟、日誌或含帳號的截圖。
