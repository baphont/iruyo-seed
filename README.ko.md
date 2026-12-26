# IRUYO Seed 0.2

[繁體中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**데스크톱을 바꾸기 전에 직접 시험해 보세요.** IRUYO Seed는 QEMU에서 부팅하는 작은 Linux 데스크톱입니다. 수정 내용을 비교하고 새 화면을 사용해 본 뒤 적용할 수 있습니다.

[JC.IRUYO](https://iruyo.jc-factory.net/ko/) · [MIT](LICENSE) · [문제 신고](https://github.com/baphont/iruyo-seed/issues)

> x86-64 Linux에서 직접 빌드하는 소스 코드입니다. ISO, 실기기용 설치 프로그램, 가상 디스크, 모델은 제공하지 않습니다. 빈 가상 디스크로 시작하세요. 0.2의 화면은 호스트 언어와 관계없이 중국어 번체로 표시됩니다.

## 처음 사용하기

1. 아래 절차에 따라 **core**를 빌드합니다. 로그인이나 모델은 필요 없습니다. F4로 ‘系統維護’를 열고 F7을 누르면 내장된 대시보드 예제를 불러옵니다. 이 과정에서는 AI를 호출하지 않습니다.
2. 좌우 화살표로 변경 사항을 확인하고 F8로 시험합니다. F9를 누르면 이전 버전을 백업하고 변경을 적용합니다. Esc → F1은 기존 화면으로 돌아가고 F10은 시스템을 종료합니다.
3. **studio**에는 대시보드가 이미 설치되어 있습니다. F3으로 진단 화면을 엽니다. **local**은 가상 네트워크 카드 없이 모델 두 개를 오프라인으로 실행합니다. 각 버전은 별도 디스크를 사용합니다.

## 빌드

Ubuntu 24.04 x86-64 · Python 3.12 · Linux 6.8 generic · KVM · QEMU · OVMF

`git python3-cairo fonts-noto-cjk busybox-static cpio gzip zstd xz-utils e2fsprogs util-linux ca-certificates qemu-system-x86 qemu-system-gui`

일반 사용자로 실행합니다. 아래 경로는 실제 파일에 맞게 바꾸세요. 통합 OVMF 이미지, 읽기 가능한 커널과 같은 버전의 모듈이 필요합니다. 커널에는 virtio-blk, ext4, initramfs, 프레임버퍼와 네임스페이스 지원이 내장되어 있어야 합니다. 가상 CPU 4개와 메모리 8 GiB를 할당합니다. 저장용 가상 디스크의 논리 용량은 20 GiB입니다. 희소 파일을 지원하는 저장소를 권장합니다.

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

테스트할 때마다 512 MiB 임시 데이터 디스크를 만듭니다. 화면과 로그는 SEED_RUNTIME의 check-* 폴더에 저장됩니다. run 모드는 변경을 유지합니다. 같은 버전을 동시에 여러 번 실행하지 마세요.

## 오프라인 모델

위 환경 변수를 유지합니다. Linux CPU용 llama.cpp의 llama-completion과 tools/vm.py에 나열된 라이브러리가 필요합니다. 테스트에는 libllama.so.0.0.8500을 사용했습니다. 읽기 전용 모델 디스크를 만들기 전에 두 해시를 확인하세요.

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

모델을 바꾸려면 MODEL_IMAGE에 새 경로를 지정하세요. F4 → Tab으로 가동 시간 표시와 사용 가능한 메모리 단위 변환 중 하나를 선택하고 F7로 실행합니다. F6은 영어 입력을 지원합니다. 대화 모델은 작업을 분류하고 지원 범위를 벗어나면 중단합니다. 코딩 모델은 panel.py의 함수를 작성합니다. 두 작업은 같은 표시 영역을 사용합니다. 작업마다 다섯 가지 사례로 검증하며 재작성은 한 번까지 허용합니다. 결과를 적용하기 전에 변경 내용을 확인하세요. 모델은 가상 머신에서 순차적으로 로드하며 CPU 스레드 3개와 2,048토큰 문맥을 사용합니다.

## 복구 및 업데이트

F4 → D로 최근 초안을 엽니다. 새 초안은 기존 초안을 대체합니다. B는 백업 복원, R은 데스크톱 초기화입니다. Enter로 확정하며 계정 정보는 유지합니다. SYSTEM, BACKUP, FACTORY는 같은 가상 디스크에 있는 각각 8 MiB 크기의 파티션입니다. 다른 위치에도 백업을 보관하세요. 커널, 드라이버 및 복구 환경은 별도로 빌드합니다.

배포자는 수정하지 않은 소스에서 `bash tools/seed.sh release core --sequence 2`를 실행합니다. 사용자는 신뢰할 수 있는 별도 경로로 SHA-256을 확인한 뒤 `bash tools/seed.sh run core --update /path/to/update-2.json SHA256`으로 부팅하고 U를 누릅니다. 이전 원본, 개인 수정본, 새 원본을 비교하여 충돌하면 중단합니다. 같은 에디션과 호환 형식, 더 높은 순번이 필요합니다. 적용은 수동입니다.

## Codex 연동 선택 사항

core 또는 studio 빌드 전에 CODEX_BIN을 Linux x86-64 정적 실행 파일의 절대 경로로 설정하세요. `bash tools/seed.sh run core --online`으로 시작한 뒤 F4 → F5로 [기기 로그인](https://developers.openai.com/codex/auth/)을 진행합니다. F6으로 요청을 입력하고 Enter를 누르면 [Codex exec](https://developers.openai.com/codex/noninteractive/)가 **요청과 편집 가능한 전체 소스 코드**를 전송하고 구독 사용량을 차감합니다. 인증 정보가 있는 디스크는 암호화되지 않으므로 공유하지 마세요. Codex 0.179.0으로 오프라인 검증만 진행했습니다. 실제 로그인과 구독을 통한 생성은 검증하지 않았습니다. 격리 환경에서도 생성된 코드의 안전을 보장할 수 없습니다.

OpenAI와 독립된 프로젝트입니다. MIT 라이선스는 이 저장소에서 자체 작성한 코드에 적용됩니다. 이미지를 배포하기 전에 타사 라이선스도 확인하세요.
