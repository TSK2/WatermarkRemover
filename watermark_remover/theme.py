"""화면 테마(라이트/다크).

ttk 위젯은 Sun Valley 테마(sv-ttk, Windows 11 스타일, 약 100KB)로 그리고,
직접 그리는 부분(드롭존, 후보 카드)은 아래 팔레트 색을 쓴다.
sv-ttk가 없으면 기본 ttk 테마로 동작한다(보기만 덜 예쁨).
"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass
from tkinter import ttk

from . import osutil


@dataclass(frozen=True)
class Palette:
    bg: str            # 창 배경
    surface: str       # 카드 배경
    border: str        # 카드 테두리
    text: str          # 본문 글자
    subtext: str       # 보조 글자
    accent: str        # 강조색
    drop_bg: str       # 드롭존 배경
    drop_border: str   # 드롭존 점선
    drop_hover: str    # 드롭존 위에 마우스/파일이 올라왔을 때
    success: str
    badge_auto_bg: str
    badge_auto_fg: str
    badge_check_bg: str
    badge_check_fg: str


LIGHT = Palette(
    bg="#fafafa", surface="#ffffff", border="#e3e3e3", text="#1c1c1c", subtext="#5f5f5f",
    accent="#005fb8", drop_bg="#f3f7fc", drop_border="#9bb7d8", drop_hover="#e3eefa",
    success="#0f7b0f",
    badge_auto_bg="#dcebfb", badge_auto_fg="#004a8f",
    badge_check_bg="#fff1d6", badge_check_fg="#8a5300",
)

DARK = Palette(
    bg="#1c1c1c", surface="#2a2a2a", border="#3a3a3a", text="#fafafa", subtext="#a6a6a6",
    accent="#57c8ff", drop_bg="#22272e", drop_border="#3d6587", drop_hover="#283442",
    success="#6ccb5f",
    badge_auto_bg="#173a55", badge_auto_fg="#9fdcff",
    badge_check_bg="#4a3a12", badge_check_fg="#ffd36b",
)


class Theme:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.style = ttk.Style(root)
        self.dark = False
        family = osutil.ui_font_family()
        # 앱 전용 글꼴 (한글 UI 글꼴로 통일)
        self.fonts = {
            "title": tkfont.Font(root, family=family, size=-24, weight="bold"),
            "subtitle": tkfont.Font(root, family=family, size=-13),
            "body": tkfont.Font(root, family=family, size=-14),
            "strong": tkfont.Font(root, family=family, size=-14, weight="bold"),
            "caption": tkfont.Font(root, family=family, size=-12),
            "badge": tkfont.Font(root, family=family, size=-11, weight="bold"),
            "drop": tkfont.Font(root, family=family, size=-16, weight="bold"),
        }
        try:
            import sv_ttk  # noqa: F401

            self._sv = True
        except Exception:
            self._sv = False

    @property
    def p(self) -> Palette:
        return DARK if self.dark else LIGHT

    def apply(self, dark: bool) -> None:
        self.dark = dark
        if self._sv:
            import sv_ttk

            sv_ttk.set_theme("dark" if dark else "light", self.root)
            self._use_korean_font_in_sv()
        p = self.p
        self.root.configure(bg=p.bg)
        # 카드 안에 들어가는 ttk 위젯용 스타일
        self.style.configure("Surface.TFrame", background=p.surface)
        self.style.configure("Surface.TCheckbutton", background=p.surface)
        self.style.configure("Muted.TLabel", foreground=p.subtext)
        osutil.set_titlebar_dark(self.root, dark)

    def _use_korean_font_in_sv(self) -> None:
        """sv-ttk 기본 글꼴(Segoe UI)은 한글이 없어서 대체 글꼴로 섞여 보인다 → 한글 UI 글꼴로 바꾼다."""
        family = osutil.ui_font_family()
        for name in tkfont.names(self.root):
            if name.startswith("SunValley"):
                tkfont.nametofont(name, self.root).configure(family=family)
