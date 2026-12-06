"""manager/help: 도움말 주제 -> 파일 / 앵커, 앵커로 넘겨 주는 임시 HTML"""

import os
import re

import pytest

from manager import help as help_docs

DOCS = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs")
_ANCHOR_RE = re.compile(r"\{#([\w-]+)")


def _anchors(md_path: str) -> set:
    with open(md_path, encoding="utf-8") as f:
        return set(_ANCHOR_RE.findall(f.read()))


@pytest.mark.parametrize("lang", help_docs.LANGS)
def test_topics_point_to_real_pages_and_anchors(lang):
    """앱이 여는 주제의 페이지 / 앵커가 docs/<언어>/*.md 에 있다 (문서 앵커를 바꾸면 여기서 걸린다)"""
    for topic in help_docs.TOPICS:
        page, anchor = help_docs.split_target(topic)
        md = os.path.join(DOCS, lang, page.replace(".html", ".md"))
        assert os.path.isfile(md), f"{topic}: {md}"
        if anchor:
            assert anchor in _anchors(md), f"{topic}: #{anchor} not in {md}"


def test_unknown_topic_opens_home():
    assert help_docs.split_target("no-such-topic") == ("index.html", "")


def _fake_help(tmp_path, lang="ko"):
    root = tmp_path / "help"
    (root / lang).mkdir(parents=True)
    for page in ("index.html", "settings.html", "task.html"):
        (root / lang / page).write_text("<html></html>", encoding="utf-8")
    return root


def test_page_path_and_missing_help(tmp_path, monkeypatch):
    monkeypatch.setattr(help_docs, "help_root", lambda: None)
    assert help_docs.page_path("task") is None
    assert help_docs.open_target("task", temp_dir=str(tmp_path)) is None

    root = _fake_help(tmp_path)
    monkeypatch.setattr(help_docs, "help_root", lambda: str(root))
    assert help_docs.page_path("task") == os.path.join(str(root), "ko", "task.html")
    # 없는 언어는 기본 언어로
    assert help_docs.page_path("task", "en") == os.path.join(
        str(root), "ko", "task.html"
    )


def test_open_target_without_anchor_is_the_page(tmp_path, monkeypatch):
    root = _fake_help(tmp_path)
    monkeypatch.setattr(help_docs, "help_root", lambda: str(root))
    assert help_docs.open_target("task", temp_dir=str(tmp_path)) == os.path.join(
        str(root), "ko", "task.html"
    )


def test_open_target_with_anchor_writes_redirect(tmp_path, monkeypatch):
    """Windows 가 file: 주소의 #앵커를 떨어뜨리므로 앵커가 있으면 넘겨 주는 HTML 을 연다"""
    root = _fake_help(tmp_path)
    monkeypatch.setattr(help_docs, "help_root", lambda: str(root))
    out = tmp_path / "temp"
    out.mkdir()
    target = help_docs.open_target("settings-snippets", temp_dir=str(out))
    assert target == os.path.join(str(out), help_docs.REDIRECT_NAME)
    with open(target, encoding="utf-8") as f:
        html = f.read()
    assert "settings.html#snippets" in html
    assert 'http-equiv="refresh"' in html


def test_redirect_html_escapes_url():
    html = help_docs.redirect_html('file:///C:/a"b/<x>.html#y')
    assert "<x>" not in html.split("<script>")[0]
    assert "&quot;" in html
