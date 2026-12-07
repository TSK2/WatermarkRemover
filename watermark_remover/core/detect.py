"""워터마크 후보 탐지.

PDF 안의 "그리기 명령"을 읽어서, 워터마크가 별도 객체로 얹혀 있는지 찾아낸다.
이미지 픽셀 자체에 박힌 워터마크는 여기서 찾지 않는다(2순위 기능에서 처리 예정).

탐지 규칙
1. XObject(이미지/폼)가 여러 페이지에 반복해서 그려지고, 페이지에서 차지하는 면적이 작으면 워터마크.
2. 한 페이지라도, 큰 스캔 이미지 위에 아주 작은 객체가 겹쳐 그려져 있으면 워터마크일 가능성이 높음.
3. /Artifact <</Subtype /Watermark>> 로 표시된 내용, "watermark" 이름의 레이어(OCG).
4. /Subtype /Watermark 주석.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from pypdf import PdfReader  # noqa: F401 (타입 힌트용)

from . import pdfutil as pu
from .models import Candidate, CandidateKind, Placement, ScanResult

# ---- 판정 기준 (필요하면 조정) ----
BACKGROUND_AREA = 0.5        # 페이지의 50% 이상을 덮는 그림은 "본문/스캔 이미지"로 본다
REPEAT_RATIO = 0.6           # 전체 페이지의 60% 이상에 반복되면 반복 객체로 본다
REPEAT_MAX_AREA = 0.25       # 반복 객체라도 페이지의 25% 이하일 때만 자동 선택
OVERLAY_MAX_AREA = 0.10      # 단일 페이지에서 스캔 위 겹침 객체는 10% 이하만 자동 선택


@dataclass
class _Draw:
    page_index: int
    res_name: str
    key: str
    subtype: str
    width_px: int | None
    bbox: tuple[float, float, float, float]
    area_ratio: float
    order: int


def _is_watermark_marked(operands, props_dict) -> bool:
    """BDC 연산이 워터마크 표시인지 확인한다."""
    if len(operands) < 2:
        return False
    tag, props = operands[0], operands[1]
    if isinstance(props, str) and props.startswith("/"):
        props = props_dict.get(props)
        props = props.get_object() if props is not None else None
    if props is None or not hasattr(props, "get"):
        return False
    if tag == "/Artifact" and props.get("/Subtype") == "/Watermark":
        return True
    if tag == "/OC":  # 레이어(OCG) 이름에 watermark가 들어있는 경우
        ocg_name = str(props.get("/Name", ""))
        return "watermark" in ocg_name.lower() or "워터마크" in ocg_name
    return False


def _walk_page(reader: PdfReader, page_index: int):
    """페이지의 XObject 그리기와 워터마크 표시 구간을 수집한다."""
    page = reader.pages[page_index]
    pw, ph = pu.page_size(page)
    page_area = max(pw * ph, 1.0)
    xobjects = pu.get_xobjects(page)
    props = pu.get_properties(page)

    draws: list[_Draw] = []
    has_marked_watermark = False
    ctm = pu.IDENTITY
    stack: list[pu.Matrix] = []

    for order, (operands, op) in enumerate(pu.content_operations(page, reader)):
        if op == b"q":
            stack.append(ctm)
        elif op == b"Q":
            ctm = stack.pop() if stack else pu.IDENTITY
        elif op == b"cm":
            ctm = pu.mat_mul(pu.to_matrix(operands), ctm)
        elif op == b"BDC":
            if _is_watermark_marked(operands, props):
                has_marked_watermark = True
        elif op == b"Do" and operands:
            res_name = str(operands[0])
            ref = xobjects.get(res_name)
            if ref is None:
                continue
            obj = ref.get_object()
            subtype = str(obj.get("/Subtype", ""))
            if subtype == "/Form":
                bbox = tuple(float(v) for v in obj.get("/BBox", [0, 0, 1, 1]))
                m = pu.mat_mul(pu.to_matrix(obj.get("/Matrix", pu.IDENTITY)), ctm)
            else:
                bbox = (0.0, 0.0, 1.0, 1.0)  # 이미지는 단위 정사각형에 그려진다
                m = ctm
            x0, y0, x1, y1 = pu.transform_bbox(m, bbox)  # type: ignore[arg-type]
            area = max(0.0, x1 - x0) * max(0.0, y1 - y0)
            draws.append(
                _Draw(
                    page_index=page_index,
                    res_name=res_name,
                    key=pu.stream_fingerprint(obj),
                    subtype=subtype,
                    width_px=int(obj["/Width"]) if "/Width" in obj else None,
                    bbox=(x0, y0, x1, y1),
                    area_ratio=min(area / page_area, 1.0),
                    order=order,
                )
            )

    watermark_annots = 0
    links: list[tuple[int, tuple[float, float, float, float]]] = []
    annots = page.get("/Annots", None)
    for idx, a in enumerate(annots.get_object() if annots is not None else []):
        a_obj = a.get_object()
        subtype = a_obj.get("/Subtype")
        if subtype == "/Watermark":
            watermark_annots += 1
        elif subtype == "/Link" and "/Rect" in a_obj:
            x0, y0, x1, y1 = (float(v) for v in a_obj["/Rect"])
            links.append((idx, (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))))

    return draws, has_marked_watermark, watermark_annots, links


def _mostly_inside(inner, outer, threshold: float = 0.6) -> bool:
    """inner 사각형의 threshold 이상이 outer 안에 들어가는지."""
    ix0, iy0 = max(inner[0], outer[0]), max(inner[1], outer[1])
    ix1, iy1 = min(inner[2], outer[2]), min(inner[3], outer[3])
    inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
    area = max(0.0, inner[2] - inner[0]) * max(0.0, inner[3] - inner[1])
    return area > 0 and inter / area >= threshold



def scan(path: str) -> ScanResult:
    """PDF를 분석해 워터마크 후보 목록을 돌려준다. 파일은 수정하지 않는다."""
    reader = pu.open_reader(path)
    n = len(reader.pages)

    groups: dict[str, list[_Draw]] = {}
    overlay_keys: set[str] = set()
    marked_pages: list[int] = []
    annot_pages: dict[int, int] = {}
    page_links: dict[int, list] = {}

    for i in range(n):
        draws, marked, wm_annots, links = _walk_page(reader, i)
        if marked:
            marked_pages.append(i)
        if wm_annots:
            annot_pages[i] = wm_annots
        page_links[i] = links

        # 큰 배경(스캔) 그림이 먼저 그려진 뒤 겹쳐지는 작은 객체를 기록
        bg_orders = [d.order for d in draws if d.area_ratio >= BACKGROUND_AREA]
        first_bg = min(bg_orders) if bg_orders else None
        for d in draws:
            if d.area_ratio >= BACKGROUND_AREA:
                continue  # 본문/스캔 이미지는 후보가 아님
            groups.setdefault(d.key, []).append(d)
            if first_bg is not None and d.order > first_bg:
                overlay_keys.add(d.key)

    candidates: list[Candidate] = []
    min_repeat = max(2, math.ceil(n * REPEAT_RATIO))

    for key, draws in groups.items():
        pages = {d.page_index for d in draws}
        max_area = max(d.area_ratio for d in draws)
        repeated = n >= 2 and len(pages) >= min_repeat
        overlay = key in overlay_keys

        if not (repeated or overlay):
            continue  # 평범한 본문 그림/아이콘은 목록에 올리지 않음

        # 판단 근거는 코드로만 남기고, 문장은 화면 언어에 맞게 i18n.py에서 만든다
        auto, code = False, ""
        if repeated and max_area <= REPEAT_MAX_AREA:
            auto, code = True, "repeated_small"
        elif overlay and max_area <= OVERLAY_MAX_AREA:
            auto, code = True, "overlay_small"
        elif repeated:
            code = "repeated_large"
        else:
            code = "overlay_large"

        res_names: dict[int, set[str]] = {}
        linked: dict[int, set[int]] = {}
        for d in draws:
            res_names.setdefault(d.page_index, set()).add(d.res_name)
            for idx, rect in page_links.get(d.page_index, []):
                if _mostly_inside(rect, d.bbox):
                    linked.setdefault(d.page_index, set()).add(idx)

        first = draws[0]
        x0, y0, x1, y1 = first.bbox
        candidates.append(
            Candidate(
                id=f"x{len(candidates) + 1}",
                kind=CandidateKind.XOBJECT,
                key=key,
                details={
                    "subtype": "image" if first.subtype == "/Image" else "form",
                    "w": round(x1 - x0), "h": round(y1 - y0), "x": round(x0), "y": round(y0),
                    "links": sum(len(v) for v in linked.values()),
                },
                linked_annots=linked,
                placements=[
                    Placement(d.page_index, d.bbox[0], d.bbox[1], d.bbox[2] - d.bbox[0], d.bbox[3] - d.bbox[1], d.area_ratio)
                    for d in draws
                ],
                auto_selected=auto,
                reason_code=code,
                reason_args={"pages": len(pages), "total": n},
                resource_names=res_names,
            )
        )

    if marked_pages:
        candidates.append(
            Candidate(
                id="a1",
                kind=CandidateKind.ARTIFACT,
                key="marked-watermark",
                placements=[Placement(i) for i in marked_pages],
                auto_selected=True,
                reason_code="marked",
            )
        )

    if annot_pages:
        candidates.append(
            Candidate(
                id="n1",
                kind=CandidateKind.ANNOTATION,
                key="watermark-annotation",
                details={"count": sum(annot_pages.values())},
                placements=[Placement(i) for i in annot_pages],
                auto_selected=True,
                reason_code="annotation",
            )
        )

    # 자동 선택 → 페이지 수 많은 순으로 정렬해서 보여준다
    candidates.sort(key=lambda c: (not c.auto_selected, -len(c.page_indices)))
    return ScanResult(path=path, page_count=n, candidates=candidates)
