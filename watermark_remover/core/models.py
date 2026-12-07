from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class CandidateKind(str, Enum):
    """워터마크 후보의 종류. 새 탐지 방식을 추가할 때 여기에 종류를 더한다."""

    XOBJECT = "xobject"          # 페이지 위에 따로 그려진 이미지/폼 객체 (예: CamScanner 로고)
    ARTIFACT = "artifact"        # /Artifact <</Subtype /Watermark>> 로 표시된 내용 (Acrobat 등)
    ANNOTATION = "annotation"    # /Subtype /Watermark 주석


@dataclass
class Placement:
    """후보가 한 페이지에서 그려지는 위치 (PDF 좌표, 단위 pt)."""

    page_index: int
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    area_ratio: float = 0.0      # 페이지 면적 대비 비율 (0~1)


@dataclass
class Candidate:
    """제거할 수 있는 워터마크 후보 하나."""

    id: str                      # 후보 식별자 (GUI/CLI에서 선택용)
    kind: CandidateKind
    key: str                     # 페이지 간 동일 객체 판별용 키 (내용 해시 등)
    placements: list[Placement] = field(default_factory=list)
    auto_selected: bool = False  # 워터마크일 가능성이 높아 기본으로 체크할지
    # 화면에 보여줄 문장은 코어가 만들지 않는다(언어별 문장은 i18n.py).
    # 코어는 "무엇을 찾았는지(details)"와 "왜 그렇게 판단했는지(reason_code)"만 넘긴다.
    details: dict = field(default_factory=dict)       # 예: {"subtype": "image", "w": 80, "h": 30, ...}
    reason_code: str = ""        # repeated_small | overlay_small | repeated_large | overlay_large | marked | annotation
    reason_args: dict = field(default_factory=dict)   # 예: {"pages": 4, "total": 4}

    # 제거 단계에서 사용하는 내부 정보: page_index -> 리소스 이름들 (예: {"/Im2"})
    resource_names: dict[int, set[str]] = field(default_factory=dict)
    # 워터마크 위에 겹쳐 있는 링크 주석: page_index -> /Annots 배열 안의 번호들
    # (예: CamScanner 로고를 누르면 앱 다운로드 페이지로 가는 투명 링크)
    linked_annots: dict[int, set[int]] = field(default_factory=dict)

    @property
    def page_indices(self) -> list[int]:
        return sorted({p.page_index for p in self.placements})


@dataclass
class ScanResult:
    path: str
    page_count: int
    candidates: list[Candidate]

    @property
    def auto_selected(self) -> list[Candidate]:
        return [c for c in self.candidates if c.auto_selected]
