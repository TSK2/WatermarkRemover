"""화면에 보이는 모든 문장 (한국어 / English).

새 언어를 추가하려면 STRINGS에 언어 코드를 하나 더 넣고 같은 키를 채우면 된다.
코드에서는 t("키", 값=...) 형태로 쓴다.
"""

from __future__ import annotations

from .core.models import Candidate

LANGUAGES = {"ko": "한국어", "en": "English"}
DEFAULT = "ko"

STRINGS: dict[str, dict[str, str]] = {
    "ko": {
        "app_name": "워터마크 제거기",
        "tagline": "PDF에 얹힌 워터마크만 떼어냅니다 · 화질 손실 없음 · 원본은 그대로",
        "dark_mode": "다크 모드",
        "drop_title": "PDF를 여기에 끌어다 놓으세요",
        "drop_sub": "또는 클릭해서 파일 선택",
        "drop_change": "다른 파일 열기",
        "file_info": "{pages}페이지 · {size:.1f}MB",
        "analyzing": "분석 중…",
        "status_analyzing": "PDF를 분석하는 중…",
        "status_removing": "워터마크를 제거하는 중…",
        "status_review": "제거할 항목을 확인하고 저장하세요.",
        "status_saved": "저장 완료  ·  {name}",
        "status_error": "오류가 발생했어요.",
        "list_title": "워터마크 후보",
        "list_count": "{total}개 중 {selected}개 선택",
        "empty_initial": "PDF를 열면 찾은 워터마크가 여기에 표시돼요.",
        "empty_none": "따로 얹힌 워터마크를 찾지 못했어요.",
        "empty_none_sub": "워터마크가 스캔 이미지 안에 박혀 있는 경우일 수 있어요.",
        "btn_remove": "워터마크 제거하고 저장",
        "btn_open": "결과 열기",
        "btn_reveal": "폴더에서 보기",
        "badge_auto": "자동 감지",
        "badge_check": "확인 필요",
        "kind_xobject": "겹친 객체",
        "kind_artifact": "워터마크 표시",
        "kind_annotation": "워터마크 주석",
        "pages": "페이지 {pages}",
        "dlg_open": "PDF 선택",
        "dlg_save": "저장할 위치",
        "filetype_pdf": "PDF 파일",
        "filetype_all": "모든 파일",
        "msg_pdf_only": "PDF 파일만 열 수 있어요.",
        "msg_no_overwrite": "원본 파일에는 덮어쓸 수 없어요. 다른 이름을 골라 주세요.",
        "err_open": "PDF를 열 수 없어요: {err}",
        "err_encrypted": "암호나 사용 제한이 걸린 PDF는 처리하지 않아요.",
        # 후보 설명
        "desc_image": "이미지 {w}×{h}pt @({x},{y})",
        "desc_form": "폼(텍스트/도형) {w}×{h}pt @({x},{y})",
        "desc_links": " + 겹친 링크 {links}개",
        "desc_marked": "워터마크로 표시된 내용(Artifact/레이어)",
        "desc_annotation": "워터마크 주석 {count}개",
        # 판단 근거
        "reason_repeated_small": "{pages}/{total} 페이지에 반복되는 작은 객체",
        "reason_overlay_small": "스캔 이미지 위에 겹쳐진 작은 객체",
        "reason_repeated_large": "{pages}/{total} 페이지에 반복되지만 크기가 커서 확인 필요",
        "reason_overlay_large": "스캔 이미지 위에 겹쳐 있지만 크기가 커서 확인 필요",
        "reason_marked": "PDF에 '워터마크'로 명시되어 있음",
        "reason_annotation": "PDF에 '워터마크 주석'으로 명시되어 있음",
        # CLI
        "cli_none": "  워터마크 객체를 찾지 못했습니다. (이미지 안에 박힌 워터마크일 수 있음)",
        "cli_header": "{path}  ({pages}페이지)",
        "cli_line": "  {mark} {id:<4} {desc}  | 페이지 {pages}  | {reason}",
        "cli_unknown_ids": "없는 후보 id: {ids}",
        "cli_nothing": "제거할 후보가 없습니다.",
        "cli_saved": "저장 완료: {path}",
    },
    "en": {
        "app_name": "Watermark Remover",
        "tagline": "Removes only the watermark layered on your PDF · No quality loss · Original untouched",
        "dark_mode": "Dark mode",
        "drop_title": "Drop a PDF here",
        "drop_sub": "or click to choose a file",
        "drop_change": "Open another file",
        "file_info": "{pages} pages · {size:.1f} MB",
        "analyzing": "Analyzing…",
        "status_analyzing": "Analyzing the PDF…",
        "status_removing": "Removing watermarks…",
        "status_review": "Review the items to remove, then save.",
        "status_saved": "Saved  ·  {name}",
        "status_error": "Something went wrong.",
        "list_title": "Watermark candidates",
        "list_count": "{selected} of {total} selected",
        "empty_initial": "Open a PDF and the watermarks found will appear here.",
        "empty_none": "No separate watermark layer was found.",
        "empty_none_sub": "The watermark may be baked into the scanned image itself.",
        "btn_remove": "Remove and save",
        "btn_open": "Open result",
        "btn_reveal": "Show in folder",
        "badge_auto": "Detected",
        "badge_check": "Review",
        "kind_xobject": "Overlay object",
        "kind_artifact": "Watermark mark",
        "kind_annotation": "Watermark annotation",
        "pages": "Pages {pages}",
        "dlg_open": "Choose a PDF",
        "dlg_save": "Save as",
        "filetype_pdf": "PDF files",
        "filetype_all": "All files",
        "msg_pdf_only": "Only PDF files can be opened.",
        "msg_no_overwrite": "The original file can't be overwritten. Please choose another name.",
        "err_open": "Couldn't open the PDF: {err}",
        "err_encrypted": "Password-protected or restricted PDFs are not processed.",
        "desc_image": "Image {w}×{h}pt @({x},{y})",
        "desc_form": "Form (text/shapes) {w}×{h}pt @({x},{y})",
        "desc_links": " + {links} overlaid link(s)",
        "desc_marked": "Content marked as watermark (Artifact/layer)",
        "desc_annotation": "{count} watermark annotation(s)",
        "reason_repeated_small": "Small object repeated on {pages}/{total} pages",
        "reason_overlay_small": "Small object layered on top of the scanned image",
        "reason_repeated_large": "Repeated on {pages}/{total} pages but large — please review",
        "reason_overlay_large": "Layered on the scanned image but large — please review",
        "reason_marked": "Explicitly marked as a watermark in the PDF",
        "reason_annotation": "Explicitly a watermark annotation in the PDF",
        "cli_none": "  No watermark objects found. (It may be baked into an image.)",
        "cli_header": "{path}  ({pages} pages)",
        "cli_line": "  {mark} {id:<4} {desc}  | pages {pages}  | {reason}",
        "cli_unknown_ids": "Unknown candidate id(s): {ids}",
        "cli_nothing": "Nothing to remove.",
        "cli_saved": "Saved: {path}",
    },
}

_current = DEFAULT


def set_language(lang: str) -> None:
    global _current
    _current = lang if lang in STRINGS else DEFAULT


def get_language() -> str:
    return _current


def t(key: str, **kwargs) -> str:
    text = STRINGS[_current].get(key) or STRINGS[DEFAULT].get(key, key)
    return text.format(**kwargs) if kwargs else text


def describe(c: Candidate) -> str:
    d = c.details
    if c.kind.value == "xobject":
        text = t("desc_image" if d.get("subtype") == "image" else "desc_form",
                 w=d.get("w", 0), h=d.get("h", 0), x=d.get("x", 0), y=d.get("y", 0))
        if d.get("links"):
            text += t("desc_links", links=d["links"])
        return text
    if c.kind.value == "artifact":
        return t("desc_marked")
    return t("desc_annotation", count=d.get("count", 0))


def reason(c: Candidate) -> str:
    return t(f"reason_{c.reason_code}", **c.reason_args) if c.reason_code else ""


def kind_label(c: Candidate) -> str:
    return t(f"kind_{c.kind.value}")


def error_text(err: Exception) -> str:
    """예외를 화면 언어로 바꾼다. PDF 열기 오류는 코드로 번역, 나머지는 원문."""
    code = getattr(err, "code", None)
    if code == "encrypted":
        return t("err_encrypted")
    if code == "open":
        return t("err_open", err=getattr(err, "detail", "") or err)
    return str(err)
