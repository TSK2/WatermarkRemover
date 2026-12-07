"""명령줄 실행.

  python -m watermark_remover scan  문서.pdf              # 후보만 확인
  python -m watermark_remover remove 문서.pdf              # 자동 선택된 후보 제거
  python -m watermark_remover remove 문서.pdf --ids x1,a1  # 원하는 후보만 제거
  python -m watermark_remover remove 문서.pdf --all -o 결과.pdf
"""

from __future__ import annotations

import argparse
import sys

from . import i18n, osutil
from .core import default_output_path, remove_candidates, scan
from .core.pdfutil import PdfOpenError
from .i18n import t


def _print_scan(result) -> None:
    print(t("cli_header", path=result.path, pages=result.page_count))
    if not result.candidates:
        print(t("cli_none"))
        return
    for c in result.candidates:
        mark = "[x]" if c.auto_selected else "[ ]"
        pages = ",".join(str(p + 1) for p in c.page_indices)
        print(t("cli_line", mark=mark, id=c.id, desc=i18n.describe(c), pages=pages, reason=i18n.reason(c)))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="watermark_remover", description="PDF 워터마크 제거기")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="워터마크 후보 확인")
    p_scan.add_argument("pdf")

    p_rm = sub.add_parser("remove", help="워터마크 제거 후 새 파일로 저장")
    p_rm.add_argument("pdf")
    p_rm.add_argument("-o", "--output", help="저장 경로 (기본: 원본이름_no_watermark.pdf)")
    g = p_rm.add_mutually_exclusive_group()
    g.add_argument("--ids", help="제거할 후보 id (쉼표 구분). 생략하면 자동 선택된 후보")
    g.add_argument("--all", action="store_true", help="모든 후보 제거")

    for sp in (p_scan, p_rm):
        sp.add_argument("--lang", choices=list(i18n.LANGUAGES), help="출력 언어 / output language (ko, en)")

    args = ap.parse_args(argv)
    i18n.set_language(args.lang or osutil.system_language())

    try:
        result = scan(args.pdf)
    except PdfOpenError as e:
        print(i18n.error_text(e), file=sys.stderr)
        return 2

    _print_scan(result)
    if args.cmd == "scan":
        return 0

    if args.all:
        chosen = result.candidates
    elif args.ids:
        wanted = {s.strip() for s in args.ids.split(",") if s.strip()}
        chosen = [c for c in result.candidates if c.id in wanted]
        missing = wanted - {c.id for c in chosen}
        if missing:
            print(t("cli_unknown_ids", ids=", ".join(sorted(missing))), file=sys.stderr)
            return 2
    else:
        chosen = result.auto_selected

    if not chosen:
        print(t("cli_nothing"))
        return 1

    out = remove_candidates(args.pdf, chosen, args.output or default_output_path(args.pdf))
    print(t("cli_saved", path=out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
