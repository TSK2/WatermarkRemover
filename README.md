<p align="center"><img src="watermark_remover/assets/icon.png" width="96" alt="icon"></p>

<h1 align="center">워터마크 제거기 · Watermark Remover</h1>

<p align="center">
PDF에 <b>따로 얹힌</b> 워터마크만 찾아서 떼어내는 가벼운 Windows 앱 (맥 지원 예정)<br>
스캔 이미지·본문은 다시 압축하지 않으므로 <b>화질 손실이 없습니다.</b>
</p>

<p align="center">
<a href="../../releases/latest"><b>⬇ 최신 버전 다운로드 (Windows 설치 파일)</b></a>
</p>

- 설치 파일 약 11MB, 설치 후 약 28MB · 파이썬 설치 필요 없음
- 한국어 / English 설치 마법사, 앱에서도 언어 전환
- 라이트 / 다크 모드 (Windows 설정 자동 반영)
- 원본은 그대로 두고 `원본이름_no_watermark.pdf`로 따로 저장

> [!IMPORTANT]
> 이 프로그램은 **본인에게 권리가 있는 문서**에서 지워도 되는 워터마크(예: 본인이 스캔한 문서의 스캐너 앱 로고)를 지우기 위한 도구입니다.
> 사용에 따른 모든 책임은 사용자에게 있습니다. 사용 전에 아래 [면책 조항](#면책-조항--disclaimer)을 꼭 읽어 주세요.

### 설치
1. [Releases](../../releases/latest)에서 `WatermarkRemover-Setup-<버전>.exe`를 받아 실행합니다.
2. 서명되지 않은 개인 프로젝트라 **"Windows의 PC 보호"** 창이 뜨면 **추가 정보 → 실행**을 누릅니다.
3. 언어를 고르고 안내에 따라 설치합니다. 관리자 권한은 필요 없습니다.

<details>
<summary><b>English</b></summary>

A lightweight Windows app that finds watermarks **layered on top of** a PDF (e.g. a scanner app's logo)
and removes only those objects — the scanned pages are never re-encoded, so there is no quality loss.
Download the installer from [Releases](../../releases/latest). The installer and the app support Korean and English.
Use it only on watermarks you are allowed to remove (e.g. your own scans).
</details>

## 찾아내는 워터마크

| 종류 | 예 | 판단 방법 |
|---|---|---|
| 반복되는 작은 객체 | CamScanner 로고 | 여러 페이지(60% 이상)에 같은 이미지/폼이 작게(25% 이하) 그려짐 |
| 스캔 위에 겹친 객체 | 1페이지 스캔본의 로고 | 큰 스캔 이미지 **다음에** 작은(10% 이하) 객체가 그려짐 |
| 워터마크 표시 | Acrobat의 "워터마크 추가" | `/Artifact <</Subtype /Watermark>>` 구간 |
| 워터마크 레이어 | "Watermark" 이름의 레이어 | 이름에 watermark/워터마크가 들어간 OCG |
| 워터마크 주석 | `/Subtype /Watermark` | 주석 종류 |

워터마크 위에 겹친 **투명 링크**(예: 로고를 누르면 CamScanner 다운로드 페이지로 이동)도 함께 지웁니다.

**찾지 못하는 것:** 스캔 이미지 픽셀 안에 박혀 있는 워터마크. 이런 경우 후보가 0개로 나오며, 2순위 기능(이미지 처리)에서 다룰 예정입니다.

## 사용법

### 실행 파일 (GUI)
- `WatermarkRemover.exe`를 실행한 뒤 PDF를 창에 끌어다 놓거나, 점선 상자를 클릭해서 고릅니다. exe 아이콘 위에 PDF를 끌어다 놓아도 됩니다.
- 찾은 워터마크가 카드로 표시됩니다. 체크된 카드만 지웁니다 (카드를 누르면 체크가 바뀜).
  - **자동 감지**: 워터마크일 가능성이 높아 미리 체크됨
  - **확인 필요**: 반복되긴 하지만 크기가 커서 직접 확인이 필요함
- **워터마크 제거하고 저장** → 기본 이름은 `원본이름_no_watermark.pdf`이고, 원본은 건드리지 않습니다.
- 오른쪽 위 **다크 모드** 스위치로 테마를 바꿉니다. 처음에는 운영체제 설정을 따르고, 한 번 바꾸면 그 선택을 기억합니다 (`%APPDATA%\WatermarkRemover\settings.json`).

### 소스에서 바로 실행 (개발용)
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

## 면책 조항 / Disclaimer

**이 프로그램을 내려받거나 사용하면 아래 내용에 동의한 것으로 봅니다.**

1. **사용자 책임** — 이 프로그램의 사용과 그 결과(만든 파일의 이용·배포 포함)에 대한 모든 책임은 **사용자 본인**에게 있습니다. 사용자는 사용하는 나라의 법령과 관련 서비스 약관을 스스로 확인하고 지켜야 합니다.
2. **허용되는 사용** — 본인이 저작권을 가진 문서, 본인이 직접 스캔·작성한 문서, 또는 권리자에게 허락받은 문서에만 사용하세요.
3. **금지되는 사용** — 다른 사람 저작물의 저작자 표시·저작권 표시·출처 표시 등 **권리관리정보를 지우거나 바꾸는 행위**, 유료·구독 서비스의 워터마크를 지워 그 서비스의 이용 조건을 피하는 행위 등에 사용하면 안 됩니다. 이런 행위는 저작권법(예: 대한민국 저작권법의 권리관리정보 제거·변경 금지, 미국 DMCA 17 U.S.C. §1202 등)이나 서비스 약관 위반이 될 수 있습니다. 법 조항은 바뀔 수 있으니 필요하면 전문가에게 확인하세요.
4. **보호 해제 기능 없음** — 이 프로그램은 암호가 걸린 PDF나 DRM 같은 **기술적 보호조치를 해제하지 않으며**, 그런 파일은 처리하지 않습니다.
5. **보증 없음** — 이 프로그램은 MIT 라이선스에 따라 **"있는 그대로(AS IS)"** 제공되며, 결과의 정확성이나 특정 목적에의 적합성을 보증하지 않습니다. 중요한 문서는 원본을 따로 보관하세요(프로그램은 원본을 덮어쓰지 않습니다).
6. **책임 제한** — 개발자는 이 프로그램의 사용 또는 오용으로 생긴 어떠한 직접적·간접적 손해나 법적 분쟁에 대해서도 책임지지 않습니다.
7. **개인정보** — 이 프로그램은 PDF를 내 컴퓨터 안에서만 처리하며, 파일이나 사용 정보를 **어디에도 전송하지 않습니다**(인터넷 연결이 필요 없습니다). 설정(테마·언어)만 내 컴퓨터에 저장됩니다.

<details>
<summary><b>English</b></summary>

By downloading or using this software you agree to the following.

1. **Your responsibility** — You are solely responsible for how you use this software and for the files it produces, including complying with the laws of your country and the terms of any service involved.
2. **Permitted use** — Use it only on documents you own the rights to, documents you scanned or created yourself, or documents whose rights holder has given you permission.
3. **Prohibited use** — Do not use it to remove or alter copyright notices, author attribution or other copyright management information in other people's works, or to remove watermarks in order to circumvent the terms of a paid/subscription service. Doing so may violate copyright law (e.g. the Korean Copyright Act's provisions on rights management information, or 17 U.S.C. §1202 of the US DMCA) or the service's terms.
4. **No circumvention** — This software does not remove passwords, DRM or other technical protection measures, and refuses to process protected files.
5. **No warranty** — Provided "AS IS" under the MIT License, without warranty of any kind. Keep your originals (the app never overwrites them).
6. **Limitation of liability** — The author is not liable for any damages or legal disputes arising from the use or misuse of this software.
7. **Privacy** — Everything is processed locally on your computer. No files or usage data are sent anywhere; no internet connection is required.
</details>

## 라이선스
[MIT](LICENSE). 사용한 오픈소스: [pypdf](https://github.com/py-pdf/pypdf) (BSD), [sv-ttk](https://github.com/rdbende/Sun-Valley-ttk-theme) (MIT), [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) (MIT), [PyInstaller](https://pyinstaller.org), [Inno Setup](https://jrsoftware.org/isinfo.php)

## 테스트
```bash
python tests/test_core.py      # 또는: python -m pytest tests
```
