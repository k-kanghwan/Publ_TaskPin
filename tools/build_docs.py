"""사용자 도움말 만들기: docs/<언어>/*.md -> build/help/<언어>/ (MkDocs Material, 오프라인용)

    python tools/build_docs.py            # 모든 언어 빌드
    python tools/build_docs.py --strict   # 깨진 링크 / 앵커가 있으면 실패
    python tools/build_docs.py --serve    # 미리보기 (기본 ko, --serve en 처럼 언어 지정)

- 언어는 docs/mkdocs.<언어>.yml 이 있는 것 (공통 설정은 docs/mkdocs.base.yml).
- offline 플러그인이 켜져 있어 결과 폴더를 file:// 로 열어도 검색이 된다. 앱은 이 폴더를 설치본의
  help/ 로 넣고(TaskPin.py 의 # nuitka-project:) 브라우저로 연다 (manager/help).
- build/help/index.html 은 브라우저 언어에 맞는 도움말로 넘겨 주는 첫 파일이다.
"""

import argparse
import glob
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(ROOT, "build", "help")
DEFAULT_LANG = "ko"

INDEX_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Task알림 도움말</title>
<script>
var langs = {langs};
var want = (navigator.language || "{default}").slice(0, 2).toLowerCase();
location.replace((langs.indexOf(want) >= 0 ? want : "{default}") + "/index.html");
</script>
<meta http-equiv="refresh" content="1; url={default}/index.html">
</head><body><a href="{default}/index.html">Task알림 도움말</a></body></html>
"""


def log(msg: str):
    print(f"[docs] {msg}", flush=True)


def languages() -> list[str]:
    found = []
    for path in sorted(glob.glob(os.path.join(DOCS, "mkdocs.*.yml"))):
        lang = os.path.basename(path).split(".")[1]
        if lang != "base":
            found.append(lang)
    # 기본 언어를 먼저
    return sorted(found, key=lambda lang: lang != DEFAULT_LANG)


def mkdocs(*args: str) -> int:
    # 한국어 Windows 콘솔(cp949)은 MkDocs / Material 이 찍는 기호(⚠ 등)를 못 써서 멈춘다
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    cmd = [sys.executable, "-m", "mkdocs", *args]
    return subprocess.run(cmd, cwd=ROOT, env=env, check=False).returncode


def build(strict: bool) -> int:
    langs = languages()
    if not langs:
        log("docs/mkdocs.<언어>.yml 이 없습니다.")
        return 1
    for lang in langs:
        log(f"빌드: {lang} -> build/help/{lang}")
        args = ["build", "--clean", "-f", os.path.join(DOCS, f"mkdocs.{lang}.yml")]
        if strict:
            args.append("--strict")
        code = mkdocs(*args)
        if code != 0:
            log(f"실패: {lang} (종료 코드 {code})")
            return code
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(INDEX_HTML.format(langs=langs, default=DEFAULT_LANG))
    log(f"완료: {OUT}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Task알림 사용자 도움말 빌드")
    parser.add_argument("--strict", action="store_true", help="경고가 있으면 실패")
    parser.add_argument(
        "--serve", nargs="?", const=DEFAULT_LANG, metavar="LANG", help="미리보기"
    )
    args = parser.parse_args()
    try:
        import material  # noqa: F401
    except ImportError:
        sys.exit(
            "[docs] mkdocs-material 이 없습니다. pip install -r requirements-dev.txt"
        )
    if args.serve:
        sys.exit(mkdocs("serve", "-f", os.path.join(DOCS, f"mkdocs.{args.serve}.yml")))
    sys.exit(build(args.strict))


if __name__ == "__main__":
    main()
