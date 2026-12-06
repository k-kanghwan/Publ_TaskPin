"""사용자 도움말 (docs/ 의 Markdown 을 MkDocs 로 만든 HTML) 위치

  - 설치본: 설치 폴더의 help/<언어>/ (Nuitka --include-data-dir 로 build/help 를 넣는다)
  - 소스 실행: 저장소의 build/help/<언어>/ (python tools/build_docs.py 로 만든다)

앱은 브라우저로 로컬 파일을 연다. Windows 는 file: 주소의 #앵커를 떨어뜨리고 여는 일이 있어,
앵커가 있으면 그 주소로 넘겨 주는 작은 HTML 을 임시 폴더에 만들어 그 파일을 연다 (redirect_file).

TOPICS 의 페이지 / 앵커는 docs/<언어>/*.md 의 파일 이름과 {#id} 이다 - 바꾸면 tests/test_help.py 가 알린다.
"""

import html
import json
import os
import pathlib
import tempfile

from manager import paths

LANGS = ("ko",)  # 도움말이 있는 언어 (docs/<언어>/)
DEFAULT_LANG = "ko"
BUNDLE_DIR = "help"  # 설치 폴더 안 도움말 폴더
SOURCE_DIR = os.path.join("build", "help")  # 소스 실행: tools/build_docs.py 출력
REDIRECT_NAME = "TaskPin-help.html"  # 앵커로 넘겨 주는 임시 파일

# 주제 -> "페이지.html" 또는 "페이지.html#앵커"
TOPICS = {
    "home": "index.html",
    "start": "start.html",
    "task": "task.html",
    "todo": "todo.html",
    "pages": "pages.html",
    "pages-pending": "pages.html#pending",
    "calendar": "calendar.html",
    "search": "search.html",
    "undo": "undo.html",
    "import-export": "import-export.html",
    "profiles": "profiles.html",
    "settings": "settings.html",
    "settings-shortcuts": "settings.html#shortcuts",
    "settings-snippets": "settings.html#snippets",
    "settings-appearance": "settings.html#appearance",
    "settings-pages": "settings.html#pages",
    "settings-application": "settings.html#application",
    "shortcuts": "shortcuts.html",
    "data": "data.html",
    "faq": "faq.html",
    "changelog": "changelog.html",
    "about": "about.html",
}


def help_root() -> str | None:
    """도움말 폴더 (언어 폴더들의 부모). 설치본 -> 소스 빌드 순으로 찾고 없으면 None"""
    for rel in (BUNDLE_DIR, SOURCE_DIR):
        folder = paths.resource_path(rel)
        if os.path.isfile(os.path.join(folder, DEFAULT_LANG, "index.html")):
            return folder
    return None


def split_target(topic: str) -> tuple[str, str]:
    """주제 -> (페이지 파일, 앵커). 모르는 주제는 첫 화면"""
    target = TOPICS.get(topic, TOPICS["home"])
    page, _, anchor = target.partition("#")
    return page, anchor


def page_path(topic: str, lang: str = DEFAULT_LANG) -> str | None:
    """주제의 HTML 파일 경로. 그 언어가 없으면 기본 언어, 도움말이 없으면 None"""
    root = help_root()
    if root is None:
        return None
    page, _anchor = split_target(topic)
    for code in (lang, DEFAULT_LANG):
        path = os.path.join(root, code, page)
        if os.path.isfile(path):
            return path
    return None


def redirect_html(url: str) -> str:
    """url 로 바로 넘겨 주는 HTML (자바스크립트를 꺼도 meta refresh 로 넘어간다)"""
    safe = html.escape(url, quote=True)
    return (
        "<!DOCTYPE html>\n"
        '<html><head><meta charset="utf-8">'
        f'<meta http-equiv="refresh" content="0; url={safe}">'
        f"<script>location.replace({json.dumps(url)});</script>"
        f'</head><body><a href="{safe}">Task알림 도움말</a></body></html>\n'
    )


def open_target(
    topic: str, lang: str = DEFAULT_LANG, temp_dir: str | None = None
) -> str | None:
    """브라우저로 열 파일 경로. 앵커가 있으면 그 앵커로 넘겨 주는 임시 HTML 을 만들어 돌려준다.
    도움말이 없으면 None (임시 파일을 쓸 수 없으면 앵커 없이 페이지를 연다)"""
    path = page_path(topic, lang)
    if path is None:
        return None
    _page, anchor = split_target(topic)
    if not anchor:
        return path
    url = pathlib.Path(path).as_uri() + "#" + anchor
    redirect = os.path.join(temp_dir or tempfile.gettempdir(), REDIRECT_NAME)
    try:
        with open(redirect, "w", encoding="utf-8") as f:
            f.write(redirect_html(url))
    except OSError:
        return path
    return redirect
