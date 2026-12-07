#!/usr/bin/env bash
# ==== PDF Watermark Remover - macOS build ====
# 결과: dist/WatermarkRemover.app
# tkinter가 필요하다. python.org 설치판 Python 권장 (Homebrew라면: brew install python-tk)
set -euo pipefail
cd "$(dirname "$0")"

python3 -m venv .venv-build
source .venv-build/bin/activate
python -m pip install --upgrade pip >/dev/null
python -m pip install -r requirements.txt pyinstaller pillow  # pillow: 빌드 때 png → icns 변환용 (앱에는 안 들어감)

python tests/test_core.py

pyinstaller --noconfirm --clean --windowed \
  --name WatermarkRemover \
  --osx-bundle-identifier com.tsk2.watermarkremover \
  --icon watermark_remover/assets/icon.png \
  --add-data "watermark_remover/assets:watermark_remover/assets" \
  --exclude-module PIL --exclude-module numpy --exclude-module cryptography \
  --collect-data sv_ttk \
  app.py

echo "Build OK: dist/WatermarkRemover.app"
