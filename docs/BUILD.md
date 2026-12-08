# 개발 · 빌드 가이드

[← README로 돌아가기](../README.md)

## 소스에서 바로 실행
```bash
pip install -r requirements.txt
python app.py                                         # GUI
python -m watermark_remover scan  문서.pdf            # 후보만 확인
python -m watermark_remover remove 문서.pdf           # 자동 선택 후보 제거
python -m watermark_remover remove 문서.pdf --ids x1 -o 결과.pdf
```

## 빌드와 배포

### Windows: `build_windows.bat` 한 번이면 끝
1. 빌드 환경 준비 (프로젝트 밖 `%USERPROFILE%\.watermark-remover-build`)
2. 패키지 설치 → 3. 테스트 → 4. 앱 폴더 빌드 → 5. 설치 마법사 빌드

| 결과물 | 용도 |
|---|---|
| `dist\WatermarkRemover-Setup-<버전>.exe` (약 11MB) | **배포용 설치 파일.** 이것만 나눠주면 됨 |
| `dist\WatermarkRemover\` | 설치 없이 바로 실행되는 앱 폴더 (포터블) |

설치 마법사(Inno Setup 6, `winget install JRSoftware.InnoSetup`):
- 시작할 때 **한국어 / English** 선택 (기본값은 Windows 표시 언어)
- 고른 언어가 앱 화면 언어로도 적용됨 (`{설치폴더}\setup.ini` → `settings.py`). 앱 안에서 바꿀 수도 있음
- 관리자 권한 없이 사용자 계정에 설치, 시작 메뉴·바탕화면 바로가기, PDF "연결 프로그램" 등록(선택)
- 제어판의 "앱 제거"로 깨끗하게 삭제됨
- 같은 `AppId`를 유지해야 새 버전이 기존 설치를 덮어씀 (`packaging/windows/installer.iss`)

"파이썬 프로그램처럼 안 보이게" 처리한 것:
- 전용 아이콘(exe·창·작업 표시줄), exe 속성의 제품명·제작자·버전 (`packaging/make_version_file.py`)
- 작업 표시줄에서 Python이 아닌 별도 앱으로 묶임 (AppUserModelID)
- 콘솔 창 없음, 폴더형(onedir) 빌드라 실행 시 압축 해제 없이 빠르게 뜸

버전을 올릴 때는 `watermark_remover/__init__.py`의 `__version__`만 바꾸면 exe 속성과 설치 파일 이름에 자동 반영됩니다.

> 서명되지 않은 설치 파일을 인터넷으로 받아 실행하면 Windows SmartScreen이 "Windows의 PC 보호" 경고를 띄웁니다.
> 없애려면 코드 서명 인증서가 필요합니다 (유료).

### macOS
`./build_macos.sh` → `dist/WatermarkRemover.app`
- tkinter가 들어 있는 Python이 필요합니다 (python.org 설치판, 또는 `brew install python-tk`).

## 코드 구조

```
watermark_remover/
├─ core/            ← 운영체제와 무관. GUI/CLI가 공통으로 사용
│  ├─ models.py     후보(Candidate) 데이터 구조
│  ├─ detect.py     워터마크 후보 탐지 (판정 기준 상수는 파일 위쪽)
│  ├─ remove.py     선택한 후보 제거 후 새 파일로 저장
│  └─ pdfutil.py    행렬 계산, 내용 스트림 읽기 등 도우미
├─ osutil.py        ← 운영체제별 차이(글꼴, 다크 모드 감지, 제목 표시줄, 휠, 파일 열기)는 여기만
├─ theme.py         라이트/다크 색상표와 글꼴 (sv-ttk 적용)
├─ settings.py      테마 선택 등 사용자 설정 저장
├─ gui.py           화면 (드롭존, 후보 카드, 하단 버튼)
├─ i18n.py          화면 문장 (한국어 / English)
├─ assets/          아이콘 (icon.ico, icon.png)
├─ cli.py           명령줄
└─ __main__.py      인자에 따라 GUI/CLI 선택
packaging/          버전 정보 생성, Windows 설치 마법사(installer.iss)
app.py              PyInstaller 진입 파일
tests/test_core.py  합성 PDF로 탐지·제거 테스트
```

### 확장할 때
- **맥 지원 다듬기:** `osutil.py`와 `build_macos.sh`만 손보면 됩니다.
- **새 언어 추가:** `i18n.py`의 `STRINGS`에 언어를 추가하고, `installer.iss`의 `[Languages]`·`[CustomMessages]`에도 추가합니다.
- **새 워터마크 종류 추가:** `models.CandidateKind`에 종류를 추가하고, `detect.scan()`에서 후보를 만들고, `remove.remove_candidates()`에서 지우는 방법을 추가합니다. GUI/CLI는 수정할 필요가 없습니다.
- **2순위(이미지에 박힌 워터마크):** `core/` 아래에 `raster.py` 같은 새 모듈을 만들고 `CandidateKind.RASTER`로 연결하면 같은 GUI에서 쓸 수 있습니다.

## 테스트
```bash
python tests/test_core.py      # 또는: python -m pytest tests
```
