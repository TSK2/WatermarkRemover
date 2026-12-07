"""PyInstaller 빌드용 진입 파일. 직접 실행해도 된다: python app.py"""

import sys

from watermark_remover.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
