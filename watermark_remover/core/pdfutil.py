"""PDF 내용 해석에 쓰는 작은 도우미들 (행렬 계산, 내용 스트림 읽기 등)."""

from __future__ import annotations

import hashlib
from typing import Iterable

from pypdf.generic import ContentStream, DictionaryObject

Matrix = tuple[float, float, float, float, float, float]
IDENTITY: Matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def mat_mul(m1: Matrix, m2: Matrix) -> Matrix:
    """PDF 규칙(행 벡터)의 행렬 곱 m1 × m2."""
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (
        a1 * a2 + b1 * c2,
        a1 * b2 + b1 * d2,
        c1 * a2 + d1 * c2,
        c1 * b2 + d1 * d2,
        e1 * a2 + f1 * c2 + e2,
        e1 * b2 + f1 * d2 + f2,
    )


def transform_bbox(m: Matrix, bbox: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    """bbox(x0, y0, x1, y1)를 행렬로 변환한 뒤 감싸는 사각형을 돌려준다."""
    x0, y0, x1, y1 = bbox
    a, b, c, d, e, f = m
    pts = [(x * a + y * c + e, x * b + y * d + f) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def to_matrix(values: Iterable) -> Matrix:
    v = [float(x) for x in values]
    if len(v) != 6:
        return IDENTITY
    return tuple(v)  # type: ignore[return-value]


def page_size(page) -> tuple[float, float]:
    box = page.cropbox or page.mediabox
    return float(box.width), float(box.height)


def content_operations(page, pdf) -> list[tuple[list, bytes]]:
    """페이지 내용 스트림을 (피연산자, 연산자) 목록으로 읽는다. 내용이 없으면 빈 목록."""
    contents = page.get_contents()
    if contents is None:
        return []
    return list(ContentStream(contents, pdf).operations)


def get_xobjects(page) -> DictionaryObject:
    res = page.get("/Resources")
    if res is None:
        return DictionaryObject()
    res = res.get_object()
    xo = res.get("/XObject")
    return xo.get_object() if xo is not None else DictionaryObject()


def get_properties(page) -> DictionaryObject:
    res = page.get("/Resources")
    if res is None:
        return DictionaryObject()
    props = res.get_object().get("/Properties")
    return props.get_object() if props is not None else DictionaryObject()


def stream_fingerprint(obj) -> str:
    """같은 그림/폼인지 판별하기 위한 지문. 원본(압축된) 바이트를 그대로 해시한다."""
    h = hashlib.sha1()
    for k in ("/Subtype", "/Width", "/Height", "/BBox"):
        h.update(repr(obj.get(k)).encode())
    raw = getattr(obj, "_data", None)
    if raw is None:
        raw = obj.get_data()
    h.update(raw)
    return h.hexdigest()[:16]


class PdfOpenError(Exception):
    """PDF 열기 오류. code: "open"(못 엶) | "encrypted"(암호). 문장은 i18n에서 만든다."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


def open_reader(path):
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(str(path))
    except (PdfReadError, OSError) as e:
        raise PdfOpenError("open", str(e)) from e
    if reader.is_encrypted:
        # 열기 암호든 권한 제한(소유자 암호)이든, 보호가 걸린 PDF는 처리하지 않는다.
        # 기술적 보호조치를 우회하지 않기 위한 의도적인 제한이다.
        raise PdfOpenError("encrypted")
    return reader
