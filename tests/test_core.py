"""코어 기능 테스트. 실행: python -m pytest tests  (또는 python tests/test_core.py)

테스트용 PDF는 실행할 때 직접 만든다(reportlab 불필요, pypdf만 사용).
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pypdf import PdfReader, PdfWriter  # noqa: E402
from pypdf.generic import (  # noqa: E402
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    NumberObject,
)

from watermark_remover.core import CandidateKind, remove_candidates, scan  # noqa: E402

FONT = DictionaryObject({
    NameObject("/Type"): NameObject("/Font"),
    NameObject("/Subtype"): NameObject("/Type1"),
    NameObject("/BaseFont"): NameObject("/Helvetica"),
})


def _image(w: DictionaryObject, px: int, gray: int) -> object:
    img = DecodedStreamObject()
    img.set_data(bytes([gray]) * (px * px))
    img.update({
        NameObject("/Type"): NameObject("/XObject"),
        NameObject("/Subtype"): NameObject("/Image"),
        NameObject("/Width"): NumberObject(px),
        NameObject("/Height"): NumberObject(px),
        NameObject("/ColorSpace"): NameObject("/DeviceGray"),
        NameObject("/BitsPerComponent"): NumberObject(8),
    })
    return w._add_object(img)


def _make_pdf(path: Path, pages: int, content_fn, xobjects_fn=None, annots_fn=None, props_fn=None) -> None:
    w = PdfWriter()
    font = w._add_object(FONT)
    for i in range(pages):
        page = w.add_blank_page(595, 842)
        res = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        if xobjects_fn:
            res[NameObject("/XObject")] = xobjects_fn(w, i)
        if props_fn:
            res[NameObject("/Properties")] = props_fn(w, i)
        page[NameObject("/Resources")] = res
        cs = DecodedStreamObject()
        cs.set_data(content_fn(i).encode())
        page[NameObject("/Contents")] = w._add_object(cs)
        if annots_fn:
            page[NameObject("/Annots")] = annots_fn(w, i)
    with open(path, "wb") as f:
        w.write(f)


def _ops(path: Path, page: int = 0) -> bytes:
    return PdfReader(str(path)).pages[page].get_contents().get_data()


BODY = "BT /F1 12 Tf 72 700 Td (Body text page) Tj ET\n"


def test_scanned_with_repeated_logo(tmp: Path):
    """CamScanner 형태: 큰 스캔 이미지 + 모든 페이지에 같은 작은 로고 + 로고 위 링크."""
    shared = {}

    def xo(w, i):
        if "logo" not in shared:
            shared["logo"] = _image(w, 8, 0)
        return DictionaryObject({
            NameObject("/Scan"): _image(w, 16, 200 + i),
            NameObject("/Logo"): shared["logo"],
        })

    def annots(w, i):
        link = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Link"),
            NameObject("/Rect"): ArrayObject([FloatObject(v) for v in (500, 10, 580, 40)]),
        })
        other = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Link"),
            NameObject("/Rect"): ArrayObject([FloatObject(v) for v in (72, 600, 200, 620)]),
        })
        return ArrayObject([w._add_object(link), w._add_object(other)])

    src = tmp / "scan.pdf"
    _make_pdf(src, 3, lambda i: "q 560 0 0 790 17 52 cm /Scan Do Q q 80 0 0 30 500 10 cm /Logo Do Q",
              xobjects_fn=xo, annots_fn=annots)

    r = scan(str(src))
    auto = r.auto_selected
    assert len(auto) == 1 and auto[0].kind == CandidateKind.XOBJECT, r.candidates
    assert auto[0].page_indices == [0, 1, 2]
    out = remove_candidates(src, auto, tmp / "scan_out.pdf")

    for p in range(3):
        ops = _ops(out, p)
        assert b"/Scan Do" in ops and b"/Logo Do" not in ops
        annots = PdfReader(str(out)).pages[p]["/Annots"]
        assert len(annots) == 1, "본문 링크는 남고 로고 위 링크만 지워져야 함"
    assert scan(str(out)).candidates == []
    assert auto[0].details["links"] == 3 and auto[0].reason_args == {"pages": 3, "total": 3}


def test_single_page_overlay(tmp: Path):
    """1페이지짜리 스캔본: 반복이 없어도 스캔 위에 겹친 작은 로고는 자동 선택."""
    src = tmp / "single.pdf"
    _make_pdf(src, 1, lambda i: "q 560 0 0 790 17 52 cm /Scan Do Q q 80 0 0 30 500 10 cm /Logo Do Q",
              xobjects_fn=lambda w, i: DictionaryObject({
                  NameObject("/Scan"): _image(w, 16, 200),
                  NameObject("/Logo"): _image(w, 8, 0),
              }))
    r = scan(str(src))
    assert [c.reason_code for c in r.auto_selected] == ["overlay_small"]
    out = remove_candidates(src, r.auto_selected, tmp / "single_out.pdf")
    assert b"/Logo Do" not in _ops(out) and b"/Scan Do" in _ops(out)


def test_artifact_watermark(tmp: Path):
    """Acrobat 형태: /Artifact <</Subtype /Watermark>> 로 감싼 텍스트."""
    content = (
        BODY
        + "/Artifact <</Type /Pagination /Subtype /Watermark>> BDC "
        + "q BT /F1 60 Tf 0.9 g 150 400 Td (CONFIDENTIAL) Tj ET Q EMC\n"
        + "/Span <</ActualText (x)>> BDC BT /F1 12 Tf 72 650 Td (After) Tj ET EMC"
    )
    src = tmp / "artifact.pdf"
    _make_pdf(src, 2, lambda i: content)
    r = scan(str(src))
    assert [c.kind for c in r.auto_selected] == [CandidateKind.ARTIFACT]
    out = remove_candidates(src, r.auto_selected, tmp / "artifact_out.pdf")
    ops = _ops(out, 1)
    assert b"CONFIDENTIAL" not in ops
    assert b"Body text page" in ops and b"After" in ops


def test_ocg_watermark_layer(tmp: Path):
    """'Watermark' 이름의 레이어(OCG)로 들어간 워터마크."""
    def props(w, i):
        ocg = DictionaryObject({NameObject("/Type"): NameObject("/OCG")})
        from pypdf.generic import TextStringObject
        ocg[NameObject("/Name")] = TextStringObject("Watermark")
        return DictionaryObject({NameObject("/MC0"): w._add_object(ocg)})

    src = tmp / "ocg.pdf"
    _make_pdf(src, 1, lambda i: BODY + "/OC /MC0 BDC BT /F1 50 Tf 100 300 Td (DRAFT) Tj ET EMC", props_fn=props)
    r = scan(str(src))
    out = remove_candidates(src, r.auto_selected, tmp / "ocg_out.pdf")
    assert b"DRAFT" not in _ops(out) and b"Body text page" in _ops(out)


def test_watermark_annotation(tmp: Path):
    def annots(w, i):
        a = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Watermark"),
            NameObject("/Rect"): ArrayObject([FloatObject(v) for v in (0, 0, 595, 842)]),
        })
        return ArrayObject([w._add_object(a)])

    src = tmp / "annot.pdf"
    _make_pdf(src, 2, lambda i: BODY, annots_fn=annots)
    r = scan(str(src))
    assert [c.kind for c in r.auto_selected] == [CandidateKind.ANNOTATION]
    out = remove_candidates(src, r.auto_selected, tmp / "annot_out.pdf")
    assert all("/Annots" not in p for p in PdfReader(str(out)).pages)


def test_plain_document_has_no_candidates(tmp: Path):
    """워터마크 없는 일반 문서는 아무것도 잡지 않아야 한다."""
    src = tmp / "plain.pdf"
    _make_pdf(src, 3, lambda i: BODY)
    assert scan(str(src)).candidates == []


def test_encrypted_pdf_is_refused(tmp: Path):
    """보호가 걸린 PDF(권한 제한만 있어도)는 처리하지 않아야 한다."""
    from watermark_remover.core.pdfutil import PdfOpenError

    src = tmp / "plain_for_enc.pdf"
    _make_pdf(src, 1, lambda i: BODY)
    w = PdfWriter(clone_from=str(src))
    w.encrypt(user_password="", owner_password="owner", algorithm="RC4-128")
    enc = tmp / "enc.pdf"
    with open(enc, "wb") as f:
        w.write(f)
    try:
        scan(str(enc))
    except PdfOpenError as e:
        assert e.code == "encrypted"
    else:
        raise AssertionError("encrypted PDF was processed")


def test_i18n_strings_complete(tmp: Path):
    """한국어/영어 문장 키가 빠짐없이 짝을 이루는지, 모든 판단 근거 코드에 문장이 있는지."""
    from watermark_remover import i18n

    assert set(i18n.STRINGS["ko"]) == set(i18n.STRINGS["en"])
    for code in ("repeated_small", "overlay_small", "repeated_large", "overlay_large", "marked", "annotation"):
        for lang in i18n.LANGUAGES:
            assert f"reason_{code}" in i18n.STRINGS[lang]


def _run_all() -> int:
    failed = 0
    with tempfile.TemporaryDirectory() as d:
        for name, fn in list(globals().items()):
            if name.startswith("test_") and callable(fn):
                try:
                    fn(Path(d))
                    print(f"PASS {name}")
                except Exception as e:  # noqa: BLE001
                    failed += 1
                    print(f"FAIL {name}: {e!r}")
    return failed


# pytest용 tmp 고정
try:
    import pytest

    @pytest.fixture
    def tmp(tmp_path):
        return tmp_path
except ImportError:
    pass


if __name__ == "__main__":
    sys.exit(_run_all())
