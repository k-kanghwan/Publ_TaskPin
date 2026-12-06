"""디버그 실행용 데이터: .debug_appdata 를 디버그 실행마다 처음 상태로 새로 만든다 (Qt 없음)

TASKPIN_DEBUG=1 실행(TaskPinApp)이 단일 인스턴스를 확인한 뒤, 설정 / 프로필을 읽기 전에 prepare() 를 부른다.
데이터 폴더(.debug_appdata\\TaskPin)를 통째로 비우고 다시 만든다 - 지난 디버그에서 체크 / 수정 / 삭제한 것,
만든 프로필, 바꾼 설정, 초기화 백업, 내보낸 파일이 모두 사라진다. 창 자리(KEEP_CONFIG_KEYS)만 이어 받는다.

  - 기본 프로필(SEED_PROFILE): 기능마다 "🧪 ..." TODO 페이지(PAGES - 맨 앞 "🧪 캘린더"가 처음 열림)
    + 진행 중인 Task(SEED_TASK) + 지난 Task(HISTORY_TASKS / CALENDAR_TASKS)
  - 두 번째 프로필(PROFILE_B): 프로필 바꾸기를 시험할 자기 할 일 / 리마인더 / Task
  - 설정: 실제 앱의 config.json(real_config_path - 읽기만 하고 쓰지 않음)에서 시작해 테마 · 단축키 · 태그 등을
    바꾸지 않는다. DEBUG_CONFIG(프로필 / 위젯 보이기)와 내보내기 폴더(데이터 폴더 안 EXPORT_FOLDER)만 덮어쓴다.
    실제 설정이 없거나 깨졌으면 widget_config 기본값. 디버그에서만 바꿀 설정은 .debug_appdata\\debug_config.json
    (USER_CONFIG, 지우지 않음)에 적으면 맨 나중에 덮어쓴다.

환경변수 TASKPIN_DEBUG_KEEP=1 이면 있던 데이터로 이어서 실행한다 (비어 있으면 만든다). tools/dev_run 이
저장 시 재시작에 붙인다 - 시험하던 상태가 코드를 저장할 때마다 사라지지 않게. VS Code "디버그 (데이터 유지)"
구성도 이 값으로 껐다 켜도 남는 것(마지막 프로필 / 페이지)을 시험한다.

    python tools/debug_seed.py   # 앱을 띄우지 않고 .debug_appdata 만 새로 만들기 (디버그 앱은 끄고)

페이지마다 맨 위에 "✅ 확인할 것"(빨간 태그) 체크리스트를 두고, 구분선 아래에 시험할 예제 데이터를 둔다.
기능을 추가 / 변경하면 알맞은 페이지의 체크리스트와 예제를 함께 고친다 (CLAUDE.md "디버그 데이터").
빌드에는 들어가지 않는다 - TaskPin.py 는 importlib 로 불러 Nuitka 가 따라가지 않는다.
"""

import glob
import json
import os
import shutil
import sys
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if __name__ == "__main__":  # python tools/debug_seed.py
    sys.path.insert(0, ROOT)

from manager import (
    db,
    os_win,
    paths,
    profiles,
    task_clock,
    task_store,
    todo_pages,
    todo_store,
    todo_trash,
    widget_config,
)

DEBUG_DIR = ".debug_appdata"
KEEP_ENV = "TASKPIN_DEBUG_KEEP"  # "1" 이면 있던 데이터로 이어서 (tools/dev_run 의 저장 시 재시작)
PREFIX = "🧪 "
CHECK_TITLE = "✅ 확인할 것"
CUSTOM_TAG = ("🧪검토", "#8e7cc3")  # 예제용 사용자 태그 (이름, 색)
DELETED_TAG = "custom-deleted0"  # 설정에 없는 사용자 태그 - 태그 없음으로 보여야 함
SEED_PROFILE = profiles.DEFAULT_NAME  # 예제 페이지를 넣는 프로필 (디버그 앱이 처음 여는 프로필)
SEED_TASK = "🧪 기본 프로필 업무"
# 프로필 바꾸기 시험용 두 번째 프로필 (이모지 / 공백이 든 파일 이름)
PROFILE_B = "🧪 프로필 B"
PROFILE_B_TASK = "🧪 B 프로필 업무"
EXPORT_FOLDER = "exports"  # 데이터 폴더 안 - 시험으로 내보낸 파일이 실제 폴더에 쌓이지 않게
# exports 에 넣는 가져오기 시험 파일 (IMPORT_SAMPLES: 파일 이름 -> 글자를 만드는 함수, fresh 가 쓴다)
IMPORT_SECTIONS = "가져오기 1 섹션.md"
IMPORT_INDENT = "가져오기 2 들여쓰기 오류.md"
IMPORT_LIST = "가져오기 3 목록.md"
# 설정은 실제 앱의 config.json(real_config_path, 읽기만)에서 시작한다 - 테마 · 단축키 · 태그 · 글꼴 · 크기 등을
# 디버그가 바꾸지 않는다. 디버그 데이터와 맞춰야 하는 아래 값만 덮어쓴다 (export_dir 는 데이터 폴더의 exports).
DEBUG_CONFIG = {
    "profile": SEED_PROFILE,  # 예제를 넣은 프로필 (실제 프로필 이름은 디버그에 없음)
    "visible": True,  # 실제 앱에서 위젯을 숨겨 두었어도 디버그 위젯은 보이게
}
# 실제 설정 대신 지난 디버그 실행에서 이어 받는 설정 - 실제 위젯 자리와 겹치지 않게
KEEP_CONFIG_KEYS = ("pos",)


def is_debug_data() -> bool:
    """데이터 폴더가 .debug_appdata 안인지 (실제 %APPDATA%\\TaskPin 에는 절대 쓰거나 지우지 않는다)"""
    parts = os.path.normcase(os_win.user_data_dir()).replace("\\", "/").split("/")
    return os.path.normcase(DEBUG_DIR) in parts


def real_config_path() -> str:
    """실제 앱의 설정 파일 (%APPDATA% 를 바꿔도 실제 위치) - 디버그 설정의 바탕으로 읽기만 한다"""
    return os.path.join(os_win.real_user_data_dir(), widget_config.CONFIG_NAME)


def _base_config():
    """디버그 설정의 바탕: 실제 설정의 알려진 키만 기본값 위에 (설정 가져오기와 같은 widget_config.read_import).
    실제 설정이 없거나 깨졌으면 기본값. (설정, 실제 설정을 읽었는지)"""
    real = widget_config.read_import(real_config_path())
    return (real, True) if real is not None else (widget_config.load_config(), False)


# 사용자가 디버그에서만 바꾸고 싶은 설정 - .debug_appdata 바로 아래라 실행마다 지우는 TaskPin 폴더 밖이고 git 에도
# 들어가지 않는다. config.json 과 같은 모양으로 바꿀 키만 적는다. appearance / shortcuts 같은 묶음은 적은 항목만
# 바꾼다. 알려진 키만 쓰므로 "_설명" 같은 키는 메모로 둘 수 있다.
USER_CONFIG = "debug_config.json"


def user_config_path() -> str:
    return os.path.join(os.path.dirname(os_win.user_data_dir()), USER_CONFIG)


def _user_overrides():
    """디버그 설정 파일(USER_CONFIG)의 알려진 키. 파일이 없으면 {}, 읽지 못하거나 깨졌으면 None"""
    try:
        with open(user_config_path(), "r", encoding="utf-8") as f:
            saved = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        return None
    if not isinstance(saved, dict):
        return None
    known = set(widget_config.DEFAULT_CONFIG) | set(widget_config.EXTRA_KEYS)
    return {key: value for key, value in saved.items() if key in known}


def _apply_overrides(cfg: dict, overrides: dict) -> None:
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(cfg.get(key), dict):
            cfg[key] = {**cfg[key], **value}  # 묶음은 적은 항목만
        else:
            cfg[key] = value


# ==================================================
# 페이지 내용
# ==================================================
# 노드: "글자" 또는 {"text", "done", "tag", "collapsed", "children", "fired", "snooze", "archive"}
#       / {"trash": [글자, ...]} (한 묶음으로 지운 할 일 - 삭제 이력)
def _token(dt: datetime) -> str:
    return todo_store.format_token(dt)


def _task_page(ctx):
    return [
        _check(
            f"좌패널에 진행 중인 Task '{SEED_TASK}' - 상세 업무가 3줄을 넘어 … + 툴팁 (세로 모드)",
            "가로 모드: 시작/종료 아래 '업무 이력'에 지난 Task 가 최신 순 (오늘 · 어제 · 11/26 (수) 머리줄)",
            "업무 이력 줄: 시각 · 업무명(길면 …) · 결과 - 완료 강조색 / 해제 경고색 / 지남 흐림,"
            " 마우스를 올리면 툴팁에 상세 업무",
            "업무 이력이 넘치면 스크롤(휠은 미끄러짐), 위젯 높이를 키우면 이력이 늘고 상세 업무는 그대로",
            "업무 이력은 회색 카드, 상세 업무는 강조색이 옅게 깔린 카드 (세로 모드 상세 업무도 같은 카드)",
            "두 카드 사이 선에 커서 → ↕ + 강조색 손잡이, 위로 끌면 상세 업무가 줄 단위로 커지고 이력이 줄어듦"
            " (이력은 캡션 + 한 줄까지만), 아래로 끌면 1줄까지",
            "끈 높이는 놓으면 저장 - VS Code '디버그 (데이터 유지)'로 다시 켜도 그대로, 선 더블클릭 → 3줄",
            "우클릭 '위치/크기 잠금' → 선을 끌 수 없음 (커서 기본)",
            "상세 업무가 없는 Task / Task 없음 → 선과 상세 업무 카드가 사라지고 이력이 아래까지",
            "[완료] / [해제] 하면 내린 Task 가 이력 맨 위로 (진행 중인 Task 는 이력에 없음)",
            "설정 Application 'Task' → 업무 이력 '끔' → 이력란·선이 사라지고 상세 업무 카드는 내용만큼 아래에,"
            " 10개 → 바로 10개만",
            f"세로 모드에서는 업무 이력 없음 / '{PROFILE_B}'로 바꾸면 '지난 Task가 없습니다'",
            "다음 15분 단위 시각(종료)이 지나면 남은시간이 +초과, 'Task 종료' 트레이 알림 1번",
            "[수정](R) → 'Task 수정' 제목, 종료를 미래로 바꾸면 종료 알림을 다시 받음",
            "[해제] 확인 버튼이 경고색 / [완료](C) 확인 창에 남은시간 표시 → 내리면 버튼이 '등록'으로",
            "[등록](E) 창에서 업무명을 비우면 확인 버튼이 꺼지고, Enter 를 누르면 경고 테두리",
            "업무명에 한글 입력 (조합 중인 글자도 확인 때 들어감), :rocket: → 🚀, Ctrl+Z 로 되돌아감",
            "시작 기본값 = 지금을 15분 단위로 올린 값 (06:36 → 06:45)",
            "상세 업무 칸 Enter = 줄바꿈, Ctrl+Enter = 확인 (어느 칸에서든)",
            "등록 창은 다른 앱을 눌러도 닫히지 않음 (취소 · Esc · 확인으로만)",
            "등록 창을 확인 없이 닫고 다시 [등록] → 업무명·상세가 남아 있음",
            "등록 창이 떠 있는 동안 위젯 클릭 → 등록 창이 앞으로, 위젯은 끌어 옮기기만",
            "위젯을 끌어 옮기면 열린 등록 창이 따라옴",
            "사용자 이름 더블클릭 편집 (좌패널에서 편집되는 곳은 여기뿐)",
            "위젯 버튼을 눌러도 글자 둘레에 점선 포커스 표시가 없음",
            "우클릭 '항상 위에 보이기' 켬 → 다른 앱을 눌러도 위젯이 위에 남음 (깜빡임 없음)",
            "'항상 위에 보이기' 끔 → 다른 앱을 누르면 바탕화면 층으로 내려감",
            "'항상 위에 보이기' 끔 상태에서 [등록] 창을 연 채 다른 앱 클릭 → 위젯·등록 창이 위에 남음,"
            " 창을 닫고 다른 앱을 누르면 바탕화면 층으로",
            "'항상 위에 보이기' 끔 상태에서 우클릭 내보내기 → 파일 창이 떠 있는 동안 위젯이 위에 남음",
            "우클릭 가로/세로 모드, 위치/크기 잠금(핸들 꺼짐), 위젯 숨기기 → 트레이로 다시 보이기",
            "하단 핸들 = 높이, 우측 핸들 = 폭 (모드마다 따로 저장)",
            "앱을 한 번 더 실행 → 경고 없이 기존 위젯이 앞으로 (디버그 데이터도 그대로)",
        ),
    ]


def _tree_page(ctx):
    return [
        _check(
            "꺾쇠(› / ⌄)로 접기·펼치기, ← → 키도 같음 (펼친 상위에서 ← = 접기, 아니면 상위로)",
            "우클릭 모두 접기 / 모두 펼치기",
            "'구현'을 펼치면 하위 마지막 행까지 보이게 스크롤",
            "하위 가이드 선이 꺾쇠 가운데에서 이어짐 (설정 '하위 가이드 선')",
            "형제 2 를 고르고 > → 형제 1 의 하위로, < → 다시 형제로",
            "행 가운데에 끌어 놓기 = 하위, 위/아래 1/3 = 그 자리 / Ctrl 누른 채 놓기 = 복사 (+ 배지)",
            "접힌 '구현 (접힘)' 가운데에 끌어 놓기 → 펼쳐지며 하위 맨 뒤로",
            "'완료된 상위' 하위 하나를 해제 → 상위도 해제 / 상위 체크 → 하위 모두 완료",
            "상위 삭제 → 하위가 한 단계 올라감",
            "클릭 / Ctrl+클릭 / Shift+클릭 선택, Space 로 모두 완료·해제",
            "G, G / Shift+G / Home / End 로 맨 위·맨 아래",
            "행을 고르고 메뉴 키 · Shift+F10 → 그 행 바로 아래에 우클릭 메뉴",
            "선택한 채 입력칸(A)에 입력 → 고른 항목의 하위 맨 뒤로 추가",
        ),
        "---",
        {
            "text": "프로젝트 A",
            "children": [
                {
                    "text": "설계",
                    "children": [
                        {"text": "화면 스케치", "children": ["4단계 깊이 항목"]},
                        "DB 스키마",
                    ],
                },
                {
                    "text": "구현 (접힘)",
                    "collapsed": True,
                    "children": [f"구현 하위 {n}" for n in range(1, 13)],
                },
                "배포",
            ],
        },
        {
            "text": "완료된 상위",
            "done": True,
            "children": [
                {"text": "완료된 하위 1", "done": True},
                {"text": "완료된 하위 2", "done": True},
            ],
        },
        *[f"형제 {n}" for n in range(1, 6)],
    ]


def _display_page(ctx):
    return [
        _check(
            "태그마다 체크박스 왼쪽 세로 막대 색이 다름, '태그 없음'은 막대 자리만 비움",
            "여러 개 고르고 우클릭 → 태그: 같은 태그면 그 칸에 강조색 테두리",
            "태그 메뉴 '태그 추가…'로 사용자 태그 추가, 설정 Appearance 'TODO 태그'에서 이름·색 변경·삭제",
            "지운 사용자 태그 항목은 태그 없음으로 보임",
            "구분선은 더블클릭·F2 로 수정되지 않음, 하위로 끌어 넣을 수 없음",
            "우클릭 '아래에 구분선 추가'",
            "입력칸에서 Win+. 이모지 패널로 🚀 입력",
            "설정: 완료 항목 취소선 / 행 구분선 / 하위 가이드 선 켜고 끄기",
            "설정: 추천 테마·배경색을 바꾸면 글자색이 배경 색조를 띠고 읽을 수 있게 유지",
        ),
        "---",
        *[{"text": f"태그 {tag}", "tag": tag} for tag in todo_store.TAGS],
        {"text": f"사용자 태그 {CUSTOM_TAG[0]}", "tag": ctx.custom_tag()},
        {"text": "지운 사용자 태그 (태그 없음으로 보임)", "tag": DELETED_TAG},
        "태그 없음",
        "-----",
        {"text": "완료 항목 (취소선)", "done": True},
        "이모지 🚀 🐛 ✅ 💡 👍🏽 👨‍👩‍👧",
        "<b>꺾쇠</b> & 특수문자 <script> 가 글자 그대로 보임",
        (
            "아주 긴 할 일: 위젯 폭을 넘으면 여러 줄로 감싸져야 하고, 세로 모드에서 깊은 레벨이어도"
            " 글자가 잘리지 않고 다음 줄로 이어지는지 확인하는 예제 문장입니다."
        ),
    ]


def _reminder_page(ctx):
    now = ctx.now.replace(second=0, microsecond=0)
    overdue = now - timedelta(hours=2)
    # 자정 무렵이면 오늘 23:50 이 이미 지났으므로 5분 뒤로
    today = max(now.replace(hour=23, minute=50), now + timedelta(minutes=5))
    return [
        _check(
            "실행하고 약 2분 뒤 '곧 알림' 팝업 3개가 우측 상단에 쌓임 → 나중에 알림 / 완료 버튼",
            "가운데 팝업의 글자 부분 클릭 → 위젯이 열리고 그 할 일로 넘어가 행이 두 번 깜빡임,"
            " 그 팝업만 닫히고 아래 팝업이 위로 미끄러져 올라옴 (맨 위 팝업은 그대로)",
            "위젯을 숨긴 채(우클릭 위젯 숨기기) 팝업 클릭 → 위젯이 다시 보이며 그 할 일로",
            "맨 앞 고정 칩 '미완료'(알람 시계) → 모든 페이지의 날짜 있는 미완료가 시각 순, 행 끝에 '· 페이지 이름'",
            "미완료에서 체크 → 목록에서 빠짐 / 더블클릭 수정·태그·삭제는 됨 / 입력칸은 꺼짐",
            "미완료에서 드래그·잘라내기·붙여넣기·< >·구분선 추가·페이지로 이동은 안 됨 (메뉴도 꺼짐)",
            "미완료 행 우클릭 '원래 페이지에서 보기' → 그 페이지로 넘어가 접힌 상위가 펴지고 깜빡임",
            "미완료 칩 숫자 = 모은 할 일 수, 칩 우클릭 이름 바꾸기·옮기기·삭제는 꺼짐",
            "Ctrl+F → [전체][오늘][지연][예정] 칩 개수와 거른 목록",
            "검색 '사과 주스' → 두 단어가 모두 든 항목만, 맞는 글자 노란 배경이 2초 뒤 사라짐",
            "검색 'apple' → 대소문자 없이 'Apple' 도 맞음, 상위는 흐리게 함께 보임",
            "검색어를 둔 채 페이지를 넘기면 새 페이지에서 다시 거름 / 거르는 중에 할 일 추가 → 전체 보기로",
            "Esc → 검색어 지움, 한 번 더 Esc → 검색 줄 닫힘",
            "입력칸에 '(@' 입력 → 리마인더 날짜·시각 고르기 창",
            "리마인더 행 시각 앞의 알람 시계 아이콘: 지났으면 경고색, 완료면 흐림",
            "설정: 리마인더 알림 창 폭·글자 배율 → 미리보기와 실제 팝업 크기가 같음",
        ),
        "---",
        {
            "text": f"지연된 리마인더 {_token(overdue)}",
            "fired": todo_store.due_key(overdue.astimezone()),
        },
        f"오늘 남은 리마인더 {_token(today)}",
        f"예정 리마인더 (모레) {_token(now + timedelta(days=2))}",
        f"곧 알림 1 (2분 뒤) {_token(now + timedelta(minutes=2))}",
        f"곧 알림 2 (2분 뒤) {_token(now + timedelta(minutes=2))}",
        {
            "text": "접힌 상위 (미완료 → 원래 페이지에서 보기)",
            "collapsed": True,
            "children": [f"곧 알림 3 (2분 뒤, 접힌 하위) {_token(now + timedelta(minutes=2))}"],
        },
        {
            "text": f"나중에 알림으로 미룬 항목 {_token(overdue)}",
            "snooze": now + timedelta(minutes=30),
        },
        {"text": f"완료된 리마인더 {_token(overdue)}", "done": True},
        "사과 주스 사기",
        "사과 깎기",
        "바나나 주스",
        {"text": "과일 목록", "children": ["Apple pie 레시피", "apple 소문자"]},
    ]


def _edit_page(ctx):
    return [
        _check(
            "더블클릭 / F2 / Enter 로 그 자리 수정, 끝나면 ↑↓로 이어서 이동",
            "Ctrl+C → 다른 행에 Ctrl+V: 사본, 레벨을 지킴 (깊으면 한 단계 아래까지)",
            "Ctrl+X → 흐리게 → 다른 페이지에서 Ctrl+V 로 옮김 (Esc 로 취소)",
            "복사한 뒤 메모장에 붙여넣기 → Markdown 체크리스트 (- [ ], 2칸 들여쓰기, ---)",
            "Del / ✕ → 확인 창 '다시 묻지 않음' (설정 Application 에서 다시 켬, 안내에 Ctrl+Z), 지운 뒤 그 자리 행이 골라져 이어서 Del",
            "여러 개 고른 채 고른 행에서 우클릭 → 선택이 그대로라 태그·삭제가 한꺼번에",
            "우클릭 '삭제 이력' → '지운 예제' 묶음 되돌리기 (상위·자리 복원)",
            "우클릭 '완료 항목 정리 → 선택 항목' → 고른 완료 항목(하위 포함)만 보관으로",
            "'완료 항목 정리 → 이 페이지' → 이 페이지 완료 항목만 / 메뉴 괄호 안 개수",
            "'완료 항목 정리 → 모든 페이지…' → 경고색 확인 창에 '모든 페이지'·개수·페이지별 개수",
            "우클릭 내보내기 → 현재 페이지 (.md, 페이지 이름이 제목·파일명에, 기본 폴더는 디버그 데이터의 exports)",
            "내보내기 → 전체 페이지 → 페이지마다 '## 이름' 섹션 (TaskPin-TODO-전체-날짜.md)",
            "내보내기 → 보관 항목 전체 / 미완료 페이지에서 현재 페이지 → 원래 페이지별 섹션",
            f"우클릭 가져오기 → 섹션마다 페이지로 → exports 의 '{IMPORT_SECTIONS}' → 확인 창 → 새 페이지 3장 ('섹션 예제' / '업무' / '개인'), 할 일 없는 '## 빈 섹션'은 페이지 없음",
            f"'{IMPORT_SECTIONS}'를 한 페이지로 → 새 페이지 '섹션 예제' 한 장에 모두 (섹션 제목은 무시), 지난 리마인더는 팝업 없이 지연(빨간 시각)",
            "섹션 예제의 '완료 상위'(아래 미완료 하위) → 상위는 미완료로 들어옴",
            f"가져오기 → 한 페이지로 → '{IMPORT_INDENT}' → 항목 글자의 '→ N단계'와 실제 레벨이 같음 (1칸·3칸·8칸·탭이 섞여도 바로 위의 덜 들여쓴 항목이 상위)",
            f"'{IMPORT_INDENT}'의 '-[ ]'(기호 뒤 띄어쓰기 없음)·빈 체크박스 줄은 들어오지 않음, 구분선 아래 들여쓴 줄은 최상위",
            f"가져오기 → 한 페이지로 → '{IMPORT_LIST}' → 체크박스 없는 -·*·+·1.·1) 목록이 미완료 할 일로, 인용·글자 줄은 건너뜀",
            "이 페이지를 내보내기 → 현재 페이지 → 그 파일을 다시 가져오기 → 같은 목록, 페이지 이름은 제목에서 (🧪 편집·이력)",
            "가져온 페이지는 페이지 삭제로 되돌림 (할 일은 삭제 이력으로)",
            "여러 개 고르고 우클릭 '페이지로 이동' → 대상 페이지 최상위 맨 뒤로",
        ),
        "---",
        {
            "text": "복사할 상위",
            "children": [{"text": "하위 A", "children": ["하위 A-1"]}, "하위 B"],
        },
        {"text": "붙여넣을 자리", "children": ["깊은 하위"]},
        {"text": "정리할 완료 항목 1", "done": True},
        {"text": "정리할 완료 항목 2", "done": True},
        {
            "text": "보관된 상위 (내보내기 '보관 항목')",
            "done": True,
            "archive": True,
            "children": [{"text": "보관된 하위", "done": True, "archive": True}],
        },
        {"trash": ["지운 예제 1", "지운 예제 2"]},
    ]


def _page_settings_page(ctx):
    return [
        _check(
            "페이지 칩이 넘침 → 지금 페이지가 보이게 밀리고 잘린 끝이 흐림",
            "칩 클릭 / Ctrl+PgUp·PgDown 으로 넘기기 (끝에서 멈춤) - 칩 줄 위 휠은 페이지가 아니라 칩 줄 스크롤",
            "Ctrl+Shift+PgUp → 맨 앞 '미완료', Ctrl+Shift+PgDown → 맨 뒤 페이지",
            "Ctrl+T → 맨 뒤에 새 페이지를 만들고 넘어감 (입력칸에서 쳐도 됨)",
            "F5 → 페이지 바로가기 창: 한글 검색(조합 중에도 거름) · ↑↓ · Enter 이동 · Esc 닫기, 클릭 이동",
            "칩 우클릭 '페이지 바로가기' → 모든 페이지(지금 페이지 체크, 할 일 수) 중 골라 이동",
            "칩 더블클릭 이름 바꾸기에서 ':idea:' → 💡 로 바뀜",
            "'미완료' 칩은 끌리지 않고, 다른 칩을 끌어도 그 앞으로 못 감",
            "칩을 끌어 순서 바꾸기 (Esc 로 취소), 칩 더블클릭으로 이름 바꾸기",
            "칩 뒤 숫자 = 체크 안 한 할 일 수 (설정 '페이지 할 일 수' - 하위 포함 / 최상위만, 구분선 제외)",
            "우클릭 새 페이지 / 앞·뒤로 옮기기 / 삭제 (남은 할 일은 삭제 이력으로)",
            "설정 페이지 표시 위치: 위 / 아래 / 왼쪽 / 오른쪽 (왼쪽·오른쪽은 점만)",
            "설정창(Ctrl+,)을 닫았다 열면 마지막 탭부터",
            "추천 테마 드롭다운, 강조색·배경색, 투명도 슬라이더 + '글자도 함께 투명'",
            ("좌패널 헤더 이름과 프로필 칩 사이 작은 슬라이더를 끔 → 배경이 바로 비침, 툴팁에 '투명도 N%',"
            " 휠 한 칸 5%, 설정창을 연 채 끌면 Appearance 투명도도 같은 값 (반대로도), 다시 실행해도 유지"),
            "드롭다운·슬라이더 위에서 휠 → 값이 바뀌지 않고 페이지만 스크롤",
            "폰트, 좌·우패널 글자 배율",
            "단축키 바꾸기: 두 키(G, G), 겹침 검사, ↶ 되돌리기 (페이지 그룹: 첫·마지막·새 페이지·바로가기)",
            "Snippets 탭에서 :트리거: 추가 → 할 일 입력에서 바뀜",
            "Application: 되돌릴 수 있는 삭제 수 (앱 아이콘은 디버그에서 늘 라임색 - 설치본에서 확인)",
            "설치본에서 확인: 앱을 켠 채 새 설치본 실행 → 준비 화면에 '종료했다가 다시 실행' 안내 → [설치] 때"
            " 앱이 트레이에서 사라지고 설치 뒤 저절로 다시 켜짐 (설정·할 일 그대로, /SILENT 도 같음)",
            "설정 내보내기 → 값 바꾸기 → 가져오기 → 원래대로",
            "모든 데이터 초기화 (문구 입력해야 확인 켜짐) → 지금 프로필만 '페이지 1'로",
            "설정 · 단축키 · 태그가 실제 앱 설정 그대로 (체크리스트의 키는 기본 단축키 기준)",
            "설정·할 일을 바꾸고 트레이 '종료' → 디버그를 다시 실행(F5) → 설정은 실제 앱 설정으로, 할 일은 예제로"
            " (위젯 자리만 그대로) / 실제 앱의 설정은 바뀌지 않음",
        ),
    ]


def _profile_page(ctx):
    return [
        _check(
            "좌패널 우클릭 → '프로필 · 기본': 목록(지금 프로필 체크) · 새 프로필 · 다른 이름으로 저장"
            " · 이름 바꾸기 · 삭제 ('프로필 폴더 열기'는 없음 - 설정 Application '데이터'에만)",
            "프로필이 둘 이상이면 이름 오른쪽에 프로필 칩 → 클릭하면 같은 메뉴, 트레이 툴팁에도 프로필 이름",
            f"'{PROFILE_B}'로 바꾸기 → 할 일 · 페이지 · 좌패널 Task('{SEED_TASK}' → '{PROFILE_B_TASK}')가"
            " 그 프로필 것으로",
            "다시 '기본'으로 → 마지막으로 보던 페이지가 열림 (페이지는 프로필마다 기억)",
            "할 일을 고치는 중(F2)에 프로필 칩 클릭 → 고친 글자가 원래 프로필에 저장됨",
            "할 일 복사(Ctrl+C) → 다른 프로필로 바꿔 붙여넣기(Ctrl+V) 됨 / 잘라내기(Ctrl+X)는 바꾸면 풀림",
            '새 프로필… → 이름에 \\ / : * ? " < > | 나 CON, 같은 이름(대소문자 무시)이면 빨간 안내 + 확인 꺼짐',
            "새 프로필 → '페이지 1'만 있는 빈 목록, Task 없음 (설정 · 태그 · 단축키는 그대로), 한 장이라 페이지 삭제 꺼짐",
            "다른 이름으로 저장… → 지금 내용 그대로인 새 프로필로 바뀜, 원래 프로필도 목록에 남음",
            "이름 바꾸기 → 설정 Application '데이터' → 프로필 폴더 열기로 파일 이름(이름.db)도 바뀐 것 확인,"
            " 대소문자만 바꾸기도 됨",
            "삭제… → '프로필 삭제'를 입력해야 켜짐, 지우면 목록 앞 프로필로 / 하나만 남으면 삭제 꺼짐",
            "프로필 폴더에 .db 를 복사해 넣으면 메뉴에 바로 보임, 텍스트 파일을 x.db 로 넣고 고르면 '열지 못했습니다'",
            "설정 → Application '모든 데이터 초기화' 설명에 지금 프로필 이름, 초기화해도 다른 프로필은 그대로",
            "트레이 '종료' 뒤 VS Code '디버그 (데이터 유지)'로 실행 → 마지막으로 연 프로필 · 페이지로 시작",
            f"그냥 디버그를 다시 실행하면 만든 프로필은 사라지고 지운 '{PROFILE_B}'는 다시 생김",
        ),
    ]


def _profile_b_page(ctx):
    now = ctx.now.replace(second=0, microsecond=0)
    return [
        _check(
            f"이 목록 · 페이지 · 좌패널 Task('{PROFILE_B_TASK}')는 '{PROFILE_B}' 프로필에만 있음",
            "헤더 오른쪽 프로필 칩 클릭 → '기본'으로 돌아가기",
            "아래 리마인더는 이 프로필을 연 동안에만 알림 (다른 프로필에서는 울리지 않음)",
            "'기본'에서 복사(Ctrl+C)한 할 일을 여기에 붙여넣기(Ctrl+V)",
        ),
        "---",
        f"B 프로필 리마인더 (3분 뒤) {_token(now + timedelta(minutes=3))}",
        {"text": "B 프로필 할 일", "children": ["B 프로필 하위"]},
    ]


def _bulk_page(ctx):
    nodes = []
    for n in range(1, 121):
        if n % 10 == 0:
            nodes.append(
                {
                    "text": f"대량 {n:03d} (하위 3)",
                    "collapsed": n % 20 == 0,
                    "children": [f"대량 {n:03d}-{k}" for k in range(1, 4)],
                }
            )
        else:
            nodes.append({"text": f"대량 {n:03d}", "done": n % 7 == 0})
    return [
        _check(
            "이 페이지로 처음 넘길 때·돌아올 때 끊김 없이 빠름",
            "↑↓ 길게 눌러 끝까지 이동, 화면 밖 행이 보이게 스크롤",
            "모두 접기 / 모두 펼치기 반응 속도",
            "행을 끌어 목록 위·아래 끝에 대면 계속 스크롤 (끄는 중에 휠도 됨)",
            "휠 → 목록이 페이지 칩 줄처럼 미끄러지듯 스크롤, 빠르게 여러 번 굴리면 끊기지 않고 이어짐",
            "PgUp / PgDn(목록 포커스) → 한 화면씩 미끄러짐 / 스크롤바 끌기·트랙 클릭은 바로",
            "휠로 미끄러지는 중에 ↓ → 고른 행이 화면에 남음 (남은 미끄러짐에 밀리지 않음)",
            "휠로 미끄러지는 중에 Ctrl+PgDn 으로 페이지 넘김 → 새 페이지가 엉뚱하게 스크롤되지 않음",
        ),
        "---",
        *nodes,
    ]


def _help_page(ctx):
    """v0.1.44 도움말 묶음 - 앱 안 도움말 진입점 · 정보 창 · 사용자 문구 정리"""
    return [
        _check(
            {
                "text": "1. 도움말 열기",
                "children": [
                    "먼저 python tools/build_docs.py (안 만들었으면 F1 → 트레이에 '도움말을 아직 만들지 않았습니다' 안내)",
                    "위젯을 누르고 F1 → 브라우저에 도움말 처음 화면",
                    "캘린더 페이지에서 F1 → '캘린더' 도움말, 미완료 페이지에서 F1 → 페이지 도움말의 '미완료 페이지' 절",
                    "Task 영역 우클릭 → '설정' 아래 '도움말' · '정보' (도움말 / 정보 아이콘)",
                    "설정창 왼쪽 아래 '? 도움말' → 지금 탭의 절로 스크롤된 채 열림 (탭마다 다른 절)",
                    "설정 Keyboard Shortcuts '일반' 그룹에 '도움말 F1' - 바꾸면 그 키로 열림",
                ],
            },
            {
                "text": "2. 정보 창",
                "children": [
                    "Task 영역 우클릭 → 정보 → 앱 아이콘(디버그는 라임색) · Task알림 · 버전 · 설명 · 저작권",
                    "'도움말' / '업데이트 기록' / '라이선스' 버튼 → 각 도움말 페이지가 열림, 정보 창은 그대로",
                    "닫기 · Enter · Esc 로 닫힘, 열린 채 우클릭 '정보'를 다시 누르면 새로 뜨지 않고 앞으로",
                ],
            },
            {
                "text": "3. 사용자 문구",
                "children": [
                    "설정창 어디에도 좌패널 / 우패널 / TODO / DB / config.json / JSON / 트리거 / 칩 / 배지가 없음",
                    "Appearance 그룹 'Task 영역' · '할 일 영역' · '할 일 태그', Application 그룹 '할 일'",
                    "단축키를 다른 동작과 겹치게 → \"'Task 수정' 단축키와 겹칩니다\" (받침과 관계없이 자연스러운 조사)",
                    "트레이 우클릭 → '프로그램 종료' (위젯 메뉴와 같은 이름)",
                    "Task 해제 확인 창 → \"해제하면 업무 이력에 '해제'로 남고, 종료 알림은 오지 않습니다.\"",
                    "Task 영역 우클릭 → 'Windows 시작 시 실행'",
                    (
                        "아래 완료 항목 2개 → 우클릭 완료 항목 정리 → 모든 페이지… → 안내에 'Ctrl+Z로 되돌릴 수' →"
                        " 정리 뒤 Ctrl+Z → 다시 보임"
                    ),
                    "프로필 폴더에 메모장 파일을 '깨진 프로필.db'로 넣고 고름 → 경고에 '프로필 파일이 아니거나 손상된' 원인",
                ],
            },
            {
                "text": "4. 도움말 사이트",
                "children": [
                    "오른쪽 위 해/달 버튼으로 라이트 · 다크 · 시스템 바꾸기",
                    "검색에 '리마인더' · '설정을' → 결과가 나오고 누르면 그 절로",
                    "단축키 페이지 표가 지금 기본 단축키와 같음 (도움말 F1 포함)",
                    "build/help/ko/index.html 을 탐색기에서 직접 열어도(file://) 검색 · 이동이 됨",
                ],
            },
        ),
        {"text": "정리 시험: 완료한 할 일 1", "done": True},
        {"text": "정리 시험: 완료한 할 일 2", "done": True},
    ]


def _v0132_page(ctx):
    """v0.1.32 개선 묶음 (TP 기능개선 14개) - 이번에 바꾼 것만 모아 시험한다"""
    now = ctx.now.replace(second=0, microsecond=0)
    return [
        _check(
            {
                "text": "1. 스니펫 추가 스크롤",
                "children": [
                    "설정 Snippets 탭에서 스니펫이 많을 때 '+ 추가' → 새로 생긴 맨 아래 행으로 스크롤되고 트리거 칸에 커서",
                ],
            },
            {
                "text": "2. 알림 창 글자 크기 깜빡임",
                "children": [
                    "설정 Appearance '알림 창' 글자 크기·크기를 연달아 바꿈 → 위젯과 설정창이 깜빡이지 않고 예시만 바뀜",
                    "예시 칸 높이는 가장 큰 크기에 맞춰 고정 → 아래 'TODO 태그' 줄이 오르내리지 않음",
                    "바꾼 뒤 리마인더 팝업(이 페이지 '곧 알림' 등)이 새 크기로 뜸",
                ],
            },
            {
                "text": "3. 트레이 '항상 위에 보이기'",
                "children": [
                    "트레이 우클릭 → 위젯 보이기 / 항상 위에 보이기 / 종료, 체크가 좌패널 메뉴와 같음",
                    "트레이에서 켜고 끄면 좌패널 우클릭 메뉴 체크도 같이 바뀜 (반대로도)",
                ],
            },
            {
                "text": "4. 최대 크기 = 가장 작은 모니터의 80%",
                "children": [
                    "세로 / 가로 모드 모두 하단·우측 핸들로 키우면 가장 작은 모니터 작업 영역의 80%에서 멈춤",
                    "모니터를 붙이거나 떼면 최대 크기가 다시 맞춰짐 (작아진 모니터를 넘지 않음)",
                ],
            },
            {
                "text": "5. 페이지 할 일 수 설정",
                "children": [
                    "설정 Appearance 우패널 '페이지 할 일 수' = 최상위만 → 이 페이지 칩 숫자가 '!중요 상위'의 하위를 세지 않음",
                    "F5 바로가기 창·칩 우클릭 '페이지 바로가기' 숫자도 같음, '미완료' 칩은 늘 모은 수",
                ],
            },
            {
                "text": "6. 미완료 페이지 표시 / 해제",
                "children": [
                    "칩 우클릭 맨 아래 '미완료 페이지 표시' 끔 → 맨 앞 '미완료' 칩·점이 사라짐 (보던 중이면 첫 페이지로)",
                    "끈 채 Ctrl+Shift+PgUp → 첫 실제 페이지, 다시 켜면 돌아옴 (설정창을 닫았다 열어도 유지)",
                ],
            },
            {
                "text": "7. 페이지 칩 스크롤바 · 휠",
                "children": [
                    "칩이 넘치면 칩 줄 아래 얇은 스크롤바 → 손잡이 끌기 / 트랙 클릭으로 칩 줄 이동",
                    "칩 줄 위에서 휠 → 페이지는 그대로, 칩 줄만 가로로 부드럽게 미끄러짐 (빠르게 여러 칸 굴려도 끊기지 않음)",
                    "페이지를 넘기면 칩 줄이 지금 칩까지 미끄러짐 / 손잡이 끌기·터치패드는 손을 바로 따라감",
                    "스크롤해 둔 채 할 일 체크 → 칩 줄이 지금 페이지로 되돌아가지 않음",
                    "페이지 표시 위치를 왼쪽·오른쪽(점)으로 → 휠은 전처럼 페이지 넘기기",
                ],
            },
            {
                "text": "8. 페이지 스크롤 기억",
                "children": [
                    f"'{PREFIX}대량 150'에서 아래로 내린 뒤 다른 페이지에 갔다 오기 → 보던 자리 그대로",
                    f"'{PROFILE_B}' 프로필을 다녀오면 → 맨 위부터 (프로필을 바꾸면 기억을 비움)",
                    "설정 Application 'TODO' 그룹 '페이지 스크롤 기억' 끔 → 돌아오면 늘 맨 위",
                ],
            },
            {
                "text": "9. 입력칸 Enter 아이콘",
                "children": [
                    "할 일 입력칸 맨 오른쪽 ↵ 아이콘: 비어 있으면 흐리고 눌리지 않음, 글자를 치면 강조색",
                    "↵ 클릭 → Enter 와 같이 추가 / '미완료' 페이지에서는 아이콘이 숨음",
                    "↵ 아이콘을 확대해 보면 → 세로·가로 선이 번지지 않고 또렷함 "
                    "(다른 배율 모니터로 옮겨도 같음)",
                ],
            },
            {
                "text": "10. '!' 중요 항목 무지개",
                "children": [
                    "아래 '!'로 시작하는 할 일은 '!' 없이 글자마다 흐르는 무지개색 (다크·라이트·배경색 모두 읽힘)",
                    "체크하면 보통 완료 모양(흐림·취소선), 해제하면 다시 무지개",
                    "수정(F2)하면 입력칸에 '!'가 그대로 보임 / 복사·내보내기에도 '!'가 남음",
                    "검색 '계약' → 노란 표시가 무지개 글자 위에 맞게 칠해짐",
                    "중요 리마인더 알림 팝업·트레이 문구에는 '!' 없음",
                    "위젯을 숨기면 무지개 타이머가 멈춤 (작업 관리자 CPU 0% 근처)",
                ],
            },
            {
                "text": "11. 스니펫 순서 끌기",
                "children": [
                    "설정 Snippets 행 왼쪽 손잡이(점 6개)를 끌어 위아래로 → 행이 따라 움직이고 놓으면 그 순서로 저장",
                    "끄는 중 Esc → 원래 순서, 목록 위·아래 끝에 대면 자동 스크롤",
                    "설정창을 닫았다 열어도 바꾼 순서",
                ],
            },
            {
                "text": "12. 되돌리기 / 다시 실행",
                "children": [
                    "'되돌리기 시험' 항목을 삭제 → Ctrl+Z 로 같은 자리에 돌아옴, 우클릭 '삭제 이력'에서도 그 묶음이 빠짐",
                    "Ctrl+Y (또는 Ctrl+Shift+Z) → 다시 지워지고 삭제 이력에 다시 보임",
                    "체크 / 수정 / 태그 / 끌어 옮기기 / < > 단계 / 붙여넣기 / 페이지로 이동 → 각각 Ctrl+Z 로 하나씩 되돌아감",
                    "우클릭 '완료 항목 정리 → 이 페이지' → Ctrl+Z 로 '정리 시험' 항목이 돌아옴",
                    "새 페이지(Ctrl+T)·이름 바꾸기·칩 순서 바꾸기 → Ctrl+Z, 페이지 삭제 → Ctrl+Z 로 페이지째(같은 자리) 돌아옴",
                    "우클릭 메뉴 '되돌리기 (삭제)' / '다시 실행 (…)'에 무엇을 되돌리는지 보임, 없으면 꺼짐",
                    "입력칸에 글자를 치다 Ctrl+Z → 할 일 목록이 아니라 입력칸 글자만 되돌아감",
                    "접기·펼치기는 되돌리기에 쌓이지 않음 / 프로필을 바꾸면 되돌리기 기록이 비워짐",
                    "설정 단축키 '편집' 그룹에 되돌리기 / 다시 실행 (다른 키로 바꿔도 Ctrl+Z·Ctrl+Y 는 늘 됨)",
                ],
            },
            {
                "text": "13. Windows 11 메뉴 + 아이콘",
                "children": [
                    "우패널·페이지 칩·좌패널·프로필·트레이·알림 '나중에' 메뉴: 둥근 모서리, 둥근 hover, 앞에 아이콘",
                    "단축키는 오른쪽에 흐리게, 서브메뉴는 › 꺾쇠, 사용 불가 항목은 흐림, 체크 항목은 ✓",
                    "태그 메뉴: 고른 태그는 ✓ 대신 강조색 테두리",
                    "입력칸 우클릭(잘라내기·붙여넣기) 메뉴도 같은 모양",
                    "다크·라이트 테마를 바꾸면 메뉴 색·아이콘 색이 따라감 (트레이 메뉴 포함)",
                ],
            },
            {
                "text": "15. 페이지 이름 이모지",
                "children": [
                    "페이지 이름에 이모지(🚀 / 👨‍👩‍👧)를 넣으면 칩·F5 바로가기 창에서 이모지가 깨지지 않고 조금 크게 보임",
                    "이모지가 든 긴 이름도 말줄임이 이모지 중간에서 끊기지 않음",
                ],
            },
            {
                "text": "14. 그대로인 것",
                "children": ["설정 Application '데이터' 그룹의 '프로필 폴더 열기'는 그대로 있음"],
            },
        ),
        "---",
        "!계약서 제출 (중요 - 무지개)",
        "! 느낌표 뒤에 띄어써도 중요",
        "!🚀 이모지와 함께 중요한 할 일",
        f"!중요 리마인더 (내일) {_token(now + timedelta(days=1))}",
        {"text": "!완료한 중요 항목 (보통 완료 모양)", "done": True},
        {"text": "!중요 상위", "children": ["보통 하위", "!중요 하위"]},
        "보통 할 일 (비교)",
        "---",
        "되돌리기 시험 1",
        {"text": "되돌리기 시험 2 (하위 있음)", "children": ["되돌리기 하위"]},
        "되돌리기 시험 3",
        {"text": "정리 시험 완료 항목 A", "done": True},
        {"text": "정리 시험 완료 항목 B", "done": True},
    ]


def _calendar_page(ctx):
    """캘린더 - 창(a) / 고정 페이지(b) 두 버전을 같은 데이터로 비교한다. 할 일은 여러 날에 흩어 두고
    (지난 것은 알린 것으로 - 시작하자마자 팝업이 뜨지 않게), Task 기록은 CALENDAR_TASKS 가 이번 달에 흩어 둔다."""
    now = ctx.now.replace(second=0, microsecond=0)

    def at(days: int, hour: int, minute: int = 0) -> datetime:
        return (now + timedelta(days=days)).replace(hour=hour, minute=minute)

    def past(text: str, when: datetime, **extra) -> dict:
        return {"text": f"{text} {_token(when)}", "fired": todo_store.due_key(when.astimezone()), **extra}

    later = max(now + timedelta(minutes=30), now.replace(hour=18, minute=0))  # 오늘 남은 (자정 무렵이면 내일)
    busy = 3  # 할 일이 몰린 날 (+N)
    return [
        _check(
            {
                "text": "a. 캘린더 창 (별도 창)",
                "children": [
                    "Ctrl+D 또는 좌패널 우클릭 '캘린더' → 일반 창(제목줄 · Alt+Tab)으로 이번 달, 오늘은 강조색 동그라미",
                    ("위젯 할 일 입력칸 왼쪽 캘린더 버튼(마우스를 올리면 강조색) 클릭 → 같은 창, 툴팁에 단축키"
                    " (미완료 페이지에서도 눌림 / 캘린더 페이지에서는 입력줄째 숨음)"),
                    ("칸 위 휠 → 한 주씩 미끄러지고 이전 달과 다음 달이 이어짐, 제목은 가운데 줄의 달,"
                    " 1일 칸에 '1월'처럼 달 이름 (보이는 달은 강조색, 다른 달은 흐림)"),
                    "휠을 빠르게 여러 번 → 목표가 쌓여 한 번에 미끄러짐, 터치패드는 손가락을 따라가다 멈추면 줄에 맞춤",
                    ("‹ › / PgUp · PgDn → 앞 · 뒤 달 1일 줄로 미끄러지고 그달의 같은 날짜를 고름 (빠르게 두 번 → 두 달),"
                    " 오늘 / Home → 오늘로 미끄러짐, 휠만으로는 오른쪽 목록(고른 날)이 바뀌지 않음"),
                    ("제목 옆 페이지 필터(강조색 알약 ⌄) → 메뉴에 '전체' 구분선 아래 페이지들, 지금 값에 강조색 ✓,"
                    " '🧪 캘린더' 고름 → 그 페이지 할 일만 남고 Task 는 그대로, 창을 닫았다 열어도 기억"),
                    f"페이지 필터를 둔 채 '{PROFILE_B}'로 바꿈 → 그 프로필의 필터 값('전체'), 다시 기본으로 → 원래 필터",
                    ("목록 날짜 줄 오른쪽 '추가 →' 드롭다운: 처음은 위젯에서 마지막으로 본 페이지,"
                    " 다른 페이지를 고르고 추가 → 위젯 그 페이지에 들어감, 필터로 페이지를 고르면 추가할 페이지도 따라감"),
                    "위젯에서 페이지 이름을 바꾸거나 페이지를 추가 / 지움 → 두 드롭다운 메뉴가 바로 맞춰짐 (필터 페이지를 지우면 '전체')",
                    ("칸마다 항목명만 (시각 없음 - 시각은 오른쪽 목록 · 마우스를 올린 툴팁): Task 는 옅은 막대(완료 강조색 / 해제 경고색 / 지남 흐림 / 진행 중 초록),"
                    " 할 일은 태그색 왼쪽 막대, 완료는 흐리게 + 취소선, 지난 미완료는 경고색"),
                    f"{busy}일 뒤 칸: 할 일 7개가 다 안 들어가면 '+N' → 칸을 누르면 오른쪽 목록에 전부",
                    "칸의 할 일 줄 클릭 → 위젯이 앞으로 나와 그 페이지로 가서 행이 깜빡임 (창은 그대로)",
                    "오른쪽 목록 체크박스 → 완료 / 해제, 위젯 목록에도 바로 반영 → Ctrl+Z(위젯)로 되돌리면 창도 돌아옴",
                    ("목록 아래 입력칸에 쓰고 Enter → 그날 09:00 토큰으로 '추가할 페이지'에 추가,"
                    " '(@...' 토큰을 직접 쓰면 그 시각 그대로"),
                    ("입력칸에 '회의 (@' → 리마인더 피커가 고른 날 09:00으로 뜸 (주간 빈 칸을 더블클릭했으면 그 시각),"
                    " 시각을 고르고 확인 → 토큰이 들어가고 Enter → 그 날짜 · 시각에 추가"),
                    "어제 날짜에 추가 → 지연(경고색)으로 보이지만 알림 팝업은 뜨지 않음",
                    "빈 날 더블클릭 → 그날을 고르고 입력칸으로",
                    ("[주] → 7열 시간 축: Task 는 시작~종료 블록, 겹친 두 Task 는 칸을 나눔, 할 일은 시각에 점 + 제목,"
                    " 오늘 열에 지금 시각 선, 06시 / 23시 Task 가 있는 주는 시간 축이 넓어짐"),
                    "주간 빈 칸 더블클릭 → 그 시각(15분 단위)이 placeholder 에 → 추가하면 그 시각 토큰",
                    "진행 중 Task 클릭 → [수정] 창 / 지난 Task 클릭 → 목록에서 상세 업무가 펼쳐짐 (다시 누르면 접힘)",
                    "칩 Task / 할 일 / 완료 / 보관 → 바로 거름, '보관' 켬 → 정리한 완료 항목이 '보관'으로 흐리게",
                    "← → ↑ ↓ 날 / 주 이동 (화면 밖이면 미끄러져 보임), Home 오늘, Enter 입력칸, Esc 닫기",
                    "창 크기 · 위치 · 목록 폭 · 월/주를 바꾸고 닫음 → VS Code '디버그 (데이터 유지)'로 다시 열면 그대로",
                    "위젯에서 할 일 추가 / 체크 / 삭제, Task 등록 / 완료 → 열린 창이 바로 다시 그려짐",
                    "설정 Appearance 추천 테마 / 강조색 / 우패널 글자 배율 → 창 색과 글자 크기가 따라감 (투명도는 안 따름)",
                ],
            },
            {
                "text": "b. 고정 페이지 '캘린더' (미완료 다음 칩) - 창과 같은 기능을 세로로",
                "children": [
                    "페이지 칩 '캘린더'(달력 아이콘, 숫자 = 오늘 할 일 수) → 목록 · 검색 줄 · 입력칸 대신 달력",
                    ("머리줄 [‹][›][오늘] 제목 … [월][주] / 둘째 줄 페이지 필터 … 보이기 칩 -"
                    " 세로 모드 폭을 최소(280)로 줄여도 잘리지 않음"),
                    "날짜 칸에는 점 3개까지 + 더 있으면 작은 '+', 칸에 마우스를 올리면 툴팁에 그날 목록",
                    ("칸 위 휠 → 창처럼 한 주씩 미끄러지고 달이 이어짐, 1일 칸은 숫자 자리에 '2/1'처럼 강조색,"
                    " ‹ › / PgUp · PgDn → 앞 · 뒤 달로 미끄러짐"),
                    ("페이지 필터 → 그 페이지 할 일만 (Task 는 그대로), 창(Ctrl+D)을 열면 같은 필터 /"
                    " 창에서 바꾸면 페이지도 바뀜"),
                    "날짜 줄 오른쪽 '추가 →' 드롭다운에서 페이지를 고르고 아래 입력칸 추가 → 그 페이지에 그날 토큰으로",
                    ("[주] → 시간 축(Task 블록 · 할 일 점)이 달력 높이 안에서 스크롤, 빈 칸 더블클릭 → 그 시각으로 추가,"
                    " 할 일 블록 더블클릭 → 그 페이지로"),
                    "[주]로 둔 채 앱을 다시 실행('데이터 유지') → 페이지는 주간 그대로, 창은 창 값대로 (따로 기억)",
                    ("날짜를 누르면 아래 목록, 목록 할 일 한 번 클릭 = 고르기만 / 더블클릭 · 우클릭 '원래 페이지에서 보기'"
                    " → 그 페이지로 넘어가 깜빡임"),
                    "체크 후 Ctrl+Z → 캘린더 페이지에 머문 채 되돌아감",
                    "← → ↑ ↓ / PgUp / PgDn / Home 이 달력을 움직임 (페이지 칩 · Ctrl+PgUp/Dn · F5 바로가기는 그대로)",
                    "캘린더 페이지에서 A · Ctrl+F · Ctrl+V · F2 · 드래그 · 우클릭 할 일 메뉴는 아무것도 하지 않음",
                    "검색 줄을 연 채 캘린더 칩 → 검색 줄이 숨고, 다른 페이지로 돌아가면 다시 보임",
                    "보이기 칩은 창과 함께 씀 - 페이지에서 '보관'을 켜면 창에서도 켜져 있음",
                ],
            },
            {
                "text": "c. 위젯 최소 크기 · 설정 Pages 탭",
                "children": [
                    ("가로 · 세로 모드에서 위젯을 가장 작게 줄임 → 캘린더 페이지의 달력 6줄이 겹치지 않고"
                    " 고른 날 목록 3줄 + 입력칸이 보임 (다른 페이지로 넘겨도 크기 그대로)"),
                    "설정 Appearance 우패널 글자 배율을 키움 → 최소 높이도 따라 커져 달력이 깨지지 않음",
                    ("설정(Ctrl+,) Pages 탭: 고정 페이지(미완료 · 캘린더) / 표시(페이지 표시 위치 · 할 일 수) /"
                    " 동작(페이지 스크롤 기억) - Appearance · Application 에서는 빠짐"),
                    ("Pages '캘린더 페이지' 끔 → 칩이 사라지고(보던 중이면 첫 페이지로) 위젯을 더 작게 줄일 수 있음,"
                    " 다시 켬 → 작으면 최소 높이까지 커짐"),
                    "Pages '미완료 페이지' 끔 / 켬 → 맨 앞 '미완료' 칩이 사라졌다 돌아옴",
                    "설정창을 연 채 칩 우클릭 '캘린더 페이지 표시' / '미완료 페이지 표시' → Pages 탭 켬 / 끔이 바로 바뀜",
                ],
            },
            {
                "text": "공통",
                "children": [
                    f"'{PROFILE_B}'로 바꾸면 그 프로필의 할 일 / Task 만 (창 · 페이지 모두)",
                    "날짜 없는 할 일과 구분선은 캘린더에 나오지 않음 (아래 예제)",
                    "미룬 할 일은 미룬 시각의 날에, 하위 할 일도 날짜가 있으면 나옴",
                    "앱 아이콘 / exe 아이콘에는 영향 없음 - 설치본에서 확인할 것 없음",
                ],
            },
        ),
        "---",
        past("🧪 어제 지연된 할 일 - 경고색", at(-1, 15)),
        past("🧪 어제 끝낸 할 일", at(-1, 11), done=True),
        {"text": f"🧪 오늘 남은 할 일 (빨강) {_token(later)}", "tag": "red"},
        {"text": f"🧪 오늘 남은 할 일 (파랑) {_token(later + timedelta(minutes=15))}", "tag": "blue"},
        {"text": f"🧪 오늘 남은 할 일 (사용자 태그) {_token(later + timedelta(minutes=30))}", "tag": ctx.custom_tag()},
        {"text": f"!🧪 중요 - 내일 보고 {_token(at(1, 10))}"},
        *[
            {"text": f"🧪 몰린 날 {i + 1} {_token(at(busy, 8 + i))}", "tag": ("green", "orange", None)[i % 3]}
            for i in range(7)
        ],
        {"text": f"🧪 다음 주 회의 📅 {_token(at(8, 14, 30))}"},
        {"text": f"🧪 다음 달 일정 (달 넘김 확인) {_token(at(35, 9))}"},
        past("🧪 미룬 할 일 - 원래 어제, 내일 10시로 미룸", at(-1, 9), snooze=at(1, 10)),
        {
            "text": "🧪 날짜 없는 상위 - 캘린더에 없음",
            "children": [f"🧪 날짜 있는 하위 - 캘린더에 나옴 {_token(at(2, 13))}"],
        },
        "------",
        past("🧪 정리(보관)한 완료 항목 - 칩 '보관'을 켜면 보임", at(-2, 10), done=True, archive=True),
        "🧪 날짜 없는 할 일 - 캘린더에 없음",
    ]


# (페이지 이름, 내용) - 기본 프로필에 이 순서로 만든다 (새 프로필의 "페이지 1" 뒤).
# 맨 앞은 지금 작업 중인 캘린더 페이지 - 디버그 앱이 처음 연다
CALENDAR_PAGE = f"{PREFIX}캘린더"
V0132_PAGE = f"{PREFIX}v0.1.32 개선"
HELP_PAGE = f"{PREFIX}v0.1.44 도움말"
PAGES = (
    (HELP_PAGE, _help_page),
    (CALENDAR_PAGE, _calendar_page),
    (V0132_PAGE, _v0132_page),
    (f"{PREFIX}Task·위젯", _task_page),
    (f"{PREFIX}계층·접기", _tree_page),
    (f"{PREFIX}태그·표시", _display_page),
    (f"{PREFIX}리마인더·검색", _reminder_page),
    (f"{PREFIX}편집·이력", _edit_page),
    (f"{PREFIX}페이지·설정", _page_settings_page),
    (f"{PREFIX}프로필", _profile_page),
    (f"{PREFIX}대량 150", _bulk_page),
)


def _check(*steps) -> dict:
    return {"text": CHECK_TITLE, "tag": "red", "children": list(steps)}


# ==================================================
# Task (좌패널) - 등록 창처럼 15분 단위라 [수정] 창에 그대로 들어간다
# ==================================================
def _seed_task(now: datetime):
    """기본 프로필의 진행 중인 Task: 다음 15분 단위 시각에 끝난다 (+초과 / 종료 알림 시험)"""
    start = task_clock.floor_slot(now.astimezone()) - timedelta(minutes=45)
    detail = "\n".join(
        (
            "세로 모드에서는 상세 업무가 3줄까지 보임",
            "넘치면 끝이 … 이고 마우스를 올리면 툴팁에 전체",
            "가로 모드에서 위젯 높이를 키우면 더 많은 줄이 보임",
            "4번째 줄",
            "5번째 줄 (마지막)",
        )
    )
    return SEED_TASK, detail, start, start + timedelta(hours=1)


# 지난 Task (좌패널 업무 이력): (며칠 전, 시작 시, 분, 소요 분, 업무명, 결과, 상세 업무)
# 결과 None = 완료 / 해제 없이 지나감. 스크롤이 생기도록 지난 날짜 완료를 더 넣는다 (_seed_history)
HISTORY_TASKS = (
    (0, 0, 0, 30, "🧪 오늘 완료한 업무", task_store.COMPLETED, ""),
    (0, 0, 45, 15, "🧪 오늘 해제한 업무", task_store.RELEASED, "중간에 그만둠 - 해제로 기록"),
    (
        1,
        9,
        0,
        90,
        "🧪 어제 완료 - 업무명이 아주 길어서 좌패널 폭을 넘으면 말줄임으로 끝이 … 로",
        task_store.COMPLETED,
        "상세 업무 1줄\n상세 업무 2줄 (툴팁에 보임)",
    ),
    (1, 14, 0, 60, "", task_store.COMPLETED, ""),
    (3, 10, 0, 120, "🧪 내리지 않고 지난 업무", None, ""),
)
HISTORY_FILLER = 20  # 지난 날짜 완료 Task 를 이만큼 더 (스크롤 시험)
# 캘린더 시험용 지난 Task (HISTORY_TASKS 와 같은 모양) - 여러 날에 흩어 두고, 한 날은 두 블록이 겹치고,
# 이른 아침 / 늦은 밤 Task 로 주간 보기 시간 축이 넓어진다
CALENDAR_TASKS = (
    (2, 13, 30, 90, "🧪 캘린더 - 완료 업무", task_store.COMPLETED, "주간 보기 블록 / 월간 칸 막대"),
    (2, 16, 0, 45, "🧪 캘린더 - 해제 업무", task_store.RELEASED, ""),
    (5, 10, 0, 120, "🧪 겹친 업무 A (2시간)", task_store.COMPLETED, "겹친 두 블록은 칸을 나눈다"),
    (5, 11, 0, 30, "🧪 겹친 업무 B", task_store.COMPLETED, ""),
    (6, 22, 30, 60, "🧪 늦은 밤 업무 - 시간 축이 넓어짐", None, ""),
    (12, 6, 0, 60, "🧪 이른 아침 업무 - 시간 축이 넓어짐", task_store.COMPLETED, ""),
    (16, 14, 0, 60, "🧪 지난달일 수도 있는 업무", task_store.COMPLETED, "달을 넘겨 확인"),
)


def _seed_history(now: datetime) -> int:
    """기본 프로필의 지난 Task 기록 - 진행 중인 Task 보다 먼저 넣는다 (id 가 작아야 이력 순서가 맞음).
    오늘 것은 지금 Task 시작(15분 단위 - 45분) 앞에 끝나게 둔다. 넣은 수를 돌려준다."""
    rows = []
    # 시각은 글자로만 저장하므로 시간대 없이 맞춘다 (now 가 시간대 없는 값일 수 있음)
    slot = task_clock.floor_slot(now.astimezone()).replace(tzinfo=None)
    today_base = slot - timedelta(minutes=45 + 90)
    now = now.replace(tzinfo=None)
    for days, hour, minute, minutes, title, result, detail in HISTORY_TASKS + CALENDAR_TASKS:
        if days == 0:
            start = today_base + timedelta(minutes=minute)
        else:
            day = (now - timedelta(days=days)).replace(second=0, microsecond=0)
            start = day.replace(hour=hour, minute=minute)
        rows.append((start, minutes, title, result, detail))
    for i in range(HISTORY_FILLER):
        day = (now - timedelta(days=4 + i // 3)).replace(second=0, microsecond=0)
        start = day.replace(hour=9 + (i % 3) * 3, minute=0)
        rows.append((start, 60, f"🧪 지난 업무 {i + 1}", task_store.COMPLETED, ""))
    rows.sort(key=lambda r: r[0])  # 오래된 것부터 넣어 id 가 시간 순
    fmt = task_store.DATETIME_FMT
    with db.conn() as c:
        for start, minutes, title, result, detail in rows:
            end = start + timedelta(minutes=minutes)
            c.execute(
                "INSERT INTO tasks (title, detail, start_at, end_at, created_at, cleared_at, cleared_as)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    title,
                    detail,
                    start.strftime(fmt),
                    end.strftime(fmt),
                    start.strftime("%Y-%m-%d %H:%M:%S"),
                    end.strftime("%Y-%m-%d %H:%M:%S") if result else None,
                    result,
                ),
            )
    return len(rows)


def _profile_b_task(now: datetime):
    start = task_clock.floor_slot(now.astimezone()) - timedelta(minutes=30)
    return PROFILE_B_TASK, f"{PROFILE_B} 프로필에만 있는 Task", start, start + timedelta(hours=2)


# (프로필 이름, 페이지들, Task) - 이 순서로 만든다. 페이지 이름이 None 이면 새 프로필의 "페이지 1"에 넣는다.
PROFILES = (
    (SEED_PROFILE, PAGES, _seed_task),
    (PROFILE_B, ((None, _profile_b_page),), _profile_b_task),
)


# ==================================================
# 만들기
# ==================================================
class _Builder:
    def __init__(self, page_id: int, now: datetime, cfg: dict):
        self.page_id = page_id
        self.now = now
        self.cfg = cfg
        self.items = []  # 목록 순서 (상위 다음에 하위)
        self.archive_ids = []
        self.trash = []  # todo_trash.record 항목

    def custom_tag(self) -> str:
        name, color = CUSTOM_TAG
        for tag in widget_config.custom_tags(self.cfg):
            if tag["name"] == name:
                return tag["id"]
        return widget_config.add_custom_tag(self.cfg, name, color)

    def add(self, node, parent_id=None):
        if isinstance(node, str):
            node = {"text": node}
        if "trash" in node:
            for text in node["trash"]:
                item = todo_store.new_item(text, self.page_id)
                self.trash.append(
                    {"item": item, "parent_id": None, "before_id": None, "child_ids": []}
                )
            return
        item = todo_store.new_item(node["text"], self.page_id)
        item["parent_id"] = parent_id
        item["done"] = bool(node.get("done"))
        item["tag"] = node.get("tag")
        item["collapsed"] = bool(node.get("collapsed"))
        item["fired"] = node.get("fired")
        if node.get("snooze"):
            item["snooze_until"] = node["snooze"].strftime(todo_store.DATETIME_FMT)
        self.items.append(item)
        if node.get("archive"):
            self.archive_ids.append(item["id"])
        for child in node.get("children", ()):
            self.add(child, item["id"])


def _build_profile(name: str, pages, make_task, now: datetime, cfg: dict) -> None:
    """name 프로필 DB 를 만들고 예제 페이지 / Task 를 넣는다. 처음 열 페이지는 첫 예제 페이지.
    사용자 태그 같은 설정은 cfg 에 고쳐 넣는다 (저장은 부르는 쪽). 다 넣으면 DB 를 닫는다."""
    profiles.create(name)
    db.connect(profiles.path(name))
    try:
        items, archive_ids, trash, first = [], [], [], None
        for page_name, build in pages:
            page = todo_pages.load()[0] if page_name is None else todo_pages.add(page_name)
            if page is None:
                raise RuntimeError(f"예제 페이지를 만들지 못했습니다: {page_name}")
            builder = _Builder(page["id"], now, cfg)
            for node in build(builder):
                builder.add(node)
            items += builder.items
            archive_ids += builder.archive_ids
            trash += builder.trash
            first = page["id"] if first is None else first
        todo_store.save_todos(items)
        todo_store.archive_items(archive_ids)
        todo_trash.record(trash)
        if name == SEED_PROFILE:
            _seed_history(now)
        task_store.register(*make_task(now))
        todo_pages.set_last_page(first)
    finally:
        db.close()


class DataInUse(Exception):
    """데이터 폴더의 파일을 다른 프로그램(켜 둔 디버그 앱, DB 브라우저 등)이 열고 있어 지우지 않았다"""


def _clear(base: str) -> None:
    """데이터 폴더를 통째로 지운다. 먼저 이름을 바꿔 보고, 열린 파일이 있어 바꾸지 못하면 아무것도 지우지 않고
    DataInUse - 반쯤 지운 데이터가 남지 않게 (Windows 는 열린 파일이 든 폴더의 이름을 바꾸지 못한다).
    지난번에 다 지우지 못하고 남은 폴더(<base>.old-...)도 함께 치운다."""
    for left in glob.glob(glob.escape(base) + ".old-*"):
        shutil.rmtree(left, ignore_errors=True)
    if not os.path.exists(base):
        return
    trash = f"{base}.old-{datetime.now():%Y%m%d-%H%M%S-%f}"
    try:
        os.rename(base, trash)
    except OSError as e:
        raise DataInUse(str(e)) from e
    shutil.rmtree(trash, ignore_errors=True)


def _import_sections(now: datetime) -> str:
    """## 섹션이 있는 파일: front matter, # 제목, 첫 ## 앞의 할 일, [x], 완료 상위 아래 미완료 하위,
    구분선, 지난 / 앞으로의 리마인더, 할 일 없는 섹션 (섹션마다 페이지로 -> 3장)"""
    now = now.replace(second=0, microsecond=0)
    past = _token(now - timedelta(days=1))
    later = _token(now + timedelta(hours=2))
    return "\n".join(
        [
            "---",
            "tags: [todo]",
            "---",
            "# 섹션 예제",
            "이 글자 줄은 할 일이 아니라 건너뜀",
            "",
            "- [ ] 섹션 앞 할 일 → 첫 페이지 '섹션 예제'로",
            "  - [x] 끝낸 하위",
            "",
            "## 업무",
            "",
            "- [ ] 보고서 쓰기",
            "  - [x] 자료 수집",
            f"  - [ ] 초안 작성 - 2시간 뒤 알림 {later}",
            "- [x] 완료 상위 - 하위가 미완료라 미완료로 들어옴",
            "  - [ ] 미완료 하위",
            "---",
            f"- [ ] 지난 리마인더 - 팝업 없이 지연 {past}",
            "",
            "## 개인",
            "",
            "- [ ] 운동",
            "- [x] 장보기",
            "  - [x] 우유",
            "  - [x] 계란",
            "",
            "## 빈 섹션",
            "",
            "할 일 없이 글자만 있는 섹션은 페이지를 만들지 않음",
            "---",
            "",
        ]
    )


def _import_indent(now: datetime) -> str:
    """들여쓰기가 들쭉날쭉한 파일. 항목 글자의 '→ N단계' / '→ 최상위' 가 가져온 뒤의 레벨이다
    (폭과 관계없이 바로 위의 덜 들여쓴 항목이 상위, 탭 = 4칸). 목록이 아닌 줄도 섞는다."""
    return "\n".join(
        [
            "# 들여쓰기 오류 예제",
            "   - [ ] 첫 줄부터 3칸 들여씀 → 최상위",
            "- [ ] 1칸 하위의 상위 → 최상위",
            " - [ ] 1칸 들여씀 → 1단계",
            "- [ ] 한 번에 너무 깊이 → 최상위",
            "        - [ ] 8칸 들여씀 → 1단계",
            "- [ ] 들쭉날쭉한 하위 → 최상위",
            "   - [ ] 3칸 → 1단계",
            "     - [ ] 5칸 → 2단계",
            "    - [ ] 4칸 (5칸보다 얕고 3칸보다 깊음) → 2단계",
            "  - [ ] 2칸 (3칸보다 얕음) → 1단계",
            "",
            "      - [ ] 빈 줄 뒤 6칸 → 2단계",
            "- [ ] 탭과 공백 섞기 → 최상위",
            "\t- [ ] 탭 → 1단계",
            "    - [ ] 공백 4칸 (탭과 같음) → 1단계",
            "\t  - [ ] 탭 + 2칸 → 2단계",
            "-[ ] 기호 뒤 띄어쓰기 없음 - 목록이 아니라 건너뜀",
            "- [ ]",
            "- [ ] 구분선 위 → 최상위",
            "---",
            "  - [ ] 구분선 아래 들여씀 (구분선은 하위를 두지 않음) → 최상위",
            "",
        ]
    )


def _import_list(now: datetime) -> str:
    """체크박스 없는 목록(회의 메모 같은): - * + 1. 1) 목록과 중첩, 체크박스와 섞기, 인용 / 글자 줄"""
    return "\n".join(
        [
            "# 회의 메모",
            f"{now:%Y-%m-%d} 주간 회의 - 글자 줄은 건너뜀",
            "",
            "- 결정 사항 → 최상위",
            "  - 배포는 다음 주 화요일 → 1단계",
            "  - 가져오기 기능 추가 → 1단계",
            "    - 예시 파일 만들기 → 2단계",
            "* 별표 목록 → 최상위",
            "  + 더하기 하위 → 1단계",
            "1. 번호 목록 → 최상위",
            "2. 두 번째 → 최상위",
            "   1. 번호 하위 → 1단계",
            "3) 괄호 번호 → 최상위",
            "- [ ] 체크박스와 섞여도 됨 → 최상위",
            "- [x] 끝낸 체크박스 → 최상위",
            "",
            "> 인용 줄은 건너뜀",
            "마지막 글자 줄도 건너뜀",
            "",
        ]
    )


IMPORT_SAMPLES = {
    IMPORT_SECTIONS: _import_sections,
    IMPORT_INDENT: _import_indent,
    IMPORT_LIST: _import_list,
}


def fresh(now: datetime | None = None) -> list:
    """데이터 폴더를 비우고 설정(실제 앱 설정 바탕) / 프로필을 예제로 새로 만든다. 만든 프로필 이름 목록.
    .debug_appdata 가 아니면 아무것도 하지 않는다(빈 목록). 쓰는 파일이 있으면 DataInUse (그대로 둠).
    DB 는 닫아 둔다 - 앱이 평소처럼 시작 프로필(cfg profile)을 연다."""
    if not is_debug_data():
        return []
    now = now or datetime.now()
    old = widget_config.load_config()
    _clear(os_win.user_data_dir())

    cfg, _ = _base_config()  # 지운 뒤에 - 실제 설정이 없으면 기본값
    cfg.update(DEBUG_CONFIG)
    cfg.update({key: old.get(key) for key in KEEP_CONFIG_KEYS})
    exports = paths.data_path(EXPORT_FOLDER)
    os.makedirs(exports, exist_ok=True)
    for filename, make in IMPORT_SAMPLES.items():
        with open(os.path.join(exports, filename), "w", encoding="utf-8") as f:
            f.write(make(now))
    cfg["export_dir"] = exports
    _apply_overrides(cfg, _user_overrides() or {})  # 사용자가 적은 디버그 설정이 가장 나중 (이긴다)
    for name, pages, make_task in PROFILES:
        _build_profile(name, pages, make_task, now, cfg)
    widget_config.save_config(cfg)  # 예제가 넣은 사용자 태그까지
    return [name for name, _, _ in PROFILES]


def prepare(keep: bool | None = None, now: datetime | None = None) -> str:
    """디버그 앱 시작: 데이터를 처음 상태로 새로 만든다(fresh). keep(기본: 환경변수 KEEP_ENV 가 "1")이면
    있던 데이터로 이어서 한다 - 프로필이 하나도 없으면(처음) 만든다.
    앱 로그에 찍을 한 줄을 돌려준다 (이모지 없음 - cp949 콘솔에서 깨짐)."""
    if not is_debug_data():
        return f"데이터 폴더가 {DEBUG_DIR} 가 아니라 디버그 데이터를 만들지 않습니다"
    if keep is None:
        keep = os.environ.get(KEEP_ENV) == "1"
    if keep and profiles.names():
        return "지난 디버그 데이터로 이어서 실행합니다"
    try:
        made = fresh(now)
    except DataInUse as e:
        return f"데이터 폴더를 쓰는 프로그램이 있어 지난 데이터로 이어서 실행합니다 ({e})"
    source = "실제 앱 설정" if widget_config.read_import(real_config_path()) else "기본 설정"
    overrides = _user_overrides()
    if overrides is None:
        source += f" ({USER_CONFIG} 를 읽지 못해 쓰지 않음)"
    elif overrides:
        source += f" + {USER_CONFIG}"
    return (
        f"디버그 데이터를 처음 상태로 새로 만들었습니다"
        f" (설정: {source}, 프로필 {len(made)}개, 예제 페이지 {len(PAGES)}개)"
    )


if __name__ == "__main__":
    if sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    # 이 도구는 디버그 데이터만 만든다 - 실제 %APPDATA%\TaskPin 을 건드리지 않게 APPDATA 를 직접 정한다
    os.environ["APPDATA"] = os.path.join(ROOT, DEBUG_DIR)
    try:
        made = fresh()
    except DataInUse as e:
        print(f"켜 둔 디버그 앱(또는 DB 를 연 프로그램)을 끄고 다시 실행하세요: {e}")
        sys.exit(1)
    print(f"{os_win.user_data_dir()} 를 새로 만들었습니다 - 프로필: {', '.join(made)}")
