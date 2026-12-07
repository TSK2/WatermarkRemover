"""운영체제마다 달라지는 부분만 모아둔 곳.

맥(또는 리눅스) 지원을 늘릴 때는 이 파일과 build 스크립트만 고치면 된다.
코어(core/)와 GUI 로직은 운영체제를 신경 쓰지 않는다.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

IS_WINDOWS = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"


def ui_font_family() -> str:
    """한글이 깔끔하게 나오는 기본 UI 글꼴."""
    if IS_WINDOWS:
        return "Malgun Gothic"
    if IS_MAC:
        return "Apple SD Gothic Neo"
    return "Noto Sans CJK KR"


def open_file(path: str | Path) -> None:
    """파일을 기본 프로그램으로 연다 (PDF 뷰어 등)."""
    path = str(path)
    if IS_WINDOWS:
        os.startfile(path)  # type: ignore[attr-defined]
    elif IS_MAC:
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def reveal_in_file_manager(path: str | Path) -> None:
    """탐색기/Finder에서 파일 위치를 보여준다."""
    path = str(Path(path).resolve())
    if IS_WINDOWS:
        subprocess.Popen(["explorer", "/select,", path])
    elif IS_MAC:
        subprocess.Popen(["open", "-R", path])
    else:
        subprocess.Popen(["xdg-open", str(Path(path).parent)])


def resource_path(*parts: str) -> Path:
    """패키지에 같이 묶인 파일(아이콘 등)의 경로. PyInstaller로 묶였을 때와 소스 실행 둘 다 지원."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base.joinpath("watermark_remover", *parts)


def set_window_icon(window) -> None:
    """창(제목 표시줄)·작업 표시줄 아이콘.

    Windows: .ico에서 시스템이 원하는 크기(제목 표시줄 16px, 작업 표시줄 32px; 화면 배율에 따라 다름)를
    골라 창에 직접 지정한다. tkinter의 iconphoto(PNG)를 쓰면 큰 그림을 Windows가 즉석에서 줄여
    흰 사각형처럼 깨져 보이므로 Windows에서는 쓰지 않는다.
    맥/리눅스: PNG를 iconphoto로 지정 (맥의 Dock 아이콘은 .app 번들 아이콘이 쓰인다).
    """
    try:
        if IS_WINDOWS:
            ico = resource_path("assets", "icon.ico")
            if ico.exists():
                window.iconbitmap(str(ico))
                window.update_idletasks()
                _win_apply_icon(window, ico)
                # 창이 화면에 처음 나타날 때 Tk가 아이콘을 다시 설정할 수 있어서 한 번 더 지정
                window.after(50, lambda: _win_apply_icon(window, ico))
            return
        import tkinter as tk

        png = resource_path("assets", "icon.png")
        if png.exists():
            window._icon_img = tk.PhotoImage(file=str(png))  # 참조 유지
            window.iconphoto(True, window._icon_img)
    except Exception:
        pass


def _win_apply_icon(window, ico: Path) -> None:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    user32.LoadImageW.restype = wintypes.HANDLE
    user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                  ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.SendMessageW.restype = ctypes.c_void_p
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    IMAGE_ICON, LR_LOADFROMFILE, WM_SETICON = 1, 0x10, 0x80
    hwnd = int(window.wm_frame(), 16)  # Tk 최상위 창의 실제 핸들
    for which, metric_x, metric_y in ((0, 49, 50), (1, 11, 12)):  # ICON_SMALL: SM_CXSMICON, ICON_BIG: SM_CXICON
        cx, cy = user32.GetSystemMetrics(metric_x), user32.GetSystemMetrics(metric_y)
        h = user32.LoadImageW(None, str(ico), IMAGE_ICON, cx, cy, LR_LOADFROMFILE)
        if h:
            user32.SendMessageW(hwnd, WM_SETICON, which, h)
            setattr(window, f"_hicon_{which}", h)  # 창이 살아 있는 동안 핸들 유지


def set_app_identity(app_id: str) -> None:
    """Windows 작업 표시줄이 이 앱을 'Python'이 아닌 별도 앱으로 묶어 보여주게 한다."""
    if IS_WINDOWS:
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)  # type: ignore[attr-defined]
        except Exception:
            pass


def config_dir() -> Path:
    """설정 파일(테마 등)을 저장할 폴더."""
    if IS_WINDOWS:
        base = Path(os.environ.get("APPDATA", Path.home()))
    elif IS_MAC:
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "WatermarkRemover"


def app_dir() -> Path:
    """실행 파일이 있는 폴더 (설치 마법사가 남긴 setup.ini를 찾는 곳). 소스로 실행하면 프로젝트 폴더."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def system_language() -> str:
    """운영체제 표시 언어가 한국어면 'ko', 아니면 'en'."""
    try:
        if IS_WINDOWS:
            import ctypes

            langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()  # type: ignore[attr-defined]
            return "ko" if (langid & 0x3FF) == 0x12 else "en"  # 0x12 = LANG_KOREAN
        if IS_MAC:
            out = subprocess.run(["defaults", "read", "-g", "AppleLanguages"],
                                 capture_output=True, text=True, timeout=2)
            first = out.stdout.replace("(", "").replace('"', "").split(",")[0].strip()
            return "ko" if first.lower().startswith("ko") else "en"
        import locale

        return "ko" if (locale.getlocale()[0] or "").lower().startswith("ko") else "en"
    except Exception:
        return "en"


def system_prefers_dark() -> bool:
    """운영체제가 다크 모드인지. 알 수 없으면 False(라이트)."""
    try:
        if IS_WINDOWS:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            )
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return value == 0
        if IS_MAC:
            out = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True, text=True, timeout=2,
            )
            return out.stdout.strip().lower() == "dark"
    except Exception:
        pass
    return False


def set_titlebar_dark(window, dark: bool) -> None:
    """창 제목 표시줄도 다크/라이트에 맞춘다.
    Windows 10(20H1+)/11은 DWM API로 직접 바꾸고, 맥은 앱 모양을 따라가므로 할 일이 없다."""
    if not IS_WINDOWS:
        return
    try:
        import ctypes

        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())  # type: ignore[attr-defined]
        value = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (신/구 번호)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(  # type: ignore[attr-defined]
                hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)
            ) == 0:
                break
        # 제목 표시줄을 즉시 다시 그리게 살짝 크기를 바꿨다 되돌린다
        w, h = window.winfo_width(), window.winfo_height()
        window.geometry(f"{w + 1}x{h}")
        window.geometry(f"{w}x{h}")
    except Exception:
        pass


def wheel_steps(event) -> int:
    """마우스 휠 이벤트를 스크롤 칸 수로 바꾼다 (Windows는 120 단위, 맥은 작은 값)."""
    if IS_MAC:
        return -int(event.delta)
    if getattr(event, "num", None) in (4, 5):  # 리눅스(X11)
        return -1 if event.num == 4 else 1
    return -int(event.delta / 120)


def enable_hidpi() -> None:
    """Windows 고해상도 화면에서 글자가 흐릿하게 보이지 않게 한다. 맥은 기본으로 처리됨."""
    if IS_WINDOWS:
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # type: ignore[attr-defined]
        except Exception:
            pass
