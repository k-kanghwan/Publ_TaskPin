"""설정창 (위젯 우클릭 "설정" / 설정 단축키 Ctrl+,)

좌측 사이드바에서 탭을 고르고 우측 카드에서 바로 바꾼다 (확인 버튼 없이 즉시 config.json 에 저장).
  - Keyboard Shortcuts : 위젯 단축키. 다른 동작과 겹치면 저장하지 않고 경고
  - Snippets           : `:트리거:` -> 문구 목록. 빈 칸 / 중복 트리거는 저장하지 않고 표시만.
                         왼쪽 손잡이를 끌어 순서를 바꾼다 (Esc 취소)
  - Appearance         : 테마 / 추천 테마(강조색 · 배경색 묶음, 글자색은 배경에 맞춤 - widget_config.COLOR_PRESETS) /
                         강조색 / 배경색 / 투명도 / 글자도 함께 투명 / 폰트, 좌·우패널 글자 크기,
                         TODO 글자색 / 완료 항목 취소선 / 행 구분선 / 하위 가이드 선 / 페이지 표시 위치,
                         리마인더 알림 창 폭 / 글자 크기(실제 크기 예시 포함),
                         사용자 태그(이름 / 색 변경, 추가, 삭제 - config.json custom_tags).
                         바꾸면 appearance_changed 로 위젯에 바로 반영한다.
  - Application        : TODO(할 일 삭제 확인, 되돌릴 수 있는 삭제 수) /
                         설정 내보내기(폴더를 고르면 config.json 을 그대로 저장) / 가져오기(바로 적용) /
                         모든 데이터 초기화 (문구를 입력해야 실행 - 지우기 전에 데이터 폴더에 DB 백업을 남김)

설정창 자체는 테마(다크 / 라이트)와 강조색만 따른다. 배경색 / 폰트 / 글자 크기는 위젯에만 적용한다.
마지막으로 본 탭은 앱이 실행되는 동안 기억해 다시 열면 그 탭부터 보여준다 (저장하지 않음).

키보드
  - Esc : 닫기 (단축키 입력칸에서는 입력 취소)
드롭다운 / 투명도 슬라이더는 휠로 바뀌지 않는다 (페이지를 스크롤하다 실수로 바뀌지 않게 - 휠은 페이지 스크롤).
"""

import os
import sqlite3
from dataclasses import replace
from datetime import datetime

from PySide6.QtCore import (
    QEvent,
    QPointF,
    QRectF,
    QSize,
    QStandardPaths,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QCursor,
    QDesktopServices,
    QFont,
    QFontDatabase,
    QIcon,
    QKeySequence,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from manager import db, os_win, profiles, snippets, widget_config
from ui import painted, theme
from ui.color_dialog import pick_color
from ui.confirm_dialog import ConfirmDialog
from ui.reminder_popup import ReminderPopup
from ui.tag_dialog import TagDialog
from ui.todo_panel import plain_symbol

WINDOW_TITLE = "Task알림 설정"
WINDOW_SIZE = (800, 580)  # 가장 큰 알림 창 예시(380px × 130%)가 잘리지 않도록
# 테마별 (창 배경, 카드 배경) - 카드가 창보다 한 단계 떠 보이도록
SURFACES = {True: ("#18181a", "#232326"), False: ("#ececef", "#ffffff")}
SIDEBAR_WIDTH = 210
NAV_ICON_WIDTH = 22  # 기호마다 폭이 달라 탭 이름이 어긋나지 않도록 고정
KEY_EDIT_WIDTH = 120
TRIGGER_EDIT_WIDTH = 110
FONT_COMBO_WIDTH = 190
PRESET_COMBO_WIDTH = 190
PRESET_ICON_SIZE = QSize(30, 18)  # 추천 테마 미리보기 (배경 + 강조색 점 + 글자색 줄)
CUSTOM_PRESET_LABEL = "사용자 지정"  # 지금 색이 어느 추천 테마와도 다를 때
SWATCH_SIZE = 20
COLOR_CHIP_SIZE = 12
RESET_ICON_PX = 13  # 되돌리기(↶) 아이콘 크기(px) - 24칸 격자로 그린 모양을 이 크기로 줄인다
RESET_ICON_PEN = 1.2
OPACITY_SLIDER_WIDTH = 150
SLIDER_HANDLE = 12  # 투명도 슬라이더 핸들 지름(px) - 홈(4px)보다 크다
SLIDER_HEIGHT = SLIDER_HANDLE + 4  # 핸들이 잘리지 않는 슬라이더 높이
SNIPPET_HANDLE_SIZE = (12, 20)  # 스니펫 행 왼쪽 끌기 손잡이 (점 2 x 3)
SNIPPET_DRAG_ALPHA = 40  # 끄는 스니펫 행 배경 (강조색)
SNIPPET_SCROLL_MARGIN = 20  # 끄는 중 목록 위 / 아래 끝에서 자동 스크롤되는 영역(px)
SNIPPET_SCROLL_MS = 30
SNIPPET_SCROLL_STEP = 8
RESET_PHRASE = "모든 데이터 초기화"  # 초기화하려면 이 문구를 똑같이 입력한다

# (아이콘, 탭 이름) - 아이콘은 글자색을 따르는 흑백 기호
TABS = [
    ("⌨", "Keyboard Shortcuts"),
    ("✎", "Snippets"),
    ("◐", "Appearance"),
    ("▤", "Pages"),
    ("▦", "Application"),
]
# 탭마다 사이드바 "도움말"이 여는 주제 (manager/help.TOPICS, TABS 순서)
TAB_HELP_TOPICS = (
    "settings-shortcuts",
    "settings-snippets",
    "settings-appearance",
    "settings-pages",
    "settings-application",
)

# (동작, 이름, 보조설명) - 동작 키는 widget_config.DEFAULT_SHORTCUTS 와 같다
SHORTCUT_MAX_KEYS = 2  # 이어 누르는 키 수 (gg)
# Keyboard Shortcuts 탭: (그룹 이름, [(동작, 제목, 설명)])
SHORTCUT_GROUPS = [
    (
        "Task 관리",
        [
            (
                "task_register",
                "Task 등록/해제",
                "Task가 없으면 등록하고, 진행 중이면 해제합니다",
            ),
            ("task_edit", "Task 수정", "진행 중인 Task를 수정합니다"),
            ("task_clear", "Task 완료", "진행 중인 Task를 완료합니다"),
        ],
    ),
    (
        "편집",
        [
            ("todo_focus", "할 일 추가", "할 일 입력칸으로 이동합니다"),
            ("todo_edit", "할 일 수정", "선택한 할 일을 수정합니다 (F2도 됩니다)"),
            (
                "todo_undo",
                "되돌리기",
                "할 일 · 페이지 변경을 되돌립니다 (Ctrl+Z도 됩니다. 입력칸 안에서는 입력한 글자를 되돌립니다)",
            ),
            (
                "todo_redo",
                "다시 실행",
                "되돌린 변경을 다시 적용합니다 (Ctrl+Y, Ctrl+Shift+Z도 됩니다)",
            ),
            ("todo_check", "할 일 체크", "선택한 할 일을 완료하거나 완료를 해제합니다"),
            ("todo_outdent", "단계 올리기", "선택한 할 일을 한 단계 올려 상위 할 일 바로 뒤에 둡니다"),
            ("todo_indent", "단계 내리기", "선택한 할 일을 바로 위 할 일의 하위로 내립니다"),
            ("todo_delete", "할 일 삭제", "선택한 할 일을 삭제합니다 (Delete도 됩니다)"),
            ("todo_cut", "잘라내기", "선택한 할 일을 잘라 내고, 붙여넣는 자리로 옮깁니다 (Ctrl+X도 됩니다)"),
            ("todo_copy", "복사", "선택한 할 일을 하위 할 일과 함께 복사합니다 (Ctrl+C도 됩니다)"),
            ("todo_paste", "붙여넣기", "선택한 할 일 바로 아래에 붙여넣습니다 (Ctrl+V도 됩니다)"),
        ],
    ),
    (
        "탐색",
        [
            ("todo_up", "위 할 일 선택", "위 할 일을 선택합니다 (↑도 됩니다)"),
            ("todo_down", "아래 할 일 선택", "아래 할 일을 선택합니다 (↓도 됩니다)"),
            ("todo_first", "맨 위 할 일", "목록의 첫 할 일을 선택합니다 (Home도 됩니다)"),
            (
                "todo_last",
                "맨 아래 할 일",
                "목록의 마지막 할 일을 선택합니다 (End도 됩니다)",
            ),
            (
                "todo_collapse",
                "하위 접기",
                "하위 할 일이 펼쳐져 있으면 접고, 아니면 상위 할 일로 이동합니다 (←도 됩니다)",
            ),
            (
                "todo_expand",
                "하위 펼치기",
                "하위 할 일이 접혀 있으면 펼치고, 펼쳐져 있으면 첫 하위 할 일로 이동합니다 (→도 됩니다)",
            ),
            ("todo_search", "할 일 검색", "검색 · 날짜별 보기 줄을 엽니다"),
        ],
    ),
    (
        "페이지",
        [
            ("todo_page_prev", "이전 페이지", "앞 페이지로 넘깁니다"),
            ("todo_page_next", "다음 페이지", "뒤 페이지로 넘깁니다"),
            (
                "todo_page_first",
                "첫 페이지",
                "맨 앞 페이지로 넘깁니다",
            ),
            ("todo_page_last", "마지막 페이지", "맨 뒤 페이지로 넘깁니다"),
            ("todo_page_new", "새 페이지", "맨 뒤에 새 페이지를 만들고 넘어갑니다"),
            (
                "todo_page_jump",
                "페이지 바로가기",
                "페이지 이름으로 찾아 이동하는 창을 엽니다",
            ),
        ],
    ),
    (
        "일반",
        [
            (
                "calendar",
                "캘린더 열기",
                "Task 기록과 날짜가 있는 할 일을 달력으로 보는 창을 엽니다",
            ),
            ("settings", "설정 열기", "이 설정창을 엽니다"),
            ("help", "도움말", "브라우저로 도움말을 엽니다"),
        ],
    ),
]
SHORTCUT_ROWS = [row for _group, rows in SHORTCUT_GROUPS for row in rows]

# Appearance 선택지 (값, 표시) - 값은 widget_config.THEMES / LEFT_SCALES / TODO_SCALES 와 같다
THEME_OPTIONS = [("dark", "다크"), ("light", "라이트"), ("system", "시스템")]
ON_OFF_OPTIONS = [(False, "끔"), (True, "켬")]
APP_ICON_LABELS = ("다크", "라이트")  # widget_config.APP_ICONS 순서
SCALE_NAMES = {90: "작게", 100: "보통", 115: "크게", 130: "아주 크게"}
POPUP_WIDTH_NAMES = {220: "좁게", 260: "보통", 320: "넓게", 380: "아주 넓게"}
POPUP_PREVIEW_TEXT = "회의자료 준비하기 (예시)"
# 위젯에 보이지 않는 Appearance 값 (알림 창) - 바꿔도 위젯 / 설정창을 다시 입히지 않는다
POPUP_KEYS = ("popup_width", "popup_scale")
# 값은 widget_config.PAGE_COUNTS 와 같다
PAGE_COUNT_OPTIONS = [("all", "하위 포함"), ("top", "최상위만")]
# 값은 widget_config.PAGE_BAR_POSITIONS 와 같다
PAGE_BAR_OPTIONS = [
    ("top", "위"),
    ("bottom", "아래"),
    ("left", "왼쪽"),
    ("right", "오른쪽"),
]
ACCENT_SWATCHES = [
    ("#4a7bd0", "파랑"),
    ("#3fa7a0", "청록"),
    ("#5aa45e", "초록"),
    ("#e0a030", "주황"),
    ("#e57373", "빨강"),
    ("#a77bd8", "보라"),
    ("#8e8e93", "회색"),
]
DEFAULT_FONT_LABEL = "기본 (맑은 고딕)"
EXPORT_HINT = "폴더를 고르면 지금 설정을 설정 파일로 저장합니다"
IMPORT_HINT = "내보낸 설정 파일을 고르면 지금 설정을 바꾸고 바로 적용합니다"
# {name}: 지금 프로필 (초기화는 지금 프로필의 DB 만 비운다)
RESET_HINT = "지금 프로필({name})의 할 일 · 페이지 · 삭제 이력 · Task 기록을 모두 지웁니다 (설정과 다른 프로필은 그대로 둡니다)"
PROFILE_FOLDER_HINT = (
    "프로필마다 파일이 하나씩 있습니다. 다른 PC에서 가져온 프로필 파일을 이 폴더에 넣으면 프로필 목록에 보입니다 "
    "(프로필 바꾸기: Task 영역 우클릭 → 프로필). 설정은 모든 프로필이 함께 씁니다"
)


def _settings_theme(cfg: dict) -> theme.Theme:
    """설정창의 테마: 다크 / 라이트와 강조색만 위젯 설정을 따른다."""
    a = widget_config.appearance(cfg)
    return theme.build(
        {**a, "background": "", "font_family": "", "todo_text_color": ""},
        theme.system_dark(),
    )


def _settings_style(t: theme.Theme) -> str:
    window_bg = SURFACES[t.dark][0]
    return (
        theme.button_style(t)
        + theme.popup_form_style(t)
        + f"""
    QWidget#settings {{ background: {window_bg}; }}
    QLabel {{
        background: transparent;
        color: {t.text_main};
        font-family: {t.font_family};
        font-size: 13px;
    }}
    QLabel#sub {{ color: {t.text_sub}; font-size: 11px; }}
    QLabel#section {{ font-size: 14px; font-weight: bold; }}
    QLabel#navIcon {{ font-size: 15px; color: {t.text_sub}; }}
    QLabel#version {{
        color: {t.text_sub};
        font-weight: bold;
        border: 1px solid transparent;
        padding: 6px;
    }}
    QFrame#card, QFrame#sidebar {{
        background: transparent;
        border: 1px solid transparent;
    }}
    QFrame#line {{ background: {t.line}; border: none; }}
    QPushButton#nav {{
        text-align: left;
        padding: 9px 12px;
        border: none;
        background: transparent;
        font-size: 13px;
    }}
    QPushButton#small, QPushButton#danger {{ padding: 4px 10px; }}
    QPushButton#danger {{ color: {t.text_warn}; }}
    QPushButton#segment {{ padding: 4px 12px; }}
    QPushButton#segment:checked {{ color: {t.on_accent}; }}
    QLabel#group {{ color: {t.text_sub}; font-size: 12px; font-weight: bold; }}
    QPushButton#remove {{
        background: transparent;
        color: {t.text_sub};
        border: none;
        padding: 0px;
    }}
    QPushButton#remove:hover {{ color: {t.text_warn}; }}
    QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
    QSlider:horizontal {{
        /* 기본 높이는 화면 배율이 클수록 줄어(175% 에서 13px) 핸들 위아래가 잘린다 */
        min-height: {SLIDER_HEIGHT}px;
    }}
    QSlider::groove:horizontal {{
        height: 4px;
        background: {t.overlay(50)};
        border-radius: 2px;
    }}
    QSlider::sub-page:horizontal {{
        background: {t.accent};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        width: {SLIDER_HANDLE}px;
        height: {SLIDER_HANDLE}px;
        margin: -{(SLIDER_HANDLE - 4) // 2}px 0;
        background: {t.text_main};
        border-radius: {SLIDER_HANDLE // 2}px;
    }}
    QScrollBar:vertical {{ background: transparent; width: 6px; margin: 0px; }}
    QScrollBar::handle:vertical {{
        background: {t.overlay(50)};
        border-radius: 3px;
        min-height: 20px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    """
    )


def _settings_boxes(t: theme.Theme) -> list:
    """설정창의 둥근 배경 / 테두리 (ui/painted 가 그림 - 스타일시트는 같은 두께의 투명 테두리만)"""
    _window_bg, card_bg = SURFACES[t.dark]
    card = painted.box(14, card_bg, t.overlay_color(22))
    return [
        (
            QPushButton,
            "nav",
            painted.box(
                8,
                hover_bg=t.overlay_color(14),
                checked_bg=t.overlay_color(22),
                checked_bar=t.accent,
            ),
        ),
        (
            QPushButton,
            "segment",
            replace(
                painted.button_box(t),
                checked_bg=QColor(t.accent),
                checked_border=QColor(t.accent),
            ),
        ),
        (QPushButton, "remove", None),
        (
            QPushButton,
            "danger",
            replace(
                painted.button_box(t),
                border=QColor(t.text_warn),
                hover_border=QColor(t.text_warn),
            ),
        ),
        (QLabel, "version", painted.box(14, None, t.overlay_color(40))),
        (QFrame, "card", card),
        (QFrame, "sidebar", card),
        *painted.form_rules(t),
        (QPushButton, None, painted.button_box(t)),
    ]


def _keys_overlap(a: str, b: str) -> bool:
    """두 단축키가 같거나 한쪽이 다른 쪽의 앞부분인지 ("G" 와 "G, G" - 앞 키에서 바로 실행되어 버린다)"""
    seq_a = QKeySequence(a, QKeySequence.PortableText)
    seq_b = QKeySequence(b, QKeySequence.PortableText)
    # Shift 로 치는 기호는 Shift 를 떼고 본다 ("<" 와 "Shift+<" 는 같은 키 - todo_panel.plain_symbol)
    combos_a = [plain_symbol(seq_a[i].toCombined()) for i in range(seq_a.count())]
    combos_b = [plain_symbol(seq_b[i].toCombined()) for i in range(seq_b.count())]
    shorter = min(len(combos_a), len(combos_b))
    return shorter > 0 and combos_a[:shorter] == combos_b[:shorter]


def _preset_icon(look: theme.Theme, dpr: float) -> QIcon:
    """추천 테마 미리보기: 위젯 배경 위에 강조색 점과 TODO 글자색 줄"""
    w, h = PRESET_ICON_SIZE.width(), PRESET_ICON_SIZE.height()
    pixmap = QPixmap(round(w * dpr), round(h * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(look.overlay_color(60), 1))
    painter.setBrush(QColor(look.bg))
    painter.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 4, 4)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(look.accent))
    painter.drawEllipse(QPointF(8.5, h / 2), 4, 4)
    painter.setBrush(QColor(look.todo_color))
    painter.drawRoundedRect(QRectF(16, h / 2 - 1.5, w - 21, 3), 1.5, 1.5)
    painter.end()
    return QIcon(pixmap)


def _line() -> QFrame:
    line = QFrame()
    line.setObjectName("line")
    line.setFixedHeight(1)
    return line


def _set_invalid(edit: QLineEdit, invalid: bool):
    """스타일시트의 [invalid="true"] 테두리를 켜고 끈다."""
    if edit.property("invalid") != invalid:
        edit.setProperty("invalid", invalid)
        edit.update()  # 테두리는 ui/painted 가 property("invalid") 를 보고 그린다


class _ResetButton(QPushButton):
    """되돌리기 버튼. ↺ 글자는 글꼴에 따라 모양이 깨지므로 왼쪽으로 굽은 화살표(↶)를 직접 그린다.
    둥근 배경 / 테두리는 ui/painted 가 그리고(objectName "small"), 크기는 ↺ 글자 자리를 그대로 쓴다."""

    def __init__(self, tooltip: str, parent=None):
        super().__init__("↺", parent)  # 크기(sizeHint)만 글자로 정한다 - 그리지는 않는다
        self.setObjectName("small")
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tooltip)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(self.palette().color(self.foregroundRole()), RESET_ICON_PEN)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        # 24칸 격자의 모양을 가운데에 RESET_ICON_PX 크기로
        scale = RESET_ICON_PX / 24
        painter.translate(QRectF(self.rect()).center())
        painter.scale(scale, scale)
        painter.translate(-12, -12)
        pen.setWidthF(RESET_ICON_PEN / scale)
        painter.setPen(pen)
        path = QPainterPath(QPointF(9, 14))  # 화살촉 <
        path.lineTo(4, 9)
        path.lineTo(9, 4)
        path.moveTo(4, 9)  # 몸통: 오른쪽으로 나가 반원을 돌아 아래에서 왼쪽으로
        path.lineTo(14.5, 9)
        path.arcTo(QRectF(9, 9, 11, 11), 90, -180)
        path.lineTo(11, 20)
        painter.drawPath(path)


class _ShortcutEdit(QKeySequenceEdit):
    """키 조합을 두 개까지 받는 입력칸 ("G, G" 처럼 이어 누르기 - 하나만 누르면 잠시 뒤 끝난다).
    Esc 는 단축키로 받지 않고 입력을 취소한다."""

    def __init__(self, keys: str, parent=None):
        super().__init__(QKeySequence(keys, QKeySequence.PortableText), parent)
        self.setMaximumSequenceLength(SHORTCUT_MAX_KEYS)
        self.setFixedWidth(KEY_EDIT_WIDTH)
        self._saved = self.keySequence()

    def set_saved(self, keys: str):
        self._saved = QKeySequence(keys, QKeySequence.PortableText)
        self.setKeySequence(self._saved)

    def keys(self) -> str:
        return self.keySequence().toString(QKeySequence.PortableText)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and event.modifiers() == Qt.NoModifier:
            self.setKeySequence(self._saved)
            self.clearFocus()
            return
        super().keyPressEvent(event)


class _NoWheelComboBox(QComboBox):
    """닫힌 상태에서는 휠로 바뀌지 않는 드롭다운 - 페이지를 스크롤하다 커서가 지나가며 값이 바뀌지 않도록
    휠은 부모(스크롤 영역)로 넘긴다. 열어서 고르거나 포커스를 준 뒤 방향키로만 바꾼다."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)  # 기본 WheelFocus 는 휠로 포커스를 가져간다

    def wheelEvent(self, event):
        event.ignore()


class _NoWheelSlider(QSlider):
    """휠로 바뀌지 않는 슬라이더 (_NoWheelComboBox 와 같은 이유) - 끌기 / 클릭 / 방향키로만 바꾼다."""

    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self.setFocusPolicy(Qt.StrongFocus)

    def wheelEvent(self, event):
        event.ignore()


class _DragHandle(QWidget):
    """스니펫 행 왼쪽 손잡이 (점 2 x 3, 직접 그림). 눌러 끄는 동안 위치를 알린다 - QDrag 대신 마우스 grab.
    끄는 중 Esc 는 canceled."""

    pressed = Signal()
    moved = Signal()
    released = Signal()
    canceled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(*SNIPPET_HANDLE_SIZE)
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip("끌어서 순서 바꾸기")
        self._color = QColor("#9e9e9e")
        self._dragging = False

    def set_color(self, color: str):
        self._color = QColor(color)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(self._color)
        w, h = self.width(), self.height()
        for col in (-1, 1):
            for row in (-1, 0, 1):
                painter.drawEllipse(QPointF(w / 2 + col * 2.5, h / 2 + row * 4.5), 1.3, 1.3)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self.setCursor(Qt.ClosedHandCursor)
            self.grabKeyboard()  # Esc 로 취소
            self.pressed.emit()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._dragging:
            self.moved.emit()

    def mouseReleaseEvent(self, event):
        if self._dragging and event.button() == Qt.LeftButton:
            self._stop()
            self.released.emit()

    def keyPressEvent(self, event):
        if self._dragging and event.key() == Qt.Key_Escape:
            self._stop()
            self.canceled.emit()
            return
        super().keyPressEvent(event)

    def _stop(self):
        self._dragging = False
        self.releaseKeyboard()
        self.setCursor(Qt.OpenHandCursor)


class _SnippetRow(QWidget):
    """[손잡이] `:트리거:` -> 문구 한 줄. 끄는 동안은 강조색 배경 (set_drag_color)"""

    changed = Signal()
    removed = Signal(object)  # _SnippetRow

    def __init__(self, trigger: str, text: str, parent=None):
        super().__init__(parent)
        self._drag_color = None
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.handle = _DragHandle(self)
        layout.addWidget(self.handle)

        self.name_edit = QLineEdit(trigger[1:-1] if trigger else "")
        self.name_edit.setPlaceholderText("idea")
        self.name_edit.setFixedWidth(TRIGGER_EDIT_WIDTH)
        self.text_edit = QLineEdit(text)
        self.text_edit.setPlaceholderText("바꿀 문구 (예: 💡)")
        for edit in (self.name_edit, self.text_edit):
            edit.editingFinished.connect(self.changed.emit)

        btn_remove = QPushButton("✕")
        btn_remove.setObjectName("remove")
        btn_remove.setFixedSize(20, 20)
        btn_remove.setCursor(Qt.PointingHandCursor)
        btn_remove.setToolTip("삭제")
        btn_remove.clicked.connect(lambda: self.removed.emit(self))

        layout.addWidget(QLabel(":"))
        layout.addWidget(self.name_edit)
        layout.addWidget(QLabel(":"))
        arrow = QLabel("→")
        arrow.setObjectName("sub")
        layout.addSpacing(6)
        layout.addWidget(arrow)
        layout.addSpacing(6)
        layout.addWidget(self.text_edit, 1)
        layout.addSpacing(4)
        layout.addWidget(btn_remove)

    def set_drag_color(self, color):
        """끄는 중이면 그 색(QColor)으로 행 배경을 칠한다 (None 이면 지움)"""
        self._drag_color = color
        self.update()

    def paintEvent(self, event):
        if self._drag_color is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 6, 6)
        painter.fillPath(path, self._drag_color)


class _ColorButton(QPushButton):
    """색 칩 + 값(#rrggbb / 테마 따름). 누르면 색 선택 창을 띄워 picked 로 알린다."""

    picked = Signal(str)  # "#rrggbb"

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self._title = title
        self._color = ""
        self.setObjectName("small")
        self.setCursor(Qt.PointingHandCursor)
        self.setIconSize(QSize(COLOR_CHIP_SIZE, COLOR_CHIP_SIZE))
        self.clicked.connect(self._pick)

    def set_color(self, value: str, theme_color: str):
        """value: 고른 색 ("" 이면 테마 따름) / theme_color: 테마 따름일 때 칩에 보일 색"""
        self._color = value or theme_color
        pixmap = QPixmap(COLOR_CHIP_SIZE, COLOR_CHIP_SIZE)
        pixmap.fill(QColor(self._color))
        self.setIcon(QIcon(pixmap))
        self.setText(value or "테마 따름")

    def _pick(self):
        color = pick_color(self._color, self._title)
        if color:
            self.picked.emit(color)


class _TagRow(QWidget):
    """사용자 태그 한 줄: [색] 이름 [✕]"""

    changed = Signal(object)  # _TagRow - 이름 / 색을 바꿈
    removed = Signal(object)  # _TagRow

    def __init__(self, tag: dict, parent=None):
        super().__init__(parent)
        self.tag_id = tag["id"]
        self.color = tag["color"]
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.color_button = _ColorButton("태그 색")
        self.color_button.set_color(self.color, "")
        self.color_button.picked.connect(self._on_color)
        self.name_edit = QLineEdit(tag["name"])
        self.name_edit.setMaxLength(widget_config.CUSTOM_TAG_NAME_MAX)
        self.name_edit.setPlaceholderText("이름")
        self.name_edit.editingFinished.connect(lambda: self.changed.emit(self))

        btn_remove = QPushButton("✕")
        btn_remove.setObjectName("remove")
        btn_remove.setFixedSize(20, 20)
        btn_remove.setCursor(Qt.PointingHandCursor)
        btn_remove.setToolTip("삭제 (이 태그를 붙인 할 일은 태그 없음으로 보입니다)")
        btn_remove.clicked.connect(lambda: self.removed.emit(self))

        layout.addWidget(self.color_button)
        layout.addWidget(self.name_edit, 1)
        layout.addWidget(btn_remove)

    def _on_color(self, color: str):
        self.color = color
        self.color_button.set_color(color, "")
        self.changed.emit(self)

    def name(self) -> str:
        return self.name_edit.text().strip()


class SettingsDialog(QWidget):
    shortcuts_changed = Signal(dict)  # {동작: PortableText} - 위젯이 단축키를 다시 건다
    # config 의 "appearance" 가 바뀜 - 위젯이 테마를 다시 입힌다
    appearance_changed = Signal()
    # 설정 가져오기 - 새 설정 dict. TaskPinApp 이 cfg 를 바꾸고 위젯 / 이 창에 다시 적용한다
    config_imported = Signal(dict)
    # config 의 "app_icon" 이 바뀜 - TaskPinApp 이 트레이 / 창 아이콘을 바꾼다
    app_icon_changed = Signal()
    task_history_changed = Signal()  # 좌패널 업무 이력 수 (Application)
    # 고정 페이지(미완료 / 캘린더) 표시를 바꿈 (Pages) - 위젯이 페이지 표시 / 최소 높이를 맞춘다
    fixed_pages_changed = Signal()
    # config 의 "opacity" 가 바뀜 (투명도 슬라이더) - 위젯이 바로 다시 칠한다 (저장은 이 창이)
    opacity_changed = Signal()
    # config 의 알림 창 폭 / 글자 크기(POPUP_KEYS)가 바뀜 - 위젯은 다시 입히지 않고 테마 값만 바꾼다
    popup_changed = Signal()
    # "모든 데이터 초기화" 로 DB 를 비움 - TaskPinApp 이 메모리의 할 일 / Task 상태를 다시 읽는다
    data_reset = Signal()
    # 사이드바 "도움말" - 지금 탭의 도움말 주제 (TAB_HELP_TOPICS)
    help_requested = Signal(str)

    _last_tab = 0  # 마지막으로 본 탭 (앱이 실행되는 동안만 - 다시 열면 그 탭부터)

    def __init__(self, cfg: dict, version_text: str, parent=None):
        """cfg: 위젯과 같은 설정 dict (여기서 고친 값을 바로 저장한다)"""
        # 항상 위에 둔 위젯(디버그 / 설정) 위에도 보이도록 최상위 힌트를 준다
        super().__init__(parent, Qt.Window | Qt.WindowStaysOnTopHint)
        self._cfg = cfg
        self._look = _settings_theme(cfg)  # 설정창 자신의 테마 (apply_theme)
        self._shortcut_edits = {}
        self._shortcut_notes = {}
        self._snippet_rows = []
        self._snippet_drag = None  # 끄는 스니펫 행 (끌기 전 순서는 _snippet_order)
        self._snippet_order = []
        self._snippet_scroll_timer = QTimer(self)
        self._snippet_scroll_timer.setInterval(SNIPPET_SCROLL_MS)
        self._snippet_scroll_timer.timeout.connect(self._snippet_auto_scroll)

        self.setObjectName("settings")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(*WINDOW_SIZE)
        self.setMinimumSize(560, 360)
        self.setStyleSheet(_settings_style(self._look))
        painted.set_boxes(self, _settings_boxes(self._look))

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 16, 12)
        root.setSpacing(20)
        root.addWidget(self._build_sidebar(version_text))

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_shortcuts_page())
        self.stack.addWidget(self._build_snippets_page())
        self.stack.addWidget(self._build_appearance_page())
        self.stack.addWidget(self._build_pages_page())
        self.stack.addWidget(self._build_application_page())
        root.addWidget(self.stack, 1)

        tab = SettingsDialog._last_tab if 0 <= SettingsDialog._last_tab < len(TABS) else 0
        self._nav_group.button(tab).setChecked(True)
        self.stack.setCurrentIndex(tab)
        # 단축키 입력칸이 처음부터 키를 가져가지 않도록
        self._nav_group.button(tab).setFocus()

    # ==================================================
    # 레이아웃
    # ==================================================
    def _build_sidebar(self, version_text: str) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(SIDEBAR_WIDTH)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(10, 12, 10, 12)
        layout.setSpacing(4)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for idx, (icon, name) in enumerate(TABS):
            btn = QPushButton()
            btn.setObjectName("nav")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setMinimumHeight(38)
            inner = QHBoxLayout(btn)
            inner.setContentsMargins(12, 0, 12, 0)
            inner.setSpacing(8)
            icon_label = QLabel(icon)
            icon_label.setObjectName("navIcon")
            icon_label.setFixedWidth(NAV_ICON_WIDTH)
            icon_label.setAlignment(Qt.AlignCenter)
            inner.addWidget(icon_label)
            inner.addWidget(QLabel(name), 1)
            for label in (icon_label, inner.itemAt(1).widget()):
                label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self._nav_group.addButton(btn, idx)
            layout.addWidget(btn)
        self._nav_group.idClicked.connect(self._show_tab)

        layout.addStretch(1)
        btn_help = QPushButton("?  도움말")
        btn_help.setObjectName("nav")
        btn_help.setCursor(Qt.PointingHandCursor)
        btn_help.setMinimumHeight(34)
        btn_help.setToolTip("지금 탭의 도움말을 브라우저로 엽니다")
        btn_help.clicked.connect(
            lambda: self.help_requested.emit(
                TAB_HELP_TOPICS[self.stack.currentIndex()]
            )
        )
        layout.addWidget(btn_help)
        version = QLabel(version_text)
        version.setObjectName("version")
        version.setAlignment(Qt.AlignCenter)
        layout.addWidget(version)
        return sidebar

    def _show_tab(self, idx: int):
        self.stack.setCurrentIndex(idx)
        SettingsDialog._last_tab = idx

    @staticmethod
    def _page(title: str, hint: str = ""):
        """섹션 제목 (+ 보조설명) + 둥근 카드. Returns (페이지, 카드, 카드 레이아웃)"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(8)
        section = QLabel(title)
        section.setObjectName("section")
        layout.addWidget(section)
        if hint:
            hint_label = QLabel(hint)
            hint_label.setObjectName("sub")
            hint_label.setWordWrap(True)
            layout.addWidget(hint_label)

        card, card_layout = SettingsDialog._card()
        layout.addWidget(card)
        return page, card, card_layout

    @staticmethod
    def _group_page(title: str, hint: str = ""):
        """섹션 제목 + 보조설명 + 스크롤되는 그룹 목록 (_add_group 으로 채운다).
        행이 많은 탭은 스크롤에 넣어야 창 높이를 넘을 때 행이 납작하게 눌리지 않는다.
        Returns (페이지, 그룹 레이아웃)"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(8)
        section = QLabel(title)
        section.setObjectName("section")
        layout.addWidget(section)
        if hint:
            hint_label = QLabel(hint)
            hint_label.setObjectName("sub")
            hint_label.setWordWrap(True)
            layout.addWidget(hint_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        container = QWidget()
        groups = QVBoxLayout(container)
        groups.setContentsMargins(0, 0, 6, 0)
        groups.setSpacing(8)
        scroll.setWidget(container)
        layout.addWidget(scroll, 1)
        return page, groups

    @staticmethod
    def _card():
        """둥근 카드. Returns (카드, 카드 레이아웃)"""
        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 6, 16, 6)
        card_layout.setSpacing(0)
        return card, card_layout

    @staticmethod
    def _add_row(card_layout: QVBoxLayout, title: str, subtitle: str, *controls):
        """좌측 제목/보조설명 + 우측 컨트롤 한 줄. 보조설명 라벨을 돌려준다."""
        if card_layout.count():
            card_layout.addWidget(_line())
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 10, 0, 10)
        layout.setSpacing(8)

        texts = QVBoxLayout()
        texts.setSpacing(2)
        texts.addWidget(QLabel(title))
        sub = QLabel(subtitle)
        sub.setObjectName("sub")
        texts.addWidget(sub)
        layout.addLayout(texts, 1)
        for control in controls:
            layout.addWidget(control)
        card_layout.addWidget(row)
        return sub

    # ==================================================
    # Keyboard Shortcuts
    # ==================================================
    def _build_shortcuts_page(self) -> QWidget:
        page, groups = self._group_page(
            "Keyboard Shortcuts",
            "위젯을 클릭해 둔 상태에서 동작합니다. 입력칸에 커서가 있으면 글자 키는 글자로 입력됩니다. "
            "G, G(gg)처럼 키를 두 번 이어 눌러 정할 수도 있습니다.\n"
            "할 일 선택 · 체크 · 단계 올리기 / 내리기 · 삭제 · 잘라내기 · 복사 · 붙여넣기 키는 할 일 목록을 클릭해 둔 상태에서 동작합니다. "
            "다음 키는 설정과 관계없이 늘 동작합니다: ↑↓←→ · Home/End · Delete · Ctrl+X/C/V · F2 수정(선택한 할 일이 없으면 "
            "페이지 이름 바꾸기) · Ctrl+Z 되돌리기 · Ctrl+Y / Ctrl+Shift+Z 다시 실행 · Esc 선택 해제",
        )
        current = widget_config.shortcuts(self._cfg)
        for group, rows in SHORTCUT_GROUPS:
            card_layout = self._add_group(groups, group)
            for action, title, subtitle in rows:
                self._add_shortcut_row(card_layout, action, title, subtitle, current)
        groups.addStretch(1)
        return page

    def _add_shortcut_row(
        self, card_layout: QVBoxLayout, action: str, title: str, subtitle: str, current
    ):
        """단축키 한 줄: [제목 / 설명] [키 입력칸] [↺ 기본값]"""
        edit = _ShortcutEdit(current[action])
        edit.editingFinished.connect(
            lambda a=action: self._set_shortcut(a, self._shortcut_edits[a].keys())
        )
        btn_reset = _ResetButton(
            f"기본값({widget_config.DEFAULT_SHORTCUTS[action]})으로 되돌리기"
        )
        btn_reset.clicked.connect(
            lambda _=False, a=action: self._set_shortcut(
                a, widget_config.DEFAULT_SHORTCUTS[a]
            )
        )
        self._shortcut_edits[action] = edit
        note = self._add_row(card_layout, title, subtitle, edit, btn_reset)
        # 설명이 길어도 줄을 넓히지 않게 (넓어지면 키 입력칸 / ↺ 가 오른쪽으로 밀려 잘린다)
        note.setWordWrap(True)
        self._shortcut_notes[action] = (note, subtitle)

    def _set_shortcut(self, action: str, keys: str):
        """겹치지 않으면 저장하고 위젯에 알린다. 겹치면 이전 값으로 되돌리고 경고한다."""
        current = widget_config.shortcuts(self._cfg)
        edit = self._shortcut_edits[action]
        clash = next(
            (
                other
                for other, k in current.items()
                if other != action and k and keys and _keys_overlap(k, keys)
            ),
            None,
        )
        if clash is not None:
            edit.set_saved(current[action])
            clash_title = next(t for a, t, _ in SHORTCUT_ROWS if a == clash)
            self._show_shortcut_note(
                action, f"'{clash_title}' 단축키와 겹칩니다", warn=True
            )
            return
        self._show_shortcut_note(action)
        edit.set_saved(keys)
        if current[action] == keys:
            return
        current[action] = keys
        self._cfg["shortcuts"] = current
        widget_config.save_config(self._cfg)
        self.shortcuts_changed.emit(current)

    def _show_shortcut_note(self, action: str, message: str = "", warn: bool = False):
        label, default_text = self._shortcut_notes[action]
        label.setText(message or default_text)
        label.setStyleSheet(f"color: {self._look.text_warn};" if warn else "")

    # ==================================================
    # Snippets
    # ==================================================
    def _build_snippets_page(self) -> QWidget:
        page, card, card_layout = self._page(
            "Snippets",
            "할 일 · 업무명 · 페이지 이름을 입력할 때 :idea:처럼 줄임말을 입력하면 정해 둔 문구로 바뀝니다. "
            "앞뒤 콜론(:)은 자동으로 붙습니다. 왼쪽 손잡이를 끌어 순서를 바꿉니다.",
        )
        card_layout.setContentsMargins(16, 12, 10, 12)

        self._snippet_scroll = QScrollArea()
        self._snippet_scroll.setWidgetResizable(True)
        self._snippet_scroll.setFrameShape(QFrame.NoFrame)
        self._snippet_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        container = QWidget()
        self._snippet_layout = QVBoxLayout(container)
        self._snippet_layout.setContentsMargins(0, 0, 6, 0)
        self._snippet_layout.setSpacing(6)
        self._snippet_layout.addStretch(1)
        self._snippet_scroll.setWidget(container)
        card_layout.addWidget(self._snippet_scroll)

        for trigger, text in snippets.from_config(self._cfg).items():
            self._append_snippet_row(trigger, text)

        btn_add = QPushButton("+ 추가")
        btn_add.setObjectName("small")
        btn_add.setCursor(Qt.PointingHandCursor)
        btn_add.clicked.connect(self._add_snippet)
        add_row = QHBoxLayout()
        add_row.addWidget(btn_add)
        add_row.addStretch(1)
        page.layout().addLayout(add_row)
        page.layout().setStretchFactor(card, 1)
        return page

    def _append_snippet_row(self, trigger: str, text: str) -> _SnippetRow:
        row = _SnippetRow(trigger, text)
        row.changed.connect(self._save_snippets)
        row.removed.connect(self._remove_snippet)
        row.handle.set_color(self._look.text_sub)
        row.handle.pressed.connect(lambda r=row: self._start_snippet_drag(r))
        row.handle.moved.connect(self._move_snippet_drag)
        row.handle.released.connect(lambda: self._end_snippet_drag(cancel=False))
        row.handle.canceled.connect(lambda: self._end_snippet_drag(cancel=True))
        # 맨 뒤의 stretch 앞에 넣는다
        self._snippet_layout.insertWidget(self._snippet_layout.count() - 1, row)
        self._snippet_rows.append(row)
        return row

    def _add_snippet(self):
        """빈 행을 맨 뒤에 넣고 트리거 칸으로 커서를 옮긴 뒤 그 행이 보이게 스크롤한다.
        넣은 직후에는 레이아웃이 끝나지 않아 행이 (0, 0) 에 있고 스크롤 범위도 옛 크기다 - 그대로 맞추면
        맨 위로 간다. 카드 / 스크롤 영역으로 크기가 전해지려면 레이아웃 요청이 여러 번 돌아야 하므로,
        지금 할 수 있는 만큼 끝내고 맞춘 뒤 이벤트 루프가 한 바퀴 돈 다음에 한 번 더 맞춘다."""
        row = self._append_snippet_row("", "")
        row.name_edit.setFocus()
        self._snippet_layout.activate()
        QApplication.sendPostedEvents(None, QEvent.LayoutRequest)
        self._snippet_scroll.ensureWidgetVisible(row)
        QTimer.singleShot(0, self, lambda: self._snippet_scroll.ensureWidgetVisible(row))

    # ---- 스니펫 순서 끌기 (손잡이를 누른 채 위아래로 - 행이 실시간으로 자리를 바꾼다) ----
    def _start_snippet_drag(self, row: _SnippetRow):
        self._snippet_drag = row
        self._snippet_order = list(self._snippet_rows)
        color = QColor(self._look.accent)
        color.setAlpha(SNIPPET_DRAG_ALPHA)
        row.set_drag_color(color)
        self._snippet_scroll_timer.start()

    def _cursor_y(self) -> int:
        """커서 y (스니펫 목록 container 좌표)"""
        container = self._snippet_scroll.widget()
        return container.mapFromGlobal(QCursor.pos()).y()

    def _move_snippet_drag(self):
        """끄는 행을 커서 자리로: 다른 행 가운데보다 아래에 있으면 그 뒤로"""
        row = self._snippet_drag
        if row is None:
            return
        y = self._cursor_y()
        others = [other for other in self._snippet_rows if other is not row]
        index = sum(1 for other in others if other.geometry().center().y() < y)
        if self._snippet_rows.index(row) != index:
            self._place_snippet_row(row, index)

    def _place_snippet_row(self, row: _SnippetRow, index: int):
        self._snippet_rows.remove(row)
        self._snippet_rows.insert(index, row)
        self._snippet_layout.removeWidget(row)
        self._snippet_layout.insertWidget(index, row)  # 맨 뒤 stretch 앞 (행 순서 = 목록 순서)

    def _snippet_auto_scroll(self):
        """끄는 중 커서가 목록 위 / 아래 끝에 있으면 그쪽으로 스크롤하고 자리를 다시 맞춘다."""
        viewport = self._snippet_scroll.viewport()
        y = viewport.mapFromGlobal(QCursor.pos()).y()
        bar = self._snippet_scroll.verticalScrollBar()
        if y < SNIPPET_SCROLL_MARGIN:
            bar.setValue(bar.value() - SNIPPET_SCROLL_STEP)
        elif y > viewport.height() - SNIPPET_SCROLL_MARGIN:
            bar.setValue(bar.value() + SNIPPET_SCROLL_STEP)
        else:
            return
        self._move_snippet_drag()

    def _end_snippet_drag(self, cancel: bool):
        """놓으면 그 순서로 저장, Esc 면 끌기 전 순서로 되돌린다."""
        row = self._snippet_drag
        if row is None:
            return
        self._snippet_drag = None
        self._snippet_scroll_timer.stop()
        row.set_drag_color(None)
        if cancel:
            for index, original in enumerate(self._snippet_order):
                if self._snippet_rows.index(original) != index:
                    self._place_snippet_row(original, index)
        elif self._snippet_rows != self._snippet_order:
            self._save_snippets()
        self._snippet_order = []

    def _remove_snippet(self, row: _SnippetRow):
        self._snippet_rows.remove(row)
        self._snippet_layout.removeWidget(row)
        row.deleteLater()
        self._save_snippets()

    def _save_snippets(self):
        """올바른 행만 저장한다. 빈 칸 / 중복 트리거는 빨간 테두리로 표시만 한다."""
        seen = set()
        saved = []
        for row in self._snippet_rows:
            name = row.name_edit.text().strip()
            text = row.text_edit.text()
            trigger = snippets.normalize_trigger(name)
            blank = not name and not text  # 막 추가한 빈 행은 표시하지 않는다
            name_ok = trigger is not None and trigger not in seen
            _set_invalid(row.name_edit, not blank and not name_ok)
            _set_invalid(row.text_edit, not blank and not text)
            if name_ok and text:
                seen.add(trigger)
                saved.append([trigger, text])
        if saved != self._cfg.get("snippets"):
            self._cfg["snippets"] = saved
            widget_config.save_config(self._cfg)

    # ==================================================
    # Appearance
    # ==================================================
    def _build_pages_page(self) -> QWidget:
        """Pages: 고정 페이지(미완료 / 캘린더) 표시 + 페이지 표시 위치 / 할 일 수 + 스크롤 기억.
        고정 페이지 표시는 페이지 칩 우클릭 메뉴와 같은 값이다 (어느 쪽에서 바꿔도 서로 맞춘다)."""
        page, groups = self._group_page(
            "Pages", "할 일 페이지를 보여 주는 방식과 동작을 정합니다. 바꾸면 위젯에 바로 적용됩니다."
        )

        # ---- 고정 페이지 ----
        card_layout = self._add_group(groups, "고정 페이지")
        box, self._show_pending_group = self._segmented(
            ON_OFF_OPTIONS, lambda on: self._set_fixed_page("show_pending_page", on)
        )
        self._add_row(
            card_layout,
            "미완료 페이지",
            "맨 앞에 '미완료' 페이지를 둡니다. 모든 페이지에서 리마인더가 있는 할 일을 시각 순으로 모아 보여 줍니다",
            box,
        ).setWordWrap(True)
        box, self._show_calendar_group = self._segmented(
            ON_OFF_OPTIONS, lambda on: self._set_fixed_page("show_calendar_page", on)
        )
        self._add_row(
            card_layout,
            "캘린더 페이지",
            "'미완료' 다음에 달력 페이지를 둡니다. 켜면 달력과 고른 날의 할 일이 들어가도록 위젯의 최소 높이가 커집니다",
            box,
        ).setWordWrap(True)

        # ---- 표시 ----
        card_layout = self._add_group(groups, "표시")
        box, self._page_bar_group = self._segmented(
            PAGE_BAR_OPTIONS, lambda v: self._set_appearance("page_bar", v)
        )
        # 버튼이 4개라 보조설명은 줄바꿈해서 카드 폭을 넓히지 않게 한다 (넓어지면 오른쪽이 잘린다)
        self._add_row(
            card_layout,
            "페이지 표시 위치",
            "위 · 아래: 페이지 이름 탭과 점, 왼쪽 · 오른쪽: 점만 보입니다",
            box,
        ).setWordWrap(True)
        box, self._page_count_group = self._segmented(
            PAGE_COUNT_OPTIONS, lambda v: self._set_appearance("page_count", v)
        )
        self._add_row(
            card_layout,
            "페이지 할 일 수",
            "페이지 이름 옆 숫자에 하위 할 일까지 셀지, 최상위 할 일만 셀지 정합니다 (완료하지 않은 할 일만 셉니다)",
            box,
        ).setWordWrap(True)

        # ---- 동작 ----
        card_layout = self._add_group(groups, "동작")
        box, self._remember_scroll_group = self._segmented(
            ON_OFF_OPTIONS, self._set_remember_scroll
        )
        self._add_row(
            card_layout,
            "페이지 스크롤 기억",
            "다른 페이지에 갔다 돌아오면 보던 자리로 스크롤합니다 (앱을 켜 둔 동안만 기억하고, 프로필을 바꾸면 맨 위부터 보입니다)",
            box,
        ).setWordWrap(True)
        groups.addStretch(1)
        self._refresh_pages()
        return page

    def _set_fixed_page(self, key: str, on: bool):
        self._cfg[key] = on
        widget_config.save_config(self._cfg)
        self.fixed_pages_changed.emit()

    def refresh_pages(self):
        """저장된 값으로 Pages 탭의 고정 페이지 / 스크롤 기억 표시를 맞춘다 (페이지 칩 우클릭으로 바꿨을 수 있다).
        페이지 표시 위치 / 할 일 수는 appearance 라 _refresh_appearance 가 맞춘다."""
        self._refresh_pages()

    def _refresh_page_display(self):
        """페이지 표시 위치 / 할 일 수 (appearance 값이지만 Pages 탭에 있다)"""
        a = widget_config.appearance(self._cfg)
        self._page_bar_group.button(
            [value for value, _ in PAGE_BAR_OPTIONS].index(a["page_bar"])
        ).setChecked(True)
        self._page_count_group.button(
            [value for value, _ in PAGE_COUNT_OPTIONS].index(a["page_count"])
        ).setChecked(True)

    def _refresh_pages(self):
        self._refresh_page_display()
        self._show_pending_group.button(
            int(widget_config.show_pending_page(self._cfg))
        ).setChecked(True)
        self._show_calendar_group.button(
            int(widget_config.show_calendar_page(self._cfg))
        ).setChecked(True)
        self._remember_scroll_group.button(
            int(widget_config.remember_scroll(self._cfg))
        ).setChecked(True)

    def _build_appearance_page(self) -> QWidget:
        page, groups = self._group_page(
            "Appearance",
            "바꾸면 위젯에 바로 적용됩니다. 설정창은 테마(다크 / 라이트)와 강조색만 따릅니다.",
        )

        # ---- 위젯 전체 ----
        card_layout = self._add_group(groups, "위젯 전체")
        box, self._theme_group = self._segmented(
            THEME_OPTIONS, lambda v: self._set_appearance("theme", v)
        )
        self._add_row(card_layout, "테마", "시스템을 고르면 Windows 설정의 앱 모드(다크 / 라이트)를 따릅니다", box)
        self._preset_combo = self._build_preset_combo()
        self._add_row(
            card_layout,
            "추천 테마",
            "강조색 · 배경색 · 글자색을 한 번에 바꿉니다",
            self._preset_combo,
        ).setWordWrap(True)
        self._add_row(
            card_layout,
            "강조색",
            "버튼 · 체크박스 · 업무명 테두리 · 선택 표시",
            self._build_swatches(),
        )
        self._bg_button = _ColorButton("배경색")
        self._bg_button.picked.connect(lambda c: self._set_appearance("background", c))
        self._add_row(
            card_layout,
            "배경색",
            "배경색을 고르면 글자색은 배경에 어울리고 잘 읽히는 색으로 자동으로 맞춰집니다",
            self._bg_button,
            self._reset_button(lambda: self._set_appearance("background", "")),
        )
        self._opacity_slider = _NoWheelSlider(Qt.Horizontal)
        self._opacity_slider.setRange(0, widget_config.TRANSPARENCY_MAX)
        self._opacity_slider.setFixedWidth(OPACITY_SLIDER_WIDTH)
        self._opacity_slider.setCursor(Qt.PointingHandCursor)
        self._opacity_value = QLabel()
        self._opacity_value.setObjectName("sub")
        self._opacity_value.setFixedWidth(34)
        self._opacity_value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._opacity_slider.valueChanged.connect(self._on_opacity_changed)
        self._opacity_slider.sliderReleased.connect(
            lambda: widget_config.save_config(self._cfg)
        )
        self._add_row(
            card_layout,
            "투명도",
            f"위젯 배경을 비쳐 보이게 합니다 (최대 {widget_config.TRANSPARENCY_MAX}%)",
            self._opacity_slider,
            self._opacity_value,
        )
        box, self._fade_text_group = self._segmented(
            ON_OFF_OPTIONS, lambda v: self._set_appearance("fade_text", v)
        )
        self._add_row(
            card_layout,
            "글자도 함께 투명",
            "켜면 투명도가 글자까지 투명하게 합니다 (끄면 배경만)",
            box,
        )
        self._font_combo = self._build_font_combo()
        self._add_row(card_layout, "폰트", "위젯과 알림 창의 글꼴", self._font_combo)

        # ---- Task 영역 (좌패널) ----
        card_layout = self._add_group(groups, "Task 영역")
        box, self._left_scale_group = self._segmented(
            [(s, SCALE_NAMES[s]) for s in widget_config.LEFT_SCALES],
            lambda v: self._set_appearance("left_scale", v),
        )
        self._add_row(card_layout, "글자 크기", "이름 · 시간 · 버튼", box)

        # ---- 할 일 영역 (우패널) ----
        card_layout = self._add_group(groups, "할 일 영역")
        box, self._todo_scale_group = self._segmented(
            [(s, SCALE_NAMES[s]) for s in widget_config.TODO_SCALES],
            lambda v: self._set_appearance("todo_scale", v),
        )
        self._add_row(card_layout, "글자 크기", "할 일 목록과 입력칸", box)
        self._todo_color_button = _ColorButton("할 일 글자색")
        self._todo_color_button.picked.connect(
            lambda c: self._set_appearance("todo_text_color", c)
        )
        self._add_row(
            card_layout,
            "글자색",
            "완료한 할 일은 흐린 색으로 보입니다",
            self._todo_color_button,
            self._reset_button(lambda: self._set_appearance("todo_text_color", "")),
        )
        box, self._strike_group = self._segmented(
            ON_OFF_OPTIONS, lambda v: self._set_appearance("todo_strike", v)
        )
        self._add_row(
            card_layout, "완료 항목 취소선", "체크한 할 일에 취소선을 긋습니다", box
        )
        box, self._row_lines_group = self._segmented(
            ON_OFF_OPTIONS, lambda v: self._set_appearance("todo_row_lines", v)
        )
        self._add_row(
            card_layout, "행 구분선", "할 일 사이에 옅은 가로선을 긋습니다", box
        )
        box, self._guides_group = self._segmented(
            ON_OFF_OPTIONS, lambda v: self._set_appearance("todo_guides", v)
        )
        self._add_row(
            card_layout,
            "하위 가이드 선",
            "하위 할 일 왼쪽에 상위에서 내려오는 강조색 세로선을 긋습니다",
            box,
        ).setWordWrap(True)

        # ---- 리마인더 알림 창 ----
        card_layout = self._add_group(groups, "알림 창 (리마인더)")
        box, self._popup_width_group = self._segmented(
            [(w, POPUP_WIDTH_NAMES[w]) for w in widget_config.POPUP_WIDTHS],
            lambda v: self._set_appearance("popup_width", v),
        )
        self._popup_width_sub = self._add_row(card_layout, "크기", "", box)
        box, self._popup_scale_group = self._segmented(
            [(s, SCALE_NAMES[s]) for s in widget_config.POPUP_SCALES],
            lambda v: self._set_appearance("popup_scale", v),
        )
        self._add_row(card_layout, "글자 크기", "창 크기도 함께 커지고 작아집니다", box)
        # 실제 알림 창과 같은 크기 / 테마로 그린 예시 (값을 바꿀 때마다 다시 만든다).
        # 예시 칸 높이는 가장 큰 알림 창 높이로 고정한다 - 크기를 바꿀 때 아래 행이 오르내리지 않게
        card_layout.addWidget(_line())
        preview_row = QWidget()
        preview_layout = QVBoxLayout(preview_row)
        preview_layout.setContentsMargins(0, 10, 0, 12)
        preview_layout.setSpacing(8)
        preview_sub = QLabel("실제 크기 예시 · 높이는 내용에 맞춰집니다")
        preview_sub.setObjectName("sub")
        preview_layout.addWidget(preview_sub)
        self._popup_preview_box = QWidget()
        self._popup_preview_layout = QVBoxLayout(self._popup_preview_box)
        self._popup_preview_layout.setContentsMargins(0, 0, 0, 0)
        self._popup_preview_layout.addStretch(1)
        preview_layout.addWidget(self._popup_preview_box)
        self._popup_preview = None
        self._popup_preview_heights = {}  # 글꼴 -> 가장 큰 알림 창 높이 (예시 칸 높이)
        card_layout.addWidget(preview_row)

        # ---- 사용자 태그 (우패널 우클릭 "태그" 의 "태그 없음" 아래에 보인다) ----
        card_layout = self._add_group(groups, "할 일 태그")
        tags_box = QWidget()
        self._tag_layout = QVBoxLayout(tags_box)
        self._tag_layout.setContentsMargins(0, 10, 0, 10)
        self._tag_layout.setSpacing(6)
        self._tag_empty = QLabel(
            "추가한 태그가 없습니다. 할 일 우클릭 → 태그 → '+ 태그 추가…'로도 추가할 수 있습니다."
        )
        self._tag_empty.setObjectName("sub")
        self._tag_empty.setWordWrap(True)
        self._tag_layout.addWidget(self._tag_empty)
        btn_add_tag = QPushButton("+ 태그 추가")
        btn_add_tag.setObjectName("small")
        btn_add_tag.setCursor(Qt.PointingHandCursor)
        btn_add_tag.clicked.connect(self._add_tag)
        add_row = QHBoxLayout()
        add_row.addWidget(btn_add_tag)
        add_row.addStretch(1)
        self._tag_layout.addLayout(add_row)
        card_layout.addWidget(tags_box)
        self._tag_rows = []
        self._rebuild_tag_rows()
        groups.addStretch(1)

        btn_reset_all = QPushButton("전체 기본값으로")
        btn_reset_all.setObjectName("small")
        btn_reset_all.setCursor(Qt.PointingHandCursor)
        btn_reset_all.clicked.connect(
            lambda: self._save_appearance(dict(widget_config.DEFAULT_APPEARANCE))
        )
        bottom = QHBoxLayout()
        bottom.addWidget(btn_reset_all)
        bottom.addStretch(1)
        page.layout().addLayout(bottom)  # 스크롤 밖 (늘 보이게)

        self._refresh_appearance()
        return page

    # ---- 사용자 태그 ----
    def _rebuild_tag_rows(self):
        for row in self._tag_rows:
            self._tag_layout.removeWidget(row)
            row.deleteLater()
        self._tag_rows = []
        tags = widget_config.custom_tags(self._cfg)
        for idx, tag in enumerate(tags):
            row = _TagRow(tag)
            row.changed.connect(self._on_tag_changed)
            row.removed.connect(self._remove_tag)
            # 빈 안내 라벨 다음, "+ 태그 추가" 줄 앞
            self._tag_layout.insertWidget(1 + idx, row)
            self._tag_rows.append(row)
        self._tag_empty.setVisible(not tags)

    def _save_tags(self, tags: list):
        """위젯 쪽("+ 태그 추가…")에서 그사이 추가한 태그를 지우지 않도록 cfg 의 목록을 고쳐서 넘긴다."""
        self._cfg["custom_tags"] = widget_config.custom_tags({"custom_tags": tags})
        widget_config.save_config(self._cfg)
        self.appearance_changed.emit()  # 위젯이 태그 막대를 다시 그린다

    def _on_tag_changed(self, row: _TagRow):
        tags = widget_config.custom_tags(self._cfg)
        for tag in tags:
            if tag["id"] == row.tag_id:
                tag["name"], tag["color"] = row.name() or row.color, row.color
        if not row.name():
            row.name_edit.setText(row.color)  # 이름을 비우면 색 코드로
        self._save_tags(tags)

    def _remove_tag(self, row: _TagRow):
        self._save_tags(
            [t for t in widget_config.custom_tags(self._cfg) if t["id"] != row.tag_id]
        )
        self._rebuild_tag_rows()

    def _add_tag(self):
        dialog = TagDialog(parent=self)
        if dialog.exec_over(self):
            widget_config.add_custom_tag(self._cfg, dialog.name(), dialog.color())
            self._save_tags(self._cfg["custom_tags"])
            self._rebuild_tag_rows()

    def _add_group(self, groups: QVBoxLayout, title: str) -> QVBoxLayout:
        """그룹 제목 + 카드. 카드 레이아웃을 돌려준다."""
        label = QLabel(title)
        label.setObjectName("group")
        card, card_layout = self._card()
        groups.addWidget(label)
        groups.addWidget(card)
        return card_layout

    @staticmethod
    def _segmented(options: list, on_pick):
        """하나만 고르는 버튼 묶음. options: [(값, 표시)]
        Returns (위젯, QButtonGroup) - 버튼 id 는 options 의 index"""
        box = QWidget()
        layout = QHBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        group = QButtonGroup(box)
        for idx, (_value, label) in enumerate(options):
            btn = QPushButton(label)
            btn.setObjectName("segment")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            group.addButton(btn, idx)
            layout.addWidget(btn)
        # idClicked 는 사용자가 누를 때만 온다 (setChecked 로 맞출 때는 오지 않음)
        group.idClicked.connect(lambda idx: on_pick(options[idx][0]))
        return box, group

    @staticmethod
    def _reset_button(slot) -> QPushButton:
        btn = _ResetButton("테마 색으로 되돌리기")
        btn.clicked.connect(slot)
        return btn

    def _build_swatches(self) -> QWidget:
        box = QWidget()
        layout = QHBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self._swatches = []
        for color, name in ACCENT_SWATCHES:
            btn = self._swatch_button(name)
            btn.clicked.connect(
                lambda _=False, c=color: self._set_appearance("accent", c)
            )
            self._swatches.append((color, btn))
            layout.addWidget(btn)
        self._custom_accent = self._swatch_button("직접 선택")
        self._custom_accent.clicked.connect(self._pick_accent)
        layout.addWidget(self._custom_accent)
        return box

    @staticmethod
    def _swatch_button(tooltip: str) -> QPushButton:
        btn = QPushButton()
        btn.setFixedSize(SWATCH_SIZE, SWATCH_SIZE)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setToolTip(tooltip)
        return btn

    def _paint_swatch(self, btn: QPushButton, fill: str, ring: str, text: str = ""):
        btn.setText(text)
        btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {self._look.text_sub};"
            " border: 2px solid transparent; padding: 0px; font-size: 12px; }"
        )
        painted.set_box(
            btn,
            painted.box(
                SWATCH_SIZE / 2, None if fill == "transparent" else fill, ring, width=2
            ),
        )

    def _on_opacity_changed(self, percent: int):
        """투명도 슬라이더: 위젯에 바로 반영한다. 끄는 중에는 저장하지 않고(놓을 때 저장),
        키보드 / 클릭 조작만 바로 저장한다."""
        widget_config.set_transparency(self._cfg, percent)
        self._opacity_value.setText(f"{percent}%")
        self.opacity_changed.emit()
        if not self._opacity_slider.isSliderDown():
            widget_config.save_config(self._cfg)

    def refresh_opacity(self):
        """위젯 헤더 슬라이더로 투명도를 바꿈: 이 창의 슬라이더를 맞춘다."""
        self._refresh_opacity()

    def _refresh_opacity(self):
        percent = widget_config.transparency(self._cfg)
        self._opacity_slider.blockSignals(True)  # 맞추는 것이 다시 저장하지 않도록
        self._opacity_slider.setValue(percent)
        self._opacity_slider.blockSignals(False)
        self._opacity_value.setText(f"{percent}%")

    def _pick_accent(self):
        color = pick_color(widget_config.appearance(self._cfg)["accent"], "강조색")
        if color:
            self._set_appearance("accent", color)

    def _build_font_combo(self) -> QComboBox:
        combo = _NoWheelComboBox()
        combo.setFixedWidth(FONT_COMBO_WIDTH)
        combo.setMaxVisibleItems(12)
        combo.addItem(DEFAULT_FONT_LABEL, "")
        # 한글을 쓸 수 있는 폰트만. '@' 로 시작하는 것은 세로쓰기용이라 뺀다
        for family in QFontDatabase.families(QFontDatabase.Korean):
            if family.startswith("@"):
                continue
            combo.addItem(family, family)
            preview = QFont(family)
            preview.setPixelSize(13)
            combo.setItemData(combo.count() - 1, preview, Qt.FontRole)
        # activated 는 사용자가 고를 때만 온다
        combo.activated.connect(
            lambda idx: self._set_appearance("font_family", combo.itemData(idx))
        )
        return combo

    def _build_preset_combo(self) -> QComboBox:
        """추천 테마 드롭다운: 기본 | 다크 배경 | 라이트 배경 순으로 구분선을 넣어 묶는다.
        지금 색이 어느 추천 테마와도 다르면 "사용자 지정"(placeholder - 목록에는 없음)을 보인다."""
        combo = _NoWheelComboBox()
        combo.setFixedWidth(PRESET_COMBO_WIDTH)
        combo.setIconSize(PRESET_ICON_SIZE)
        combo.setPlaceholderText(CUSTOM_PRESET_LABEL)
        group = None
        for preset in widget_config.COLOR_PRESETS:
            if combo.count() and preset["dark"] != group:
                combo.insertSeparator(combo.count())
            group = preset["dark"]
            combo.addItem(preset["name"], preset["id"])
            combo.setItemData(combo.count() - 1, preset["desc"], Qt.ToolTipRole)
        # activated 는 사용자가 고를 때만 온다 (같은 항목을 다시 골라도 와서 바꾼 색을 되돌린다)
        combo.activated.connect(lambda idx: self._apply_preset(combo.itemData(idx)))
        return combo

    def _apply_preset(self, preset_id: str):
        preset = next(p for p in widget_config.COLOR_PRESETS if p["id"] == preset_id)
        if "transparency" in preset:  # 저장은 _save_appearance 가 함께
            widget_config.set_transparency(self._cfg, preset["transparency"])
        self._save_appearance(
            widget_config.with_preset(
                widget_config.appearance(self._cfg), preset, theme.system_dark()
            )
        )

    def _refresh_presets(self, a: dict):
        """추천 테마 미리보기(기본은 지금 테마의 색)와 지금 색에 맞는 항목을 맞춘다."""
        system_dark = theme.system_dark()
        dpr = self.devicePixelRatioF()
        for preset in widget_config.COLOR_PRESETS:
            look = theme.build(
                widget_config.with_preset(a, preset, system_dark), system_dark
            )
            self._preset_combo.setItemIcon(
                self._preset_combo.findData(preset["id"]), _preset_icon(look, dpr)
            )
        preset_id = widget_config.color_preset(a, system_dark)
        self._preset_combo.setCurrentIndex(
            self._preset_combo.findData(preset_id) if preset_id else -1
        )

    def _set_appearance(self, key: str, value):
        current = widget_config.appearance(self._cfg)
        if current[key] == value:
            return
        current[key] = value
        if key in POPUP_KEYS:
            # 알림 창 폭 / 글자 크기는 위젯에 보이지 않는다 - 위젯 / 설정창을 다시 입히지 않고(깜빡임)
            # 테마 값만 바꾸고(TaskPinApp, 팝업은 띄울 때 읽음) 이 창은 예시만 다시 그린다
            self._cfg["appearance"] = current
            widget_config.save_config(self._cfg)
            self.popup_changed.emit()
            self._refresh_popup(current)
            return
        self._save_appearance(current)

    def _save_appearance(self, values: dict):
        self._cfg["appearance"] = values
        widget_config.save_config(self._cfg)
        self.appearance_changed.emit()
        self.apply_theme()

    def apply_theme(self):
        """설정창에도 테마(다크 / 라이트, 강조색)를 다시 입히고 Appearance 표시를 맞춘다.
        "시스템" 테마에서 Windows 앱 모드가 바뀔 때 TaskPinApp 도 부른다."""
        self._look = _settings_theme(self._cfg)
        self.setStyleSheet(_settings_style(self._look))
        painted.set_boxes(self, _settings_boxes(self._look))
        if self.isVisible():
            os_win.set_dark_title_bar(int(self.winId()), self._look.dark)
        for row in self._snippet_rows:
            row.handle.set_color(self._look.text_sub)
        self._refresh_appearance()

    def _refresh_appearance(self):
        """저장된 값으로 Appearance 컨트롤 표시를 맞춘다."""
        a = widget_config.appearance(self._cfg)
        look = self._look  # 배경색 / 글자색을 고르지 않았을 때(테마 따름) 칩에 보일 색
        ids = [value for value, _ in THEME_OPTIONS]
        self._theme_group.button(ids.index(a["theme"])).setChecked(True)
        self._refresh_presets(a)
        for color, btn in self._swatches:
            ring = look.text_main if color == a["accent"] else color
            self._paint_swatch(btn, color, ring)
        custom = all(color != a["accent"] for color, _ in ACCENT_SWATCHES)
        if custom:
            self._paint_swatch(self._custom_accent, a["accent"], look.text_main)
        else:
            self._paint_swatch(self._custom_accent, "transparent", look.text_sub, "+")
        self._bg_button.set_color(a["background"], look.bg)
        self._fade_text_group.button(int(a["fade_text"])).setChecked(True)
        # 테마 따름이면 위젯이 실제로 쓰는 글자색 (배경색을 고르면 배경에 맞춘 색 - manager/colors)
        self._todo_color_button.set_color(
            a["todo_text_color"], theme.build(a, theme.system_dark()).todo_color
        )
        self._strike_group.button(int(a["todo_strike"])).setChecked(True)
        self._row_lines_group.button(int(a["todo_row_lines"])).setChecked(True)
        self._guides_group.button(int(a["todo_guides"])).setChecked(True)
        self._refresh_opacity()
        if hasattr(self, "_page_bar_group"):  # Pages 탭은 Appearance 뒤에 만든다
            self._refresh_page_display()
        self._left_scale_group.button(
            widget_config.LEFT_SCALES.index(a["left_scale"])
        ).setChecked(True)
        self._todo_scale_group.button(
            widget_config.TODO_SCALES.index(a["todo_scale"])
        ).setChecked(True)
        self._refresh_popup(a)

        idx = self._font_combo.findData(a["font_family"])
        # 저장된 폰트가 지워졌으면 이름만 남겨 둔다 (Qt 가 대체 폰트로 그림)
        if idx < 0:
            self._font_combo.addItem(f"{a['font_family']} (없음)", a["font_family"])
            idx = self._font_combo.count() - 1
        self._font_combo.setCurrentIndex(idx)

    def _refresh_popup(self, a: dict):
        """알림 창 폭 / 글자 크기 버튼과 폭 설명, 예시를 a(appearance)에 맞춘다."""
        self._popup_width_group.button(
            widget_config.POPUP_WIDTHS.index(a["popup_width"])
        ).setChecked(True)
        self._popup_scale_group.button(
            widget_config.POPUP_SCALES.index(a["popup_scale"])
        ).setChecked(True)
        # 글자 크기를 바꾸면 창 크기도 같은 배율로 (ReminderPopup)
        self._popup_width_sub.setText(
            f"폭 {theme.px(a['popup_width'], a['popup_scale'])}px"
        )
        self._rebuild_popup_preview(a)

    @staticmethod
    def _preview_popup(a: dict) -> ReminderPopup:
        """설정창 테마가 아니라 실제 팝업과 같은 위젯 테마(배경색 / 폰트 포함)로 그린 알림 창 예시"""
        due = datetime.now().astimezone().replace(second=0, microsecond=0)
        return ReminderPopup(
            "",
            POPUP_PREVIEW_TEXT,
            due,
            look=theme.build(a, theme.system_dark()),
            preview=True,
        )

    def _popup_preview_height(self, a: dict) -> int:
        """가장 큰 알림 창(가장 큰 글자 배율, 폭마다 줄바꿈이 달라 모든 폭 중 가장 높은 것)의 높이.
        높이는 글꼴에 따라 달라서 글꼴마다 한 번만 잰다."""
        key = a["font_family"]
        if key not in self._popup_preview_heights:
            heights = []
            for width in widget_config.POPUP_WIDTHS:
                popup = self._preview_popup(
                    {
                        **a,
                        "popup_width": width,
                        "popup_scale": max(widget_config.POPUP_SCALES),
                    }
                )
                heights.append(popup.height())
                popup.deleteLater()
            self._popup_preview_heights[key] = max(heights)
        return self._popup_preview_heights[key]

    def _rebuild_popup_preview(self, a: dict):
        """알림 창 예시를 지금 설정으로 다시 만든다. 예시 칸 높이는 가장 큰 알림 창에 맞춰 고정이라
        크기를 바꿔도 아래 행이 움직이지 않고, 바꾸는 동안 칸만 한 번에 다시 그린다."""
        box = self._popup_preview_box
        box.setUpdatesEnabled(False)
        if self._popup_preview is not None:
            self._popup_preview_layout.removeWidget(self._popup_preview)
            self._popup_preview.deleteLater()
        box.setFixedHeight(self._popup_preview_height(a))
        self._popup_preview = self._preview_popup(a)
        self._popup_preview_layout.insertWidget(
            0, self._popup_preview, 0, Qt.AlignLeft | Qt.AlignTop
        )
        box.setUpdatesEnabled(True)

    # ==================================================
    # Application: TODO 동작 / 설정 내보내기 / 가져오기
    # ==================================================
    def _build_application_page(self) -> QWidget:
        # 그룹이 늘어 창 높이를 넘으면 보조설명이 눌려 잘리므로 다른 탭처럼 스크롤에 넣는다
        page, layout = self._group_page("Application")

        # ---- 앱: 트레이 / 창 아이콘 ----
        card_layout = self._add_group(layout, "앱")
        box, self._app_icon_group = self._segmented(
            list(zip(widget_config.APP_ICONS, APP_ICON_LABELS)), self._set_app_icon
        )
        self._add_row(
            card_layout,
            "앱 아이콘",
            "트레이와 창의 아이콘 (바탕화면 · 시작 메뉴 바로가기 아이콘은 바뀌지 않습니다)",
            box,
        ).setWordWrap(True)

        # ---- Task: 좌패널 업무 이력 ----
        card_layout = self._add_group(layout, "Task")
        box, self._task_history_group = self._segmented(
            [
                (n, f"{n}개" if n else "끔")
                for n in widget_config.TASK_HISTORY_LIMITS
            ],
            self._set_task_history,
        )
        self._add_row(
            card_layout,
            "업무 이력",
            "가로 모드에서 시작 / 종료 시각 아래에 보여 줄 지난 Task 수 (최신 순)",
            box,
        ).setWordWrap(True)

        # ---- TODO: 삭제 확인 / 되돌릴 수 있는 삭제 수 ----
        card_layout = self._add_group(layout, "할 일")
        box, self._confirm_delete_group = self._segmented(
            ON_OFF_OPTIONS, self._set_confirm_delete
        )
        self._add_row(
            card_layout,
            "할 일 삭제 확인",
            "할 일 오른쪽 ✕나 우클릭 '삭제'로 지울 때 확인 창을 띄웁니다 ('다시 묻지 않음'으로 끈 확인 창도 여기서 다시 켭니다)",
            box,
        ).setWordWrap(True)
        box, self._undo_limit_group = self._segmented(
            [(n, f"{n}개") for n in widget_config.UNDO_LIMITS], self._set_undo_limit
        )
        self._add_row(
            card_layout,
            "되돌릴 수 있는 삭제",
            "할 일 우클릭 → 삭제 이력에서 되돌릴 수 있는 최근 삭제 횟수",
            box,
        ).setWordWrap(True)

        # ---- 설정 파일 ----
        card_layout = self._add_group(layout, "설정 파일")
        hint = QLabel(
            "설정을 파일로 내보내거나 가져옵니다. 할 일과 Task 기록은 들어가지 않습니다."
        )
        hint.setObjectName("sub")
        hint.setWordWrap(True)
        layout.insertWidget(layout.count() - 1, hint)  # 그룹 제목과 카드 사이
        btn_export = QPushButton("내보내기…")
        btn_export.clicked.connect(self._export_config)
        btn_import = QPushButton("가져오기…")
        btn_import.clicked.connect(self._import_config)
        for btn in (btn_export, btn_import):
            btn.setObjectName("small")
            btn.setCursor(Qt.PointingHandCursor)
        self._export_note = self._add_row(
            card_layout,
            "설정 내보내기",
            EXPORT_HINT,
            btn_export,
        )
        self._import_note = self._add_row(
            card_layout,
            "설정 가져오기",
            IMPORT_HINT,
            btn_import,
        )
        for note in (self._export_note, self._import_note):
            note.setWordWrap(True)

        # ---- 데이터: 프로필 폴더 / 모든 데이터 초기화 ----
        card_layout = self._add_group(layout, "데이터")
        btn_folder = QPushButton("폴더 열기")
        btn_folder.setObjectName("small")
        btn_folder.setCursor(Qt.PointingHandCursor)
        btn_folder.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(profiles.folder()))
        )
        self._add_row(
            card_layout, "프로필 폴더", PROFILE_FOLDER_HINT, btn_folder
        ).setWordWrap(True)
        btn_reset = QPushButton("초기화…")
        btn_reset.setObjectName("danger")
        btn_reset.setCursor(Qt.PointingHandCursor)
        btn_reset.clicked.connect(self._reset_data)
        self._reset_note = self._add_row(
            card_layout,
            "모든 데이터 초기화",
            "",  # 지금 프로필 이름이 들어간다 (refresh_profile)
            btn_reset,
        )
        self._reset_note.setWordWrap(True)
        self.refresh_profile()
        layout.addStretch(1)
        self._refresh_application()
        return page

    def _profile_name(self) -> str:
        return self._cfg.get("profile") or profiles.DEFAULT_NAME

    def refresh_profile(self):
        """프로필을 바꾸면(TaskPinApp) 초기화 설명의 프로필 이름을 맞춘다."""
        self._show_note(self._reset_note, RESET_HINT.format(name=self._profile_name()))

    def _set_app_icon(self, value: str):
        self._cfg["app_icon"] = value
        widget_config.save_config(self._cfg)
        self.app_icon_changed.emit()

    def _set_task_history(self, limit: int):
        self._cfg["task_history"] = limit
        widget_config.save_config(self._cfg)
        self.task_history_changed.emit()

    def _set_confirm_delete(self, on: bool):
        self._cfg["confirm_delete"] = on
        widget_config.save_config(self._cfg)

    def _set_undo_limit(self, limit: int):
        self._cfg["undo_limit"] = limit
        widget_config.save_config(self._cfg)

    def _set_remember_scroll(self, on: bool):
        self._cfg["remember_scroll"] = on
        widget_config.save_config(self._cfg)

    def _refresh_application(self):
        """저장된 값으로 Application 탭 표시를 맞춘다 (위젯의 확인 창에서 "다시 묻지 않음"을 켰을 수 있다)."""
        self._app_icon_group.button(
            widget_config.APP_ICONS.index(widget_config.app_icon(self._cfg))
        ).setChecked(True)
        self._task_history_group.button(
            widget_config.TASK_HISTORY_LIMITS.index(
                widget_config.task_history_limit(self._cfg)
            )
        ).setChecked(True)
        self._confirm_delete_group.button(
            int(widget_config.confirm_delete(self._cfg))
        ).setChecked(True)
        self._undo_limit_group.button(
            widget_config.UNDO_LIMITS.index(widget_config.undo_limit(self._cfg))
        ).setChecked(True)

    def _start_folder(self) -> str:
        return self._cfg.get("export_dir") or QStandardPaths.writableLocation(
            QStandardPaths.DocumentsLocation
        )

    def _show_note(self, label: QLabel, message: str, warn: bool = False):
        label.setText(message)
        label.setStyleSheet(f"color: {self._look.text_warn};" if warn else "")

    def _export_config(self):
        folder = QFileDialog.getExistingDirectory(
            self, "설정을 내보낼 폴더", self._start_folder()
        )
        if not folder:
            return
        try:
            path = widget_config.export_config(self._cfg, folder, datetime.now())
        except OSError as e:
            self._show_note(self._export_note, f"저장하지 못했습니다. {e}", warn=True)
            return
        self._show_note(self._export_note, f"저장했습니다: {os.path.normpath(path)}")
        self._cfg["export_dir"] = folder
        widget_config.save_config(self._cfg)

    def _import_config(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "설정 가져오기", self._start_folder(), "JSON (*.json)"
        )
        if not path:
            return
        new = widget_config.read_import(path)
        if new is None:
            self._show_note(
                self._import_note,
                "Task알림 설정 파일이 아니거나 읽지 못했습니다.",
                warn=True,
            )
            return
        dialog = ConfirmDialog(
            "설정 가져오기",
            "지금 설정을 이 파일의 설정으로 바꿀까요?",
            confirm_text="가져오기",
            note=os.path.basename(path),
            parent=self,
        )
        if not dialog.exec_over(self):
            return
        self.config_imported.emit(new)
        self._show_note(self._import_note, f"가져왔습니다: {os.path.basename(path)}")

    def _reset_data(self):
        """모든 데이터 초기화: 문구를 똑같이 입력해야 실행한다. 지우기 전에 데이터 폴더에 DB 백업을 남긴다
        (백업 이야기는 따로 하지 않는다). 백업하지 못하면 지우지 않는다."""
        dialog = ConfirmDialog(
            "모든 데이터 초기화",
            f"'{self._profile_name()}' 프로필의 할 일 · 페이지 · 삭제 이력 · Task 기록을 모두 지웁니다.\n"
            "지운 데이터는 앱에서 되돌릴 수 없습니다.",
            confirm_text="초기화",
            note=f"계속하려면 아래에 '{RESET_PHRASE}'를 입력하세요. 설정과 다른 프로필은 그대로 둡니다.",
            danger=True,
            confirm_phrase=RESET_PHRASE,
            parent=self,
        )
        if not dialog.exec_over(self):
            return
        try:
            db.reset_all(datetime.now())
        except (sqlite3.Error, OSError) as e:
            self._show_note(self._reset_note, f"초기화하지 못했습니다. {e}", warn=True)
            return
        self.data_reset.emit()
        self._show_note(self._reset_note, "모든 데이터를 초기화했습니다.")

    def reload_values(self):
        """설정 가져오기 뒤: 모든 탭의 표시를 바뀐 cfg 로 다시 맞춘다."""
        current = widget_config.shortcuts(self._cfg)
        for action, edit in self._shortcut_edits.items():
            edit.set_saved(current[action])
            self._show_shortcut_note(action)
        for row in list(self._snippet_rows):
            self._snippet_layout.removeWidget(row)
            row.deleteLater()
        self._snippet_rows = []
        for trigger, text in snippets.from_config(self._cfg).items():
            self._append_snippet_row(trigger, text)
        self._rebuild_tag_rows()
        self._refresh_application()
        self._refresh_pages()
        self.apply_theme()

    # ==================================================
    # 표시
    # ==================================================
    def show_front(self):
        """띄우고(이미 떠 있으면 그대로) 앞으로 올린다."""
        self._rebuild_tag_rows()  # 닫혀 있는 동안 위젯 태그 메뉴에서 추가했을 수 있다
        self._refresh_application()  # 위젯의 삭제 확인 창에서 "다시 묻지 않음"을 켰을 수 있다
        self._refresh_pages()  # 페이지 칩 우클릭으로 고정 페이지 표시를 바꿨을 수 있다
        self.showNormal()
        os_win.set_dark_title_bar(int(self.winId()), self._look.dark)
        self.raise_()
        self.activateWindow()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)
