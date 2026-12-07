"""PDF 워터마크 제거기 — 경량(순수 pypdf) 버전.

구조
- core/      : 운영체제와 무관한 탐지·제거 로직 (GUI/CLI가 공통으로 사용)
- platform/  : 운영체제별로 달라지는 부분(파일 열기 등)만 모아둔 곳
- cli.py     : 명령줄 실행
- gui.py     : tkinter GUI (Python 기본 포함, 추가 의존성 없음)
"""

__version__ = "1.0.0"
__publisher__ = "TSK2"
__app_id__ = "TSK2.WatermarkRemover"
