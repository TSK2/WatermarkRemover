"""실행 진입점.

- 인자 없음 / PDF 경로 하나만 (exe 아이콘에 파일을 끌어다 놓은 경우) → GUI
- scan / remove 명령 → CLI
"""

import sys


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] in ("scan", "remove", "-h", "--help"):
        from .cli import main as cli_main

        return cli_main(args)

    from .gui import run

    run(args[0] if args else None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
