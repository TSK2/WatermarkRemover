"""선택한 워터마크 후보를 PDF에서 제거한다.

원본 파일은 건드리지 않고 새 파일로 저장한다.
스캔 이미지 등 나머지 내용은 다시 압축하지 않으므로 화질 손실이 없다.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Iterable

from pypdf import PdfWriter
from pypdf.generic import ArrayObject, ContentStream, DictionaryObject, NameObject

from . import pdfutil as pu
from .detect import _is_watermark_marked
from .models import Candidate, CandidateKind


def default_output_path(src: str | Path, suffix: str = "_no_watermark") -> Path:
    """원본 옆에 겹치지 않는 출력 파일 이름을 만든다. 예: report_no_watermark.pdf"""
    src = Path(src)
    out = src.with_name(f"{src.stem}{suffix}{src.suffix}")
    i = 2
    while out.exists():
        out = src.with_name(f"{src.stem}{suffix} ({i}){src.suffix}")
        i += 1
    return out


def _filter_operations(ops, drop_names: set[str], drop_marked: bool, props) -> tuple[list, set[str]]:
    """내용 스트림에서 지울 그리기 명령을 걸러내고, 남은 XObject 사용 목록을 함께 돌려준다."""
    out = []
    used: set[str] = set()
    depth = 0             # BMC/BDC 중첩 깊이
    skip_until = None     # 이 깊이로 돌아올 때까지 건너뜀 (워터마크 표시 구간)

    for operands, op in ops:
        if op in (b"BMC", b"BDC"):
            if skip_until is None and drop_marked and op == b"BDC" and _is_watermark_marked(operands, props):
                skip_until = depth
            depth += 1
            if skip_until is not None:
                continue
        elif op == b"EMC":
            depth -= 1
            if skip_until is not None:
                if depth == skip_until:
                    skip_until = None
                continue
        elif skip_until is not None:
            continue
        elif op == b"Do" and operands:
            nm = str(operands[0])
            if nm in drop_names:
                continue
            used.add(nm)
        out.append((operands, op))
    return out, used


def _drop_unused_xobjects(page, names: set[str], used: set[str]) -> None:
    """더 이상 쓰이지 않는 XObject 이름을 이 페이지의 리소스에서만 뺀다.

    리소스 사전은 여러 페이지가 공유할 수 있어서, 원본을 고치지 않고 이 페이지용 사본을 만든다.
    """
    unused = {n for n in names if n not in used}
    if not unused or "/Resources" not in page:
        return
    res = DictionaryObject(page["/Resources"].get_object())
    xo = res.get("/XObject")
    if xo is None:
        return
    xo = xo.get_object()
    res[NameObject("/XObject")] = DictionaryObject({k: v for k, v in xo.items() if k not in unused})
    page[NameObject("/Resources")] = res


def remove_candidates(src: str | Path, candidates: Iterable[Candidate], dst: str | Path | None = None) -> Path:
    """선택한 후보들을 지운 PDF를 dst(없으면 원본 옆)에 저장하고 그 경로를 돌려준다."""
    src = Path(src)
    dst = Path(dst) if dst else default_output_path(src)
    candidates = list(candidates)

    reader = pu.open_reader(src)
    writer = PdfWriter(clone_from=reader)

    # 페이지별로 지울 것 정리
    drop_names: dict[int, set[str]] = {}
    drop_annot_idx: dict[int, set[int]] = {}
    marked_pages: set[int] = set()
    annot_pages: set[int] = set()
    for c in candidates:
        if c.kind == CandidateKind.XOBJECT:
            for p, names in c.resource_names.items():
                drop_names.setdefault(p, set()).update(names)
            for p, idxs in c.linked_annots.items():
                drop_annot_idx.setdefault(p, set()).update(idxs)
        elif c.kind == CandidateKind.ARTIFACT:
            marked_pages.update(c.page_indices)
        elif c.kind == CandidateKind.ANNOTATION:
            annot_pages.update(c.page_indices)

    for i, page in enumerate(writer.pages):
        names = drop_names.get(i, set())
        if names or i in marked_pages:
            contents = page.get_contents()
            if contents is not None:
                cs = ContentStream(contents, writer)
                new_ops, used = _filter_operations(cs.operations, names, i in marked_pages, pu.get_properties(page))
                cs.operations = new_ops
                page.replace_contents(cs)
                _drop_unused_xobjects(page, names, used)

        drop_idx = drop_annot_idx.get(i, set())
        if (i in annot_pages or drop_idx) and "/Annots" in page:
            annots = page["/Annots"].get_object()
            keep = [
                a for idx, a in enumerate(annots)
                if idx not in drop_idx
                and not (i in annot_pages and a.get_object().get("/Subtype") == "/Watermark")
            ]
            if keep:
                page[NameObject("/Annots")] = ArrayObject(keep)
            else:
                del page["/Annots"]

        if names or i in marked_pages:
            page.compress_content_streams()

    # 한 번 쓴 뒤 다시 복제하면 문서에서 닿지 않는 객체(지운 워터마크 이미지 등)가 빠진다
    buf = io.BytesIO()
    writer.write(buf)
    buf.seek(0)
    final = PdfWriter(clone_from=buf)
    final.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)

    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "wb") as f:
        final.write(f)
    return dst
