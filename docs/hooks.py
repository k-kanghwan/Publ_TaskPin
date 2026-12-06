"""MkDocs hook: 앱 소스에서 읽어 도움말에 넣는 값 (손으로 옮겨 적지 않아 앱과 어긋나지 않는다)

  - {{ version }}          : version.py 의 VERSION
  - {{ shortcuts_table }}  : 설정창 단축키 그룹(ui/settings_dialog.SHORTCUT_GROUPS) + 기본 키
                             (manager/widget_config.DEFAULT_SHORTCUTS)으로 만든 표
  - 앱 아이콘(ico/01_original_navy-coral/icon.svg)을 assets/images/icon.svg 로 넣는다 (로고 / 파비콘)

앱 모듈을 import 하지 않고 소스를 ast 로 읽는다 - PySide6 / Windows 없이도 빌드된다.
"""

import ast
import os
import re

from mkdocs.structure.files import File

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON = os.path.join(ROOT, "ico", "01_original_navy-coral", "icon.svg")

# QKeySequence PortableText 의 키 이름 -> pymdownx.keys 이름
_KEY_NAMES = {
    "ctrl": "ctrl",
    "shift": "shift",
    "alt": "alt",
    "meta": "windows",
    "pgup": "page-up",
    "pgdown": "page-down",
    "return": "enter",
    "enter": "enter",
    "del": "delete",
    "delete": "delete",
    "ins": "insert",
    "esc": "escape",
    "up": "arrow-up",
    "down": "arrow-down",
    "left": "arrow-left",
    "right": "arrow-right",
    "space": "space",
    "home": "home",
    "end": "end",
    "tab": "tab",
    "backspace": "backspace",
    ",": "comma",
    ".": "period",
}


def _assigned_literal(path: str, name: str):
    """소스 파일에서 `name = <리터럴>` 의 값을 읽는다"""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        targets = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        for target in targets:
            if isinstance(target, ast.Name) and target.id == name:
                return ast.literal_eval(node.value)
    raise LookupError(f"{name} not found in {path}")


def version() -> str:
    with open(os.path.join(ROOT, "version.py"), encoding="utf-8") as f:
        match = re.search(r'^VERSION = "(.+)"', f.read(), re.MULTILINE)
    return match.group(1) if match else ""


def key_markup(portable: str) -> str:
    """ "Ctrl+Shift+PgUp" -> ++ctrl+shift+page-up++, "G, G" -> ++g++ ++g++ (이어 누르기)"""
    if not portable:
        return "(없음)"
    chords = []
    for chord in portable.split(", "):
        parts = []
        # "Ctrl++" 처럼 + 키 자체가 들어갈 수 있다
        tokens = chord.split("+") if chord != "+" else ["+"]
        if chord.endswith("++"):
            tokens = chord[:-2].split("+") + ["+"]
        for token in tokens:
            low = token.lower()
            if low in _KEY_NAMES:
                parts.append(_KEY_NAMES[low])
            elif re.fullmatch(r"f\d{1,2}", low) or re.fullmatch(r"[a-z0-9]", low):
                parts.append(low)
            else:
                parts.append(f'"{token}"')  # < > 같은 기호는 그대로 보여 준다
        chords.append("++" + "+".join(parts) + "++")
    return " ".join(chords)


def shortcuts_table() -> str:
    groups = _assigned_literal(
        os.path.join(ROOT, "ui", "settings_dialog.py"), "SHORTCUT_GROUPS"
    )
    defaults = _assigned_literal(
        os.path.join(ROOT, "manager", "widget_config.py"), "DEFAULT_SHORTCUTS"
    )
    list_keys = set(
        _assigned_literal(
            os.path.join(ROOT, "manager", "widget_config.py"), "LIST_SHORTCUTS"
        )
    )
    lines = []
    for group, rows in groups:
        lines += [f"### {group}", "", '<div class="tp-keys" markdown>', ""]
        lines += ["| 동작 | 기본 키 | 설명 |", "| --- | --- | --- |"]
        for action, title, subtitle in rows:
            where = " *(할 일 목록)*" if action in list_keys else ""
            lines.append(
                f"| {title}{where} | {key_markup(defaults.get(action, ''))} | {subtitle} |"
            )
        lines += ["", "</div>", ""]
    return "\n".join(lines)


def on_files(files, config):
    """앱 아이콘을 사이트에 넣는다 (docs/ 에 복사본을 두지 않게)"""
    if os.path.isfile(ICON):
        files.append(
            File(
                "assets/images/icon.svg",
                os.path.dirname(ICON),
                config["site_dir"],
                config["use_directory_urls"],
            )
        )
        # File 은 src_dir 안의 상대 경로로 원본을 찾는다 - 아이콘 파일 이름이 다르므로 직접 지정
        files.get_file_from_path("assets/images/icon.svg").abs_src_path = ICON
    return files


def on_page_markdown(markdown, page, config, files):
    if "{{ version }}" in markdown:
        markdown = markdown.replace("{{ version }}", version())
    if "{{ shortcuts_table }}" in markdown:
        markdown = markdown.replace("{{ shortcuts_table }}", shortcuts_table())
    return markdown
