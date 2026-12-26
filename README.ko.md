# IRUYO Seed 0.2

[繁體中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

**AI를 중심으로 운영체제가 스스로 다음 버전을 개발하고 발전할 수 있는 가능성을 연구합니다.**

IRUYO Seed는 Linux 기반의 실험적인 오픈 소스 운영체제입니다. 하나의 가상 머신에서 모델 추론, 시스템 소스 코드 편집, 격리 테스트와 버전 관리를 수행합니다. 개발자는 현재 사용 중인 시스템에서 생성된 코드를 검토하고 변경된 데스크톱을 시험한 뒤 적용 여부를 결정할 수 있습니다.

사용자가 자연어로 요구 사항을 전달하면 운영체제가 변경 계획을 세우고 코드를 작성해 결과를 검증하며 개인별 브랜치를 지속적으로 관리하는 것이 목표입니다.

[JC.IRUYO](https://iruyo.jc-factory.net/ko/) · [MIT](LICENSE) · [문제 신고](https://github.com/baphont/iruyo-seed/issues)

## 개발 현황

**0.2 · 개발자 프리뷰 · x86-64 Linux / QEMU**　Local 버전에서 데스크톱 표시와 관련된 두 가지 작업으로 오프라인 추론, 코드 생성, 격리 테스트, 적용과 복원을 검증했습니다. 운영체제 전체의 자율 개발과 유지 관리는 연구 단계입니다.

| 에디션 | 용도 | 실행 조건 |
| --- | --- | --- |
| `core` | 최소 구성 데스크톱과 여러 파일을 수정하는 대시보드 예제 | 기본은 오프라인이며 예제 실행에 모델이 필요하지 않음 |
| `studio` | 리소스 대시보드와 F3 진단 화면 | Core와 같은 빌드 절차, 별도 디스크 |
| `local` | 두 로컬 모델을 통한 데스크톱 코드 생성 및 검증 | 가상 네트워크 어댑터와 로그인 없이 실행. GGUF 모델 두 개 필요 |

> 빈 가상 디스크를 사용하고 소스에서 직접 빌드하세요. ISO, 실기기용 설치 프로그램, 사전 구성된 디스크와 모델 가중치는 제공하지 않습니다. 네 언어의 문서는 같은 프로그램을 설명합니다. 0.2의 시스템 화면은 중국어 번체입니다.

## 시스템 아키텍처

| 구성 요소 | 구현 및 권한 범위 |
| --- | --- |
| [빌드 및 부팅](tools/vm.py) | 호스트가 이미지를 구성하고 QEMU가 Linux 커널과 initramfs를 로드합니다. 로컬 추론과 후보 버전 테스트는 게스트에서 실행합니다. |
| [데스크톱과 서비스](guest/) | Python과 Cairo로 Linux 프레임버퍼에 화면을 그립니다. 사용자 공간의 시작 절차, 주 화면과 서비스를 버전별로 저장합니다. |
| [로컬 추론](system/local.py) | llama.cpp가 Qwen3와 Qwen2.5-Coder를 순차적으로 로드합니다. Qwen3가 작업을 선택하거나 지원 범위 밖의 요청을 거절합니다. 코딩 모델은 선택한 명세에 따라 Python 함수를 생성합니다. |
| [유지 관리와 격리](system/manager.py) | 관리 프로세스가 초안, 검증과 시험 실행을 담당합니다. 후보 버전은 별도의 PID 및 네트워크 네임스페이스에서 실행합니다. [실행 모듈](system/drop.py)이 UID 1000으로 권한을 낮추고 리소스 사용량을 제한합니다. |
| [버전 관리](system/revisions.py) | 업스트림 기준 버전과 개인 수정본을 함께 저장합니다. 적용 직전에 초안의 상위 버전과 시험한 버전의 식별값을 대조합니다. |

Local 모델은 `panel.py`의 함수 본문을 생성하고 Seed가 화면에 연결합니다. 커널, 드라이버, 인증, 유지 관리 및 복구 환경은 편집 범위 밖에 있으며 별도로 빌드해야 합니다.

## 개발 로드맵

- **수정 범위 확대**　함수 하나에서 여러 파일에 걸친 변경 계획, 구현 및 회귀 테스트로 확장합니다.
- **로컬 모델과 클라우드 모델의 협업**　프로젝트, 변경 내역 및 검증 결과를 이어받고 오프라인 작업의 진행 상태를 유지하는 방법을 연구합니다.
- **개인별 브랜치 유지 관리**　기존 3방향 병합을 기반으로 업스트림 업데이트와 개인 기능을 장기간 함께 유지하는 방법을 검토합니다.

## 빌드 및 실행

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

**Core 조작법**　F4로 ‘系統維護’를 열고 F7로 내장 예제를 불러옵니다. 좌우 화살표로 변경 사항을 확인하고 F8로 시험합니다. F9로 이전 버전을 백업하고 적용합니다. Esc → F1로 기존 데스크톱에 돌아가며 F10으로 종료합니다.

## 로컬 추론 설정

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

모델을 바꿀 때는 `MODEL_IMAGE`에 새 경로를 지정하세요. F4 → Tab으로 작업을 선택한 뒤 F7로 중국어 번체 예제 요청을 실행합니다. F6은 영어 입력을 지원합니다. 추론에는 CPU 스레드 3개와 2,048토큰의 컨텍스트를 사용합니다.

## 기술 검증

[함수 검증](system/assertions.py)은 작업마다 다섯 가지 사례를 테스트합니다. 검증에 실패하면 한 번 더 생성할 수 있습니다. 두 작업이 같은 표시 영역을 사용하므로 나중에 적용한 변경이 이전 변경을 대체합니다.

| 명령 | 검증 대상 | 입력과 예상 결과 |
| --- | --- | --- |
| `bash tools/seed.sh test local` | 24시간을 초과한 누적 가동 시간 | 90,061초 → `25:01:01` |
| `bash tools/seed.sh test local --ram-test` | 사용 가능한 메모리를 GiB 단위로 소수점 둘째 자리까지 표시 | 1,536 MiB → `1.50 GiB` |

[가상 머신 테스트](tools/vm.py)는 QEMU Monitor Protocol(QMP)로 시험 실행, 적용, 재부팅과 복원을 검증합니다. [파티션](tests/partitions.py)과 [작업 흐름](tests/workflow.py) 테스트 총 11개는 손상 복구, 병합 충돌, 버전 식별과 모의 로그인 등을 다룹니다. 작업 분류가 잘못될 수 있으므로 적용 전에 차이를 확인하세요.

## 복구 및 업데이트

F4 → D로 최근 초안을 엽니다. 새 초안은 기존 초안을 대체합니다. B는 백업 복원, R은 데스크톱 초기화입니다. Enter로 확정하며 계정 정보는 유지합니다. [SYSTEM, BACKUP, FACTORY](system/disk.py)는 같은 가상 디스크에 있는 각각 8 MiB 크기의 파티션입니다. 다른 위치에도 백업을 보관하세요. 커널, 드라이버 및 복구 환경은 별도로 빌드합니다.

배포자는 수정하지 않은 소스에서 `bash tools/seed.sh release core --sequence 2`를 실행합니다. 사용자는 신뢰할 수 있는 별도 경로로 SHA-256을 확인한 뒤 `bash tools/seed.sh run core --update /path/to/update-2.json SHA256`으로 부팅하고 U를 누릅니다. 이전 원본, 개인 수정본, 새 원본을 비교하여 충돌하면 중단합니다. 같은 에디션과 호환 형식, 더 높은 순번이 필요합니다. 적용은 수동입니다.

## Codex 연동 선택 사항

core 또는 studio 빌드 전에 CODEX_BIN을 Linux x86-64 정적 실행 파일의 절대 경로로 설정하세요. `bash tools/seed.sh run core --online`으로 시작한 뒤 F4 → F5로 [기기 로그인](https://developers.openai.com/codex/auth/)을 진행합니다. F6으로 요청을 입력하고 Enter를 누르면 [Codex exec](https://developers.openai.com/codex/noninteractive/)가 **요청과 편집 가능한 전체 소스 코드**를 전송하고 구독 사용량을 차감합니다. 인증 정보가 있는 디스크는 암호화되지 않으므로 공유하지 마세요. Codex 0.179.0으로 오프라인 검증만 진행했습니다. 실제 로그인과 구독을 통한 생성은 검증하지 않았습니다. 격리 환경에서도 생성된 코드의 안전을 보장할 수 없습니다.

OpenAI와 독립된 프로젝트입니다. MIT 라이선스는 이 저장소에서 자체 작성한 코드에 적용됩니다. 이미지를 배포하기 전에 타사 라이선스도 확인하세요.
