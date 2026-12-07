"""사용자 설정(테마, 언어) 저장/불러오기. 작은 JSON 파일 하나.

언어 결정 순서
1. 설치 마법사에서 언어를 새로 골랐으면(설치 시각 stamp가 바뀜) → 그 언어
2. 앱 안에서 사용자가 고른 언어
3. 설치 마법사가 남긴 언어 (setup.ini)
4. 운영체제 표시 언어
"""

from __future__ import annotations

import configparser
import json

from . import osutil
from .i18n import LANGUAGES

DEFAULTS = {"theme": "system", "language": None, "installer_stamp": None}

# Inno Setup의 언어 이름 → 앱 언어 코드
_INSTALLER_LANG = {"korean": "ko", "english": "en"}


def _path():
    return osutil.config_dir() / "settings.json"


def load() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        return {**DEFAULTS, **data}
    except Exception:
        return dict(DEFAULTS)


def save(values: dict) -> None:
    try:
        p = _path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(values, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass  # 설정 저장 실패는 앱 사용에 지장이 없으므로 무시


def _installer_choice() -> tuple[str | None, str | None]:
    """설치 마법사가 {설치폴더}\\setup.ini에 남긴 (언어, 설치 시각)."""
    ini = osutil.app_dir() / "setup.ini"
    if not ini.exists():
        return None, None
    cp = configparser.ConfigParser()
    try:
        cp.read(ini, encoding="utf-8-sig")
        lang = _INSTALLER_LANG.get(cp.get("Setup", "Language", fallback="").lower())
        return lang, cp.get("Setup", "Stamp", fallback=None)
    except Exception:
        return None, None


def resolve_language(prefs: dict) -> str:
    inst_lang, stamp = _installer_choice()
    if inst_lang and stamp and stamp != prefs.get("installer_stamp"):
        # 새로 설치(또는 재설치)하면서 고른 언어가 이전 앱 내 선택보다 우선
        prefs["language"] = inst_lang
        prefs["installer_stamp"] = stamp
        save(prefs)
        return inst_lang
    if prefs.get("language") in LANGUAGES:
        return prefs["language"]
    return inst_lang or osutil.system_language()
