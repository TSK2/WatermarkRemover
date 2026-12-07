"""GUI (tkinter + Sun Valley 테마).

화면 구성
┌ 헤더: 앱 이름 · 설명 · [다크 모드] 스위치
├ 드롭존: PDF를 끌어다 놓거나 클릭해서 열기 (열린 뒤에는 파일 정보 표시)
├ 후보 목록: 카드 형태, 체크된 것만 제거
└ 하단: 상태/진행 표시 · [워터마크 제거하고 저장] · 완료 후 [결과 열기][폴더에서 보기]

운영체제별 차이는 osutil.py, 색/글꼴은 theme.py에 있다.
"""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import __app_id__, __version__, i18n, osutil, settings
from .core import Candidate, ScanResult, default_output_path, remove_candidates, scan
from .i18n import t
from .theme import Theme


def _make_root() -> tk.Tk:
    """끌어다 놓기 라이브러리(tkinterdnd2)가 있으면 쓰고, 없으면 기본 창."""
    try:
        from tkinterdnd2 import TkinterDnD  # type: ignore

        return TkinterDnD.Tk()
    except Exception:
        return tk.Tk()


# ---------------------------------------------------------------------------
# 드롭존: 점선 둥근 상자 + 문서 아이콘. 그림은 캔버스로 직접 그린다(이미지 파일 없음).
# ---------------------------------------------------------------------------
class DropZone(tk.Canvas):
    HEIGHT = 132

    def __init__(self, master, theme: Theme, on_click):
        super().__init__(master, height=self.HEIGHT, highlightthickness=0, bd=0, cursor="hand2")
        self.theme = theme
        self.hover = False
        self.file_title: str | None = None
        self.file_detail = ""
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<Button-1>", lambda e: on_click())

    def set_file(self, title: str | None, detail: str = "") -> None:
        self.file_title, self.file_detail = title, detail
        self.redraw()

    def _set_hover(self, value: bool) -> None:
        self.hover = value
        self.redraw()

    @staticmethod
    def _round_rect_points(x0, y0, x1, y1, r):
        return [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
                x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]

    def _doc_icon(self, cx, cy, color, fill):
        w, h, fold = 30, 38, 10
        x0, y0 = cx - w / 2, cy - h / 2
        self.create_polygon(x0, y0, x0 + w - fold, y0, x0 + w, y0 + fold, x0 + w, y0 + h, x0, y0 + h,
                            fill=fill, outline=color, width=2, joinstyle="round")
        self.create_line(x0 + w - fold, y0, x0 + w - fold, y0 + fold, x0 + w, y0 + fold, fill=color, width=2)
        self.create_text(cx, cy + 6, text="PDF", fill=color, font=self.theme.fonts["badge"])

    def redraw(self) -> None:
        p, f = self.theme.p, self.theme.fonts
        self.delete("all")
        self.configure(bg=p.bg)
        w, h = self.winfo_width(), self.HEIGHT
        if w < 10:
            return
        self.create_polygon(
            self._round_rect_points(2, 2, w - 2, h - 2, 14), smooth=True,
            fill=p.drop_hover if self.hover else p.drop_bg,
            outline=p.accent if self.hover else p.drop_border, width=2, dash=(6, 4),
        )
        if self.file_title is None:
            self._doc_icon(w / 2, 44, p.accent, p.surface)
            self.create_text(w / 2, 86, text=t("drop_title"), fill=p.text, font=f["drop"])
            self.create_text(w / 2, 110, text=t("drop_sub"), fill=p.subtext, font=f["caption"])
        else:
            self._doc_icon(52, h / 2, p.accent, p.surface)
            self.create_text(84, h / 2 - 14, text=self.file_title, anchor="w", fill=p.text, font=f["strong"])
            self.create_text(84, h / 2 + 10, text=self.file_detail, anchor="w", fill=p.subtext, font=f["caption"])
            self.create_text(w - 24, h / 2, text=t("drop_change"), anchor="e", fill=p.accent, font=f["caption"])


# ---------------------------------------------------------------------------
# 스크롤되는 후보 목록
# ---------------------------------------------------------------------------
class ScrollList(ttk.Frame):
    def __init__(self, master, theme: Theme):
        super().__init__(master)
        self.theme = theme
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0)
        self.bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.bar.pack(side="right", fill="y")
        self.inner.bind("<Configure>", self._update_region)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(seq, self._on_wheel, add="+")

    def _update_region(self, _=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        # 내용이 다 보이면 스크롤바 숨김
        need = self.inner.winfo_reqheight() > self.canvas.winfo_height()
        if need and not self.bar.winfo_ismapped():
            self.bar.pack(side="right", fill="y")
        elif not need and self.bar.winfo_ismapped():
            self.bar.pack_forget()

    def _on_wheel(self, event):
        if self.bar.winfo_ismapped() and str(event.widget).startswith(str(self)):
            self.canvas.yview_scroll(osutil.wheel_steps(event), "units")

    def clear(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.canvas.yview_moveto(0)

    def recolor(self):
        self.canvas.configure(bg=self.theme.p.bg)


class CandidateCard(tk.Frame):
    """후보 하나를 보여주는 카드. 카드 어디를 눌러도 체크가 바뀐다."""

    def __init__(self, master, theme: Theme, cand: Candidate, var: tk.BooleanVar, on_change):
        p, f = theme.p, theme.fonts
        super().__init__(master, bg=p.surface, highlightthickness=1, highlightbackground=p.border,
                         highlightcolor=p.border, cursor="hand2")
        self.var = var

        check = ttk.Checkbutton(self, variable=var, style="Surface.TCheckbutton", command=on_change, takefocus=0)
        check.grid(row=0, column=0, rowspan=2, padx=(12, 4), pady=12, sticky="n")

        title = tk.Label(self, text=i18n.describe(cand), bg=p.surface, fg=p.text, font=f["strong"], anchor="w")
        title.grid(row=0, column=1, sticky="w", pady=(12, 0))

        pages = ", ".join(str(i + 1) for i in cand.page_indices[:12]) + (" …" if len(cand.page_indices) > 12 else "")
        sub = tk.Label(self, text=f"{i18n.kind_label(cand)}  ·  {t('pages', pages=pages)}  ·  {i18n.reason(cand)}", bg=p.surface, fg=p.subtext,
                       font=f["caption"], anchor="w", justify="left")
        sub.grid(row=1, column=1, sticky="w", pady=(2, 12))

        if cand.auto_selected:
            badge_text, bg, fg = t("badge_auto"), p.badge_auto_bg, p.badge_auto_fg
        else:
            badge_text, bg, fg = t("badge_check"), p.badge_check_bg, p.badge_check_fg
        badge = tk.Label(self, text=badge_text, bg=bg, fg=fg, font=f["badge"], padx=8, pady=2)
        badge.grid(row=0, column=2, rowspan=2, padx=12)

        self.columnconfigure(1, weight=1)
        # 카드 폭에 맞춰 보조 설명 줄바꿈 (체크박스·배지 자리를 뺀 너비)
        self.bind("<Configure>", lambda e: sub.configure(wraplength=max(200, e.width - 170)))

        def toggle(_e=None):
            var.set(not var.get())
            on_change()

        for w in (self, title, sub, badge):
            w.bind("<Button-1>", toggle)


# ---------------------------------------------------------------------------
# 메인 창
# ---------------------------------------------------------------------------
class App:
    def __init__(self, root: tk.Tk, initial: str | None = None):
        self.root = root
        self.result: ScanResult | None = None
        self.vars: dict[str, tk.BooleanVar] = {}
        self.last_output: Path | None = None
        self.busy = False
        self.status_text = ("", False)   # (문장, 성공 여부) — 언어 바꿀 때 다시 그리기용
        self.prefs = settings.load()
        i18n.set_language(settings.resolve_language(self.prefs))

        root.geometry("760x600")
        root.minsize(640, 480)

        self.theme = Theme(root)
        self._build()
        self.apply_theme(self._initial_dark())
        self._setup_drop()
        if initial:
            root.after(150, lambda: self.load(initial))

    # ---------- 화면 만들기 ----------
    def _build(self) -> None:
        f = self.theme.fonts
        self.root.title(f"{t('app_name')} v{__version__}")
        outer = ttk.Frame(self.root, padding=(24, 20, 24, 18))
        outer.pack(fill="both", expand=True)
        self.outer = outer

        header = ttk.Frame(outer)
        header.pack(fill="x")
        ttk.Label(header, text=t("app_name"), font=f["title"]).pack(side="left", anchor="w")

        self.dark_var = tk.BooleanVar(value=self.theme.dark)
        ttk.Checkbutton(header, text=t("dark_mode"), style="Switch.TCheckbutton", variable=self.dark_var,
                        command=self._on_theme_switch, takefocus=0).pack(side="right")
        names = list(i18n.LANGUAGES.values())
        self.lang_var = tk.StringVar(value=i18n.LANGUAGES[i18n.get_language()])
        lang_box = ttk.Combobox(header, textvariable=self.lang_var, values=names, state="readonly",
                                width=8, takefocus=0)
        lang_box.pack(side="right", padx=(0, 16))
        lang_box.bind("<<ComboboxSelected>>", self._on_language)

        ttk.Label(outer, text=t("tagline"), style="Muted.TLabel", font=f["subtitle"]).pack(anchor="w", pady=(2, 16))

        self.drop = DropZone(outer, self.theme, self.choose_file)
        self.drop.pack(fill="x")

        list_head = ttk.Frame(outer)
        list_head.pack(fill="x", pady=(18, 8))
        ttk.Label(list_head, text=t("list_title"), font=f["strong"]).pack(side="left")
        self.count_label = ttk.Label(list_head, text="", style="Muted.TLabel", font=f["caption"])
        self.count_label.pack(side="left", padx=8)

        self.list = ScrollList(outer, self.theme)
        self.list.pack(fill="both", expand=True)

        ttk.Separator(outer).pack(fill="x", pady=(14, 12))
        footer = ttk.Frame(outer)
        footer.pack(fill="x")
        self.status = ttk.Label(footer, text="", style="Muted.TLabel", font=f["caption"])
        self.status.pack(side="left")
        self.progress = ttk.Progressbar(footer, mode="indeterminate", length=120)

        self.remove_btn = ttk.Button(footer, text=t("btn_remove"), style="Accent.TButton",
                                     command=self.remove, takefocus=0)
        self.remove_btn.pack(side="right")
        self.open_btn = ttk.Button(footer, text=t("btn_open"), command=self._open_output, takefocus=0)
        self.reveal_btn = ttk.Button(footer, text=t("btn_reveal"), command=self._reveal_output, takefocus=0)

        self._refresh_buttons()

    # ---------- 언어 ----------
    def _on_language(self, _event=None) -> None:
        code = next(k for k, v in i18n.LANGUAGES.items() if v == self.lang_var.get())
        if code == i18n.get_language():
            return
        if self.busy:  # 작업 중에는 바꾸지 않음
            self.lang_var.set(i18n.LANGUAGES[i18n.get_language()])
            return
        i18n.set_language(code)
        self.prefs["language"] = code
        settings.save(self.prefs)
        self._rebuild()

    def _rebuild(self) -> None:
        """언어가 바뀌면 화면을 새로 만들고, 열려 있던 파일·선택 상태는 그대로 되살린다."""
        self.outer.destroy()
        self._build()
        self._setup_drop()
        self._show_file_info()
        msg_key, success = self.status_text
        self._set_idle(msg_key, success)
        self.root.after(20, self._repaint)

    # ---------- 테마 ----------
    def _initial_dark(self) -> bool:
        choice = self.prefs.get("theme", "system")
        if choice in ("light", "dark"):
            return choice == "dark"
        return osutil.system_prefers_dark()

    def _on_theme_switch(self) -> None:
        dark = self.dark_var.get()
        self.prefs["theme"] = "dark" if dark else "light"
        settings.save(self.prefs)
        self.apply_theme(dark)

    def apply_theme(self, dark: bool) -> None:
        self.dark_var.set(dark)
        self.theme.apply(dark)
        # sv-ttk는 테마를 바꾼 직후(이벤트 처리 시점)에 tk 위젯 색을 일괄로 덮어쓴다.
        # 그래서 그 처리가 끝난 뒤에 직접 그리는 부분(드롭존·카드)을 다시 칠한다.
        self.root.after(20, self._repaint)

    def _repaint(self) -> None:
        self.list.recolor()
        self.drop.redraw()
        self._render_list()
        self._paint_status()

    # ---------- 파일 열기 ----------
    def _setup_drop(self) -> None:
        try:
            from tkinterdnd2 import DND_FILES  # type: ignore
        except Exception:
            return
        for w in (self.root, self.drop):
            try:
                w.drop_target_register(DND_FILES)
                w.dnd_bind("<<Drop>>", self._on_drop)
                w.dnd_bind("<<DropEnter>>", lambda e: (self.drop._set_hover(True), e.action)[1])
                w.dnd_bind("<<DropLeave>>", lambda e: (self.drop._set_hover(False), e.action)[1])
            except Exception:
                pass

    def _on_drop(self, event):
        self.drop._set_hover(False)
        files = [f for f in self.root.tk.splitlist(event.data) if f.lower().endswith(".pdf")]
        if files:
            self.load(files[0])
        else:
            messagebox.showinfo(t("app_name"), t("msg_pdf_only"))
        return event.action

    def choose_file(self) -> None:
        if self.busy:
            return
        path = filedialog.askopenfilename(
            title=t("dlg_open"), filetypes=[(t("filetype_pdf"), "*.pdf"), (t("filetype_all"), "*.*")])
        if path:
            self.load(path)

    def load(self, path: str) -> None:
        if self.busy:
            return
        self.result = None
        self.last_output = None
        self.loading_path = path
        self.drop.set_file(Path(path).name, t("analyzing"))
        self._set_busy("status_analyzing")
        self._show_empty("analyzing")
        self._run_bg(lambda: scan(path), self._on_scanned)

    def _on_scanned(self, result: ScanResult) -> None:
        self.result = result
        self.vars = {c.id: tk.BooleanVar(value=c.auto_selected) for c in result.candidates}
        self._show_file_info()
        self._render_list()
        self._set_idle("status_review" if result.candidates else "")

    def _show_file_info(self) -> None:
        if self.result is None:
            self.drop.set_file(None)
            return
        size_mb = Path(self.result.path).stat().st_size / 1024 / 1024
        self.drop.set_file(Path(self.result.path).name, t("file_info", pages=self.result.page_count, size=size_mb))

    # ---------- 후보 목록 ----------
    def _show_empty(self, key: str, sub_key: str = "") -> None:
        self.list.clear()
        box = ttk.Frame(self.list.inner, padding=(0, 36))
        box.pack(fill="x")
        ttk.Label(box, text=t(key), style="Muted.TLabel", font=self.theme.fonts["body"]).pack()
        if sub_key:
            ttk.Label(box, text=t(sub_key), style="Muted.TLabel", font=self.theme.fonts["caption"]).pack(pady=(4, 0))
        self.count_label.configure(text="")

    def _render_list(self) -> None:
        if not hasattr(self, "list"):
            return
        if self.result is None:
            self._show_empty("analyzing" if self.busy else "empty_initial")
            return
        if not self.result.candidates:
            self._show_empty("empty_none", "empty_none_sub")
            return
        self.list.clear()
        for c in self.result.candidates:
            CandidateCard(self.list.inner, self.theme, c, self.vars[c.id], self._refresh_buttons).pack(
                fill="x", pady=(0, 8))
        self._refresh_buttons()

    def _selected(self) -> list[Candidate]:
        if not self.result:
            return []
        return [c for c in self.result.candidates if self.vars[c.id].get()]

    def _refresh_buttons(self) -> None:
        n_sel = len(self._selected())
        if self.result and self.result.candidates:
            self.count_label.configure(text=t("list_count", total=len(self.result.candidates), selected=n_sel))
        state = "normal" if (n_sel and not self.busy) else "disabled"
        self.remove_btn.configure(state=state)

    # ---------- 제거 ----------
    def remove(self) -> None:
        chosen = self._selected()
        if not self.result or not chosen or self.busy:
            return
        default = default_output_path(self.result.path)
        out = filedialog.asksaveasfilename(
            title=t("dlg_save"), initialdir=str(default.parent), initialfile=default.name,
            defaultextension=".pdf", filetypes=[(t("filetype_pdf"), "*.pdf")],
        )
        if not out:
            return
        if Path(out).resolve() == Path(self.result.path).resolve():
            messagebox.showwarning(t("app_name"), t("msg_no_overwrite"))
            return
        src = self.result.path
        self._set_busy("status_removing")
        self._run_bg(lambda: remove_candidates(src, chosen, out), self._on_removed)

    def _on_removed(self, out: Path) -> None:
        self.last_output = Path(out)
        self._set_idle("status_saved", success=True)

    def _open_output(self) -> None:
        if self.last_output:
            osutil.open_file(self.last_output)

    def _reveal_output(self) -> None:
        if self.last_output:
            osutil.reveal_in_file_manager(self.last_output)

    # ---------- 상태 표시 (문장은 키로 기억해 두었다가 현재 언어로 그린다) ----------
    def _paint_status(self) -> None:
        key, success = self.status_text
        text = ""
        if key == "status_saved" and self.last_output:
            text = t(key, name=self.last_output.name)
        elif key:
            text = t(key)
        self.status.configure(text=text, foreground=self.theme.p.success if success else self.theme.p.subtext)

    def _set_busy(self, key: str) -> None:
        self.busy = True
        self.status_text = (key, False)
        self._paint_status()
        self.progress.pack(side="left", padx=12)
        self.progress.start(12)
        self.open_btn.pack_forget()
        self.reveal_btn.pack_forget()
        self.root.configure(cursor="watch")
        self._refresh_buttons()

    def _set_idle(self, key: str, success: bool = False) -> None:
        self.busy = False
        self.status_text = (key, success)
        self._paint_status()
        self.progress.stop()
        self.progress.pack_forget()
        self.root.configure(cursor="")
        if success and self.last_output:
            self.reveal_btn.pack(side="right", padx=(0, 8))
            self.open_btn.pack(side="right", padx=(0, 8))
        self._refresh_buttons()

    # ---------- 백그라운드 실행 ----------
    def _run_bg(self, work, on_done) -> None:
        """작업은 별도 스레드에서, 화면 갱신은 메인 스레드에서 한다.
        (tkinter는 다른 스레드에서 호출하면 불안정하므로 큐로 결과만 넘긴다)"""
        q: queue.Queue = queue.Queue(maxsize=1)

        def runner():
            try:
                q.put((True, work()))
            except Exception as e:  # noqa: BLE001
                q.put((False, e))

        def poll():
            try:
                ok, value = q.get_nowait()
            except queue.Empty:
                self.root.after(50, poll)
                return
            on_done(value) if ok else self._on_error(value)

        threading.Thread(target=runner, daemon=True).start()
        self.root.after(50, poll)

    def _on_error(self, err: Exception) -> None:
        self._set_idle("status_error")
        if self.result is None:
            self.drop.set_file(None)
            self._show_empty("empty_initial")
        messagebox.showerror(t("app_name"), i18n.error_text(err))


def run(initial: str | None = None) -> None:
    osutil.set_app_identity(__app_id__)
    osutil.enable_hidpi()
    root = _make_root()
    osutil.set_window_icon(root)
    App(root, initial)
    root.mainloop()
