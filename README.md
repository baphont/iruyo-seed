# IRUYO Seed 0.2

[繁體中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**以人工智慧為核心，探索作業系統自主開發與演化的可能性。**

IRUYO Seed 是一套以 Linux 為基礎的開源實驗性作業系統。Seed 將模型推論、可編輯的系統原始碼、隔離測試環境及版本管理整合在同一台虛擬機內。開發者可以在運作中的系統內，檢查 AI 產生的修改、試跑候選版本，並決定是否部署。

我們的目標是讓使用者以自然語言描述需求，由系統規劃實作、撰寫程式、驗證結果並持續維護個人化版本。

[JC.IRUYO](https://iruyo.jc-factory.net/) · [MIT License](LICENSE) · [回報問題](https://github.com/baphont/iruyo-seed/issues)

## 開發狀態

**0.2 · 開發預覽版 · x86-64 Linux / QEMU**　目前 Local 版已驗證兩項桌面顯示任務，涵蓋離線推論、程式碼生成、隔離測試、版本切換與備份還原。完整作業系統的自主開發仍在研究階段。

| 版本 | 用途 | 執行條件 |
| --- | --- | --- |
| `core` | 最小桌面與維護環境，內附資源總覽的跨檔案修改範例 | 預設離線，範例不呼叫模型 |
| `studio` | 預裝資源總覽與 F3 診斷介面 | 與 Core 共用建置流程，磁碟獨立 |
| `local` | 本機模型協作，生成並驗證桌面程式 | 無虛擬網卡，需另備兩個 GGUF 模型，免登入 |

> 此版本提供原始碼，需自行建置。未附 ISO、實機安裝程式、預建磁碟或模型權重。建議使用空白測試碟。四語文件對應同一份程式，0.2 的系統介面固定使用繁體中文。

## 系統架構

| 元件 | 實作與權限邊界 |
| --- | --- |
| [開機與建置](tools/vm.py) | QEMU 載入 Linux 核心與 initramfs。主機負責組裝映像與啟動虛擬機，本機推論與候選程式測試均在客體中執行。 |
| [桌面與服務](guest/) | Python 與 Cairo 透過 Linux framebuffer 繪製桌面。使用者空間的啟動流程、主視窗與系統服務隨版本保存。 |
| [本機推論](system/local.py) | llama.cpp 依序載入 Qwen3 與 Qwen2.5-Coder。前者將需求分類或拒絕，後者依選定的規格產生 Python 函式。 |
| [維護與隔離](system/manager.py) | 維護程序管理草稿、測試及試跑。候選程式在獨立的 PID 與網路命名空間內執行，[降權程序](system/drop.py) 切換至 UID 1000 並限制資源。 |
| [版本管理](system/revisions.py) | 每版同時保存上游基底與個人修改。提交前核對草稿的基底以及試跑版本的識別值，避免套用過期草稿。 |

Local 的模型只負責產生 `panel.py` 中的函式內容，框架負責連接桌面欄位。Linux 核心、驅動、登入服務、維護及救援環境位於可編輯範圍之外，更新時須另行建置。

## 開發路線

- **擴大修改範圍**　從單一函式延伸至跨檔案的任務規劃、實作與回歸測試。
- **本機與雲端協作**　讓兩端接續同一份專案、修改紀錄與測試結果，斷網時保留工作進度。
- **個人化分支**　在現有三方合併機制上，研究如何長期維護個人功能與上游更新。

## 建置與啟動

參考環境為 Ubuntu 24.04 x86-64、Python 3.12、Linux 6.8 generic、QEMU、KVM 與 OVMF。虛擬機配置 4 vCPU、8 GiB RAM，持久化資料碟的邏輯容量為 20 GiB。建議使用支援稀疏檔案的本機儲存空間。

相依套件包括 `git python3-cairo fonts-noto-cjk busybox-static cpio gzip zstd xz-utils e2fsprogs util-linux ca-certificates qemu-system-x86 qemu-system-gui`。以一般使用者執行，依實際路徑指定合併版 OVMF 韌體、可讀取的核心與同版本模組。核心需內建 virtio-blk、ext4、initramfs、framebuffer 及命名空間支援。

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

`test` 每次建立新的暫存磁碟，使用 512 MiB 測試資料碟，自動關機後將圖像和文字紀錄放在 SEED_RUNTIME 的 check-* 子目錄。`run` 會保留變更，同一版本請勿重複啟動。複製本目錄不會帶走個人設定或已安裝的變更。建置用的外部二進位、韌體和模型需自行準備。

**Core 操作流程**　F4 進入維護區，F7 載入預製範例，左右鍵檢閱差異。F8 試跑，F9 備份後套用，Esc → F1 回到現版。F10 關機。

## 本機模型配置

使用 llama.cpp Linux CPU 版（測試庫 libllama.so.0.0.8500），需要 llama-completion 與 tools/vm.py 所列的 GGML 動態庫。模型唯讀掛載，先載入聊天模型分類，再釋放並載入程式模型。每次使用 3 個推論執行緒，內容長度上限為 2,048 tokens，全程在客體執行。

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

換用其他模型時，請指定新的 `MODEL_IMAGE` 絕對路徑。`models` 不會覆寫現有映像。F4 → Tab 選擇任務，F7 執行繁中預設需求。F6 支援以英文輸入，尚未整合注音。

## 技術驗證

[函式驗證程式](system/assertions.py) 對每項任務執行五個測試案例。若函式未通過測試，系統最多會要求模型重寫一次。兩項任務共用一個顯示欄位，後套用的版本會取代前一項。

| 測試指令 | 驗證目標 | 輸入與預期結果 |
| --- | --- | --- |
| `bash tools/seed.sh test local` | 累計運行時數超過 24 小時仍正確顯示 | 90,061 秒 → `25:01:01` |
| `bash tools/seed.sh test local --ram-test` | 將可用記憶體換算為 GiB，保留兩位小數 | 1,536 MiB → `1.50 GiB` |

[整機測試](tools/vm.py) 透過 QEMU Monitor Protocol（QMP）模擬按鍵，檢查試跑、套用、重開與備份還原。[分割區測試](tests/partitions.py) 與[工作流程測試](tests/workflow.py) 共 11 項，涵蓋損毀復原、更新衝突、版本識別及模擬登入。模型分類仍可能出錯，套用前應檢閱差異。

## 維護與還原

按 F4 進入維護區，D 檢閱保留的草稿，左右翻頁，F8 試跑，Esc 離開試跑，F9 確認套用，F1 回桌面，F10 關機。建立新草稿會取代舊草稿。B 回復備份、R 重置系統，兩者都需 Enter 確認，保留帳號資料。[GPT 分割區](system/disk.py) 中的 SYSTEM、BACKUP、FACTORY 各 8 MiB，儲存可編輯的啟動流程、主視窗、服務、檢查程式及其上游基底。更新先備份，寫入後讀回。出廠區限制寫入，仍與另兩區共用同一個映像，無法防止整顆碟遺失。核心、驅動、登入、維護與救援環境在外部 initramfs 或核心映像，須另行重建。此版本無實機安裝程式。

### 上游更新與三方合併

維護者在未修改的上游原始碼目錄執行 `bash tools/seed.sh release core --sequence 2` 產生該分支 JSON。使用者從可信的獨立管道核對 SHA-256，在啟動時以 `bash tools/seed.sh run core --update /path/to/update-2.json SHA256` 掛入，按 U 比對原始基底、現行個人版、上游新版。版本號須遞增，分支與格式須符合。獨立修改可以合併，重疊修改會顯示衝突檔名並停下。沒有自動安裝。雜湊用於檢查檔案一致性，來源身份仍需另行確認。不要直接以 git pull 取代執行中的維護程式。

## Codex 整合（選用）

建置 Core 或 Studio 之前，先將 `CODEX_BIN` 設為 Linux x86-64 靜態執行檔的絕對路徑。以 `bash tools/seed.sh run core --online` 開啟網路。F4 → F5 使用 [裝置登入](https://developers.openai.com/codex/auth/)，QR 只有驗證網址。Codex 0.179.0 透過 [app-server](https://developers.openai.com/codex/app-server/) 處理登入。F6 輸入需求再按 Enter 才會送出需求與完整可編輯來源，使用 [Codex exec](https://developers.openai.com/codex/noninteractive/) 及訂閱額度。沒有 API Key 輸入。登入資料保存在未加密的本機資料碟，請勿分享這顆磁碟。候選程式會在獨立的網路命名空間內以另一個 UID 執行。這些隔離措施仍無法保證模型產生的任意程式都安全。實際登入和訂閱回合仍待另行驗證。

## 授權和範圍

僅本目錄自製程式使用隨附 MIT 授權。此專案獨立製作，沒有 OpenAI 官方背書。未附 Linux、BusyBox、Python、Cairo、Noto 字型、QEMU、OVMF、Codex、llama.cpp、模型權重或任何執行映像。若日後分送編譯映像，須另行核對各版本授權、著作權聲明和對應原始碼義務。勿加入密鑰、個人磁碟、日誌或含帳號的截圖。
