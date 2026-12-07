"""PyInstaller용 Windows 버전 정보 파일을 만든다 (exe 속성 → 자세히 탭에 표시되는 내용).

버전은 watermark_remover/__init__.py 한 곳에서만 관리한다.
사용: python packaging/make_version_file.py <출력경로>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from watermark_remover import __publisher__, __version__  # noqa: E402

nums = [int(x) for x in __version__.split(".")] + [0] * 4
v = tuple(nums[:4])
text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={v}, prodvers={v}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', '{__publisher__}'),
      StringStruct('FileDescription', 'Watermark Remover'),
      StringStruct('FileVersion', '{__version__}'),
      StringStruct('InternalName', 'WatermarkRemover'),
      StringStruct('LegalCopyright', '(c) 2026 {__publisher__}'),
      StringStruct('OriginalFilename', 'WatermarkRemover.exe'),
      StringStruct('ProductName', 'Watermark Remover'),
      StringStruct('ProductVersion', '{__version__}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
Path(sys.argv[1]).write_text(text, encoding="utf-8")
print(__version__)
