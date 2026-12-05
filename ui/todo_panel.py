"""위젯 안의 TODO 리스트

- 목록 아래 입력창에서 Enter 로 바로 추가 (별도 창 없음). 입력칸 왼쪽 캘린더 버튼은 캘린더 창을 연다 (calendar_requested)
- 입력 중 `(@` 를 치면 리마인더 피커가 떠서 `(@YYYY-MM-DD HH:mm)` 토큰을 넣는다
- 입력 중 `:idea:` 같은 스니펫 트리거를 치면 설정한 문구(💡)로 바뀐다 (설정창 Snippets 탭)
- 체크하면 목록 아래로 (취소선은 Appearance 설정), 우클릭 메뉴 "완료 항목 정리"(선택 항목 / 이 페이지 /
  모든 페이지 - 경고 확인 창) 로 일괄 보관(DB 에는 남음)
- 하이픈만 3개 이상("---") 적은 할 일은 구분선(가로선)으로 그린다 (우클릭 "아래에 구분선 추가")
- 꺾쇠(›/⌄, 직접 그림)로 펼치면 펼친 하위 마지막 행까지 보이게 스크롤한다 (하위가 화면보다 길면 상위를 맨 위에 둔다)
- 더블클릭으로 그 자리에서 수정 (Enter/포커스 이동: 저장, Esc: 취소)
- 클릭으로 선택 (Ctrl: 하나씩 추가/빼기, Shift: 범위). 빈 곳 클릭 / Esc 로 해제.
  선택 테두리는 목록(container)이 그린다 - 화면에서 이어진 선택 행끼리는 테두리 하나로 묶는다.
  하위 레벨 가이드 선(강조색, 설정)과 행 구분선(설정)도 목록이 그린다.
  선택한 채로 입력하면 마지막으로 클릭한 항목의 하위로 들어간다 (구분선을 골랐으면 그 바로 아래로).
- 키보드: ↑↓ 선택 이동(선택이 없으면 마지막으로 고른 행, 없으면 보이는 영역 가운데부터) / ← 접기·상위로
  / → 펴기·첫 하위로 / 맨 위·맨 아래(gg / Shift+G) / 체크(Space)·단계 올리기(<)·내리기(>)·삭제·잘라내기·복사·붙여넣기
  - 모두 설정 단축키(set_nav_keys)
  / 고정 키(FIXED_NAV_KEYS): ↑↓←→ · Home/End · Delete · Ctrl+X/C/V / 수정은 고정 F2(선택이 없으면 페이지 이름)
  + 설정 단축키(기본 Enter, 창 단축키 - ClockWidget.apply_shortcuts).
  목록의 화살표 스크롤 대신 선택을 옮긴다. 메뉴 키(Shift+F10)는 지금 행 아래에 우클릭 메뉴를 띄운다.
- 잘라내기 / 복사 / 붙여넣기: 복사는 하위와 함께 사본을 담고(붙여넣을 때마다 새 할 일), 잘라내기는 흐리게
  표시해 두었다가 붙여넣으면 그 자리로 옮긴다 (다른 페이지로도). 지금 행 바로 아래에 넣는다.
  붙여넣으면 원래 레벨을 지킨다 (지금 행보다 깊으면 한 단계 아래까지). 시스템 클립보드에도 Markdown 체크리스트로 넣는다.
- 드래그로 순서/레벨 변경: 행 가운데에 놓으면 그 항목의 하위로, 행 사이에 놓으면 그 자리로.
  선택한 행을 끌면 선택 항목이 모두 함께 옮겨진다. Ctrl 을 누른 채 놓으면 복사(+ 표시), Shift / 그냥은 이동.
  (계층 규칙은 manager/todo_tree 참고 - 상위를 완료 / 해제하면 하위도 함께, 상위를 지우면 하위는 한 단계 위로)
- 우클릭 메뉴(구분선으로 묶음): 검색·페이지로 이동 / 모두 접기·펼치기 / 추가·아래에 구분선 추가·삭제·삭제 이력 /
  잘라내기·복사·붙여넣기 / 태그(체크박스 왼쪽 색 막대) / 완료 항목 정리·내보내기
  삭제는 되돌릴 수 있게 삭제 이력에 남는다 (manager/todo_trash). ✕ / 우클릭 "삭제" 는 지우기 전에 묻는다(설정).
  여러 개를 선택한 채 우클릭하면 선택 항목 전체에 적용된다.
  태그는 기본 6색 + 사용자 태그(config.json custom_tags, "+ 태그 추가…" / 설정창에서 관리)
- 행은 항목 id 로 기억해 두고 다시 쓴다 (다른 페이지 / 접힘 / 거름으로 숨은 행도 지우지 않음 - 페이지를 넘길 때
  행을 새로 만들지 않게). 지워지거나 보관된 항목의 행만 지운다.
- 페이지(엑셀 시트처럼 독립된 목록, manager/todo_pages): 위 / 아래 / 왼쪽 / 오른쪽의 페이지 표시(ui/page_bar)와
  Ctrl+PgUp / Ctrl+PgDown (맨 앞 / 맨 뒤 Ctrl+Shift+PgUp / PgDown, 새 페이지 Ctrl+T, 바로가기 창 F5 -
  ui/page_switcher) 로 넘긴다. 화면 / 검색 / 정리 / 내보내기는 지금 페이지, 리마인더는 모든 페이지.
  우클릭 "페이지로 이동"으로 선택 항목을 다른 페이지로 옮긴다.
- 맨 앞 고정 페이지 "미완료"(todo_pages.PENDING_ID): 모든 페이지에서 날짜가 있고 하지 않은 할 일을 시각 순 한 목록으로
  (행 끝에 원래 페이지 이름). 체크 / 수정 / 태그 / 삭제 / 복사와 우클릭 "원래 페이지에서 보기"(reveal_item)만 되고,
  추가 / 드래그 / 잘라내기 / 붙여넣기 / 단계 변경 / 구분선 / 페이지로 이동은 막는다 (모은 목록이라 자리가 없다).
- 그 다음 고정 페이지 "캘린더"(todo_pages.CALENDAR_ID): 목록 / 검색 줄 / 입력칸 대신 달력(ui/calendar_view.CalendarPane -
  점만 찍는 월간 보기 + 고른 날 목록)을 보인다. 데이터는 TaskPinApp 의 provider(set_calendar_provider)로 받는다.
  목록의 할 일은 체크 / 더블클릭으로 원래 페이지에서 보기 / 그날 할 일 추가(add_dated - 마지막으로 본 실제 페이지).
  두 고정 페이지(_fixed)에는 할 일을 넣을 자리가 없어 추가 / 자리 바꾸기를 막는다.
- reveal_item: 할 일의 페이지로 넘어가 접힌 상위를 펴고 골라 보인 뒤 행을 깜빡인다 (알림 팝업 클릭에도 씀).
- 되돌리기 / 다시 실행(Ctrl+Z / Ctrl+Y·Ctrl+Shift+Z, 설정 단축키 - 창 단축키): 저장할 때마다 마지막 저장 상태와
  비교해 한 걸음으로 쌓는다 (manager/todo_undo). 할 일 / 페이지 변경과 삭제 이력 · 보관(정리) 부수효과까지 되돌린다.
  프로필을 바꾸거나 초기화하면 비운다. 되돌린 뒤에는 바뀐 할 일의 페이지로 가서 골라 보인다.
- 본문이 `!` 로 시작하는 중요 항목은 `!` 를 빼고 글자마다 흐르는 무지개색으로 그린다 (미완료일 때만).
- 형제끼리는 미완료 -> 완료 순, 리마인더 항목이 시각순으로 위에 고정되고 나머지는 사용자가 정한 순서
- Ctrl+F / 우클릭 "검색": 목록 위에 [전체][오늘][지연][예정] 칩 + 검색칸 줄이 열린다 (manager/todo_filter).
  맞는 항목의 상위는 흐리게 함께 보인다. 거르는 중에는 드래그하지 않고, 할 일을 추가하면 전체 보기로 돌아간다.
  Esc: 검색어를 지우고, 비어 있으면 줄을 닫는다 (닫으면 필터도 풀림)
  검색어가 바뀔 때마다 맞는 글자를 노랗게 칠했다가 2초 뒤 서서히 지운다 (상위 문맥 행은 칠하지 않음)

드래그는 QDrag(Windows OLE DoDragDrop)를 쓰지 않고 행의 마우스 grab 으로 직접 처리한다.
OLE 드래그 루프 동안에는 휠이 오지 않고, 커서를 움직일 때만 자동 스크롤되기 때문이다.
"""

from contextlib import contextmanager
from datetime import UTC, datetime

from PySide6.QtCore import (
    QEvent,
    QKeyCombination,
    QPoint,
    QPointF,
    QRectF,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QContextMenuEvent,
    QCursor,
    QGuiApplication,
    QIcon,
    QKeySequence,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from manager import (
    calendar_data,
    colors,
    todo_export,
    todo_filter,
    todo_import,
    todo_pages,
    todo_store,
    todo_trash,
    todo_tree,
    todo_undo,
    widget_config,
)
from ui import menus, painted, theme
from ui.calendar_view import CalendarPane
from ui.confirm_dialog import ConfirmDialog
from ui.page_bar import PageBar
from ui.page_switcher import PageSwitcher
from ui.painted import CheckBox
from ui.reminder_picker import ReminderPicker
from ui.smooth_scroll import SmoothScroll
from ui.tag_dialog import TagDialog
from ui.text_input import (
    LineEdit,
    PreeditLineEdit,
    expand_snippet_later,
    py_cursor,
    utf16_pos,
)
from ui.theme import px

TRIGGER = "(@"
ROW_HOVER_ALPHA = 24  # 마우스를 올린 행 배경 (테마의 덧칠 색)
ROW_RADIUS = 4
SELECTED_BORDER = 2.0  # 선택한 행(이어진 행은 묶어서)의 강조색 테두리 두께(px)
DROP_BOX_BORDER = 2  # 드래그 중 하위로 들어갈 행 테두리(px)
DROP_LINE_WIDTH = 3  # 드래그 중 행 사이에 놓일 자리 표시선(px)
AUTO_SCROLL_MARGIN = (
    24  # 드래그 중 목록 위/아래 끝(과 그 바깥)에서 자동 스크롤되는 영역(px)
)
AUTO_SCROLL_MS = 30  # 자동 스크롤 주기 - 커서를 멈춰 두어도 계속 스크롤된다
AUTO_SCROLL_MAX_STEP = 20  # 끝에서 멀리 벗어날수록 빠르게, 한 번에 최대 이만큼(px)
DRAG_GHOST_OPACITY = 0.8  # 끌고 가는 행 그림
DRAG_BADGE = 16  # 끌고 가는 그림의 개수 / 복사(+) 배지 높이(px)
INDENT_STEP = 16  # 레벨 하나당 들여쓰기(px) - 체크박스 + 간격 (레벨 수 제한 없음)
# 본문(12px) 크기의 컬러 이모지는 테두리가 뭉개지므로 행에서는 조금 크게 그린다
EMOJI_PX = 14
ALARM_PX = 11  # 리마인더 시각 앞 알람 시계 아이콘 (시각 글자 11px 과 같은 높이)
TAG_BAR_WIDTH = 3  # 체크박스 왼쪽 태그 막대 (태그가 없어도 자리는 둔다)
TOGGLE_SIZE = 14  # 하위 접기/펼치기 꺾쇠 버튼 (하위가 없어도 자리는 둔다)
TOGGLE_CHEVRON = 6  # 꺾쇠 길이(px) - 접힘 › / 펼침 ⌄
TOGGLE_PEN = 1.5
TAG_BAR_GAP = 3  # 태그 막대 - 체크박스 간격 (체크박스 - 글자 간격보다 가깝게)
TAG_ICON_PX = 12
ROW_PAD = 4  # 행 좌우 여백 - hover 배경이 체크박스 / 삭제 버튼에 붙지 않게
GUIDE_ALPHA = 170  # 하위 레벨 가이드 선 (강조색, 1px) 불투명도
ROW_LINE_ALPHA = 40  # 행 구분선 (설정) - 위젯 구분선(t.line)과 같은 덧칠
SEPARATOR_ALPHA = 110  # 구분선 할 일("---")의 가로선 (테마의 덧칠 색)
SEPARATOR_GAP = 4  # 구분선 가로선과 양옆(태그 막대 / ✕ 자리) 사이
# 태그 (메뉴 이름, 색) - 키는 todo_store.TAGS 와 같다
TAG_COLORS = {
    "red": ("Red", "#ec5f5d"),
    "orange": ("Orange", "#f39a39"),
    "yellow": ("Yellow", "#f5cc45"),
    "green": ("Green", "#61c454"),
    "blue": ("Blue", "#3e8ef7"),
    "gray": ("Gray", "#98989d"),
}
PLACEHOLDER = "+ 할 일 추가 · (@ 리마인더"
PLACEHOLDER_CHILD = "+ 하위 할 일 추가 · Esc 선택 해제"
PLACEHOLDER_PENDING = "미완료 페이지에는 추가할 수 없습니다"
PLACEHOLDER_CALENDAR = "캘린더 페이지에는 추가할 수 없습니다"
SEARCH_PLACEHOLDER = "🔍 검색 · Esc 닫기"
EMPTY_TEXT = "할 일이 없습니다"
EMPTY_FILTERED_TEXT = "일치하는 할 일이 없습니다"
# 검색 줄의 날짜별 보기 칩 - 키는 todo_filter.VIEWS 와 같다
VIEW_LABELS = {"all": "전체", "today": "오늘", "overdue": "지연", "upcoming": "예정"}
# 검색 하이라이트: 검색어가 바뀌면 맞는 글자 배경을 칠해 두었다가 서서히 지운다
HIGHLIGHT_COLOR = "#f5cc45"  # 태그 Yellow 와 같은 색
HIGHLIGHT_ALPHA = 150  # 가장 진할 때의 불투명도 (0~255)
HIGHLIGHT_HOLD_MS = 2000
HIGHLIGHT_FADE_MS = 600
# 할 일 찾아 보여주기(알림 클릭 / "원래 페이지에서 보기")의 깜빡임: 강조색 배경이 두 번 맥박 치고 사라진다
FLASH_ALPHA = 90  # 가장 진할 때의 강조색 불투명도 (0~255)
FLASH_MS = 1400
# 중요 항목(본문이 `!` 로 시작) 무지개 글자가 흐르는 속도 - 보이는 중요 행이 있을 때만 돈다
RAINBOW_TICK_MS = 80
RAINBOW_PHASE_STEP = 0.012  # 한 번에 색상환을 도는 양 (한 바퀴 약 7초)


def _combo(key, modifiers=Qt.NoModifier) -> int:
    return QKeyCombination(modifiers, key).toCombined()


def plain_symbol(combo: int) -> int:
    """Shift 로 치는 기호(< > ? : 등)는 Shift 를 떼고 비교한다 - 설정에 "<" 로 두어도
    Shift+< 로 눌리고, 단축키 입력칸에서 눌러 "Shift+<" 로 저장돼도 같은 키로 본다 (글자 키 Shift+G 는 그대로)"""
    keys = QKeyCombination.fromCombined(combo)
    key = keys.key().value
    shift = keys.keyboardModifiers() & Qt.ShiftModifier
    if shift and 0x21 <= key <= 0x7E and not (0x41 <= key <= 0x5A):
        return QKeyCombination(
            keys.keyboardModifiers() & ~Qt.ShiftModifier, keys.key()
        ).toCombined()
    return combo


# 목록 키보드 이동 (TodoPanel.handle_nav_key) - 목록 스크롤 대신 선택을 옮긴다.
# 위 / 아래 / 접기 / 펼치기 / 맨 위 / 맨 아래 / 삭제 / 잘라내기 / 복사 / 붙여넣기는 설정 단축키
# (widget_config.LIST_SHORTCUTS). 아래 고정 키는 설정과 관계없이 늘 동작한다 (설정 키를 바꾸면 둘 다 된다)
FIXED_NAV_KEYS = {
    _combo(Qt.Key_Up): "todo_up",
    _combo(Qt.Key_Down): "todo_down",
    _combo(Qt.Key_Left): "todo_collapse",
    _combo(Qt.Key_Right): "todo_expand",
    _combo(Qt.Key_Home): "todo_first",
    _combo(Qt.Key_End): "todo_last",
    _combo(Qt.Key_Delete): "todo_delete",
    _combo(Qt.Key_X, Qt.ControlModifier): "todo_cut",
    _combo(Qt.Key_C, Qt.ControlModifier): "todo_copy",
    _combo(Qt.Key_V, Qt.ControlModifier): "todo_paste",
}
NAV_PENDING = "pending"  # 두 키 단축키("G, G")의 첫 키를 받아 다음 키를 기다리는 중
NAV_SEQUENCE_MS = 1000  # 두 키 단축키의 다음 키를 기다리는 시간
MODIFIER_KEYS = (Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt, Qt.Key_Meta)
NAV_SCROLL_MARGIN = 8  # 키보드로 옮긴 행 위아래로 남길 여유(px)
# 시작하고 쉬는 동안 다른 페이지 / 접힌 하위의 행을 조금씩 미리 만들어 둔다 (처음 넘길 때도 빠르게)
WARM_DELAY_MS = 1500
WARM_BATCH = 8  # 한 번에 만들 행 수 (UI 가 멈춰 보이지 않을 만큼)
WARM_STEP_MS = 15
ENTER_ICON_PX = 14  # 입력칸 오른쪽 Enter(↵) 아이콘 (QLineEdit 의 아이콘 칸 16px 안)
CALENDAR_ICON_PX = 15  # 입력칸 왼쪽 캘린더 버튼 아이콘
HISTORY_TEXT_PX = 180  # 우클릭 "삭제 이력" 항목의 본문 폭 (넘치면 말줄임)
CLEAR_ALL_PAGES_SHOWN = 4  # "모든 페이지" 정리 확인 창에 페이지별 개수를 보여줄 페이지 수


def _indent(depth: int) -> int:
    return depth * INDENT_STEP


def _tag_icon(color: str, outline: str = "") -> QIcon:
    """메뉴용 색 점. outline 을 주면 속이 빈 원 (태그 없음)"""
    ratio = 2  # 고해상도 화면에서도 매끄럽게
    pixmap = QPixmap(TAG_ICON_PX * ratio, TAG_ICON_PX * ratio)
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    rect = QRectF(1, 1, TAG_ICON_PX - 2, TAG_ICON_PX - 2)
    if outline:
        painter.setPen(QPen(QColor(outline), 1.2))
        painter.drawEllipse(rect)
    else:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(color))
        painter.drawEllipse(rect)
    painter.end()
    return QIcon(pixmap)


def _panel_style(t: theme.Theme) -> str:
    s = t.todo_scale
    return f"""
    QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
    QScrollBar:vertical {{
        background: transparent;
        width: 6px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical {{
        background: {t.overlay(50)};
        border-radius: 3px;
        min-height: 20px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    QLineEdit {{
        background: transparent;
        color: {t.todo_color};
        font-family: {t.font_family};
        font-size: {px(12, s)}px;
        border: 1px solid transparent;
        padding: 3px 6px;
        selection-background-color: {t.accent};
        selection-color: {t.on_accent};
    }}
    QPushButton#delete {{
        background: transparent;
        color: {t.text_sub};
        border: none;
        padding: 0px;
        font-size: {px(11, s)}px;
    }}
    QPushButton#delete:hover {{ color: {t.text_warn}; }}
    QPushButton#toggle {{ background: transparent; border: none; padding: 0px; }}
    QPushButton#pageAdd {{
        background: transparent;
        color: {t.text_sub};
        border: none;
        padding: 0px;
        font-size: {px(14, s)}px;
    }}
    QPushButton#pageAdd:hover {{ color: {t.accent}; }}
    QPushButton#chip {{
        background: transparent;
        font-family: {t.font_family};
        font-size: {px(11, s)}px;
        border: 1px solid transparent;
        padding: 2px 8px;
    }}
"""


class TodoInput(LineEdit):
    """`(@` 를 감지해 리마인더 피커를 띄우고, 스니펫 트리거를 문구로 바꾸는 입력창.
    Enter 는 창 단축키보다 먼저 받는다 (할 일 수정 단축키를 Enter 로 바꿔도 추가 / 수정이 되게 - LineEdit)"""

    escaped = Signal()
    focus_lost = Signal()

    def __init__(self, reminders_provider, snippets_provider, parent=None):
        """reminders_provider: () -> [(datetime, 본문)]  (피커에 보여줄 기존 리마인더)
        snippets_provider: () -> {트리거: 문구}"""
        super().__init__(parent)
        self._reminders_provider = reminders_provider
        self._snippets_provider = snippets_provider
        self._picker = None
        self._trigger_pos = 0
        self.textEdited.connect(self._on_text_edited)

    @property
    def picker_open(self) -> bool:
        return self._picker is not None

    def _on_text_edited(self, text: str):
        pos = py_cursor(self)
        if pos >= len(TRIGGER) and text[pos - len(TRIGGER) : pos] == TRIGGER:
            self.open_picker(pos)
        else:
            expand_snippet_later(self, self._snippets_provider)

    def open_picker(self, trigger_pos: int):
        self._trigger_pos = trigger_pos
        text = self.text()
        # 이미 토큰이 있으면(수정 중) 그 시각으로 시작
        existing = todo_store.parse_reminder(
            text[: trigger_pos - len(TRIGGER)] + text[trigger_pos:]
        )
        self._picker = ReminderPicker(existing, self._reminders_provider(), self)
        self._picker.picked.connect(self._insert_token)
        self._picker.closed.connect(self._on_picker_closed)
        self._picker.popup_for(self)

    def _insert_token(self, dt: datetime):
        text = self.text()
        # 토큰은 항목당 하나만 - 기존 토큰은 지우고 `(@` 자리에 새 토큰을 넣는다
        left = todo_store.REMINDER_RE.sub("", text[: self._trigger_pos - len(TRIGGER)])
        right = todo_store.REMINDER_RE.sub("", text[self._trigger_pos :])
        token = todo_store.format_token(dt)
        if right and not right.startswith(" "):
            token += " "
        self.setText(left + token + right)
        self.setCursorPosition(utf16_pos(self.text(), len(left) + len(token)))

    def _on_picker_closed(self):
        self._picker = None
        self.activateWindow()
        self.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.escaped.emit()
            return
        super().keyPressEvent(event)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        # 피커로 포커스가 넘어간 경우는 수정 중으로 본다
        if not self.picker_open:
            self.focus_lost.emit()


class _SearchEdit(PreeditLineEdit):
    """검색칸. Esc 는 FilterBar 가 처리한다."""

    escaped = Signal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.escaped.emit()
            return
        super().keyPressEvent(event)


class FilterBar(QWidget):
    """Ctrl+F / 우클릭 "검색" 으로 여는 줄: 날짜별 보기 칩 + 검색칸.
    한글은 조합 중인 글자까지 바로 걸러지도록 preedit 이 바뀔 때도 changed 를 보낸다."""

    changed = Signal()  # 보기 / 검색어가 바뀜
    close_requested = Signal()  # ✕ / 빈 검색칸에서 Esc

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 4, 0)
        root.setSpacing(4)

        chips = QHBoxLayout()
        chips.setSpacing(4)
        self._group = QButtonGroup(self)
        self._chips = {}
        for view in todo_filter.VIEWS:
            chip = painted.Chip(VIEW_LABELS[view])
            self._group.addButton(chip)
            self._chips[view] = chip
            chips.addWidget(chip)
        chips.addStretch(1)
        self._chips["all"].setChecked(True)
        self._group.buttonClicked.connect(lambda _button: self.changed.emit())
        root.addLayout(chips)

        search = QHBoxLayout()
        search.setSpacing(4)
        self.edit = _SearchEdit()
        self.edit.setPlaceholderText(SEARCH_PLACEHOLDER)
        self.edit.textChanged.connect(lambda _text: self.changed.emit())
        self.edit.preedit_changed.connect(self.changed.emit)
        self.edit.escaped.connect(self._on_escaped)
        btn_close = QPushButton("✕")
        btn_close.setObjectName("delete")
        btn_close.setFixedSize(16, 16)
        btn_close.setFocusPolicy(Qt.NoFocus)
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setToolTip("검색 닫기")
        btn_close.clicked.connect(self.close_requested.emit)
        search.addWidget(self.edit, 1)
        search.addWidget(btn_close)
        root.addLayout(search)

    def view(self) -> str:
        return next(view for view, chip in self._chips.items() if chip.isChecked())

    def query(self) -> str:
        return self.edit.full_text()

    def set_counts(self, counts: dict):
        """칩 글자에 개수 표시 ("오늘 2", 0 이면 이름만)"""
        for view, n in counts.items():
            label = VIEW_LABELS[view]
            self._chips[view].setText(f"{label} {n}" if n else label)

    def reset(self):
        """전체 보기 + 빈 검색어 (changed 는 보내지 않는다)"""
        self.blockSignals(True)
        self._chips["all"].setChecked(True)
        self.edit.clear()
        self.blockSignals(False)

    def _on_escaped(self):
        if self.edit.text():
            self.edit.clear()
        else:
            self.close_requested.emit()


class _ToggleButton(QPushButton):
    """하위 접기 / 펼치기 버튼. ▸/▾ 같은 글자는 글꼴에 따라 이모지(▶️)로 바뀌거나 깨지므로 꺾쇠를 직접 그린다.
    접힘: › (오른쪽) / 펼침: ⌄ (아래). 평소 흐린 글자색, 마우스를 올리면 강조색."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._collapsed = False
        self.setAttribute(Qt.WA_Hover, True)

    def set_collapsed(self, collapsed: bool):
        if collapsed != self._collapsed:
            self._collapsed = collapsed
            self.update()

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        t = theme.current()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(QColor(t.accent if self.underMouse() else t.text_sub), TOGGLE_PEN)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        center = QRectF(self.rect()).center()
        long, short = TOGGLE_CHEVRON / 2, TOGGLE_CHEVRON / 4
        if self._collapsed:
            points = [QPointF(-short, -long), QPointF(short, 0), QPointF(-short, long)]
        else:
            points = [QPointF(-long, -short), QPointF(0, short), QPointF(long, -short)]
        painter.drawPolyline(QPolygonF([center + point for point in points]))


class TodoRow(QWidget):
    toggled = Signal(str, bool)
    deleted = Signal(str)
    edited = Signal(str, str)
    collapse_toggled = Signal(str)
    clicked = Signal(
        object, object
    )  # TodoRow, Qt.KeyboardModifiers (드래그 없이 눌렀다 뗌)
    # 드래그: 시작 후의 이동 / 놓음 / Esc 취소는 이 행의 마우스 grab 으로 받아 패널에 넘긴다
    drag_started = Signal(object)  # TodoRow
    drag_moved = Signal()
    drag_released = Signal()
    drag_canceled = Signal()

    def __init__(self, reminders_provider, snippets_provider, tag_color, parent=None):
        """위젯만 만든다. 보여줄 항목은 set_state 로 정한다 (목록을 다시 만들 때 행을 재사용한다).
        tag_color: (태그 키) -> "#rrggbb" / None (태그 없음 또는 지워진 사용자 태그)"""
        super().__init__(parent)
        self.item = None
        self.depth = 0  # 레벨 (최상위 0)
        self.context = False
        self.separator = False  # 구분선 할 일 ("---") - 체크박스 / 글자 대신 가로선
        self.cut = False  # 잘라낸 항목 (붙여넣기 전까지 흐리게, TodoPanel 이 정함)
        self.mark_query = ""  # 검색 하이라이트할 검색어 (TodoPanel 이 정함)
        self.mark_level = 0.0  # 하이라이트 진하기 0~1 (0 이면 칠하지 않음)
        self.flash = 0.0  # 찾아 보여줄 때의 깜빡임 0~1 (TodoPanel._flash 가 정함)
        self.origin = ""  # 미완료 페이지에서 행 끝에 흐리게 붙이는 원래 페이지 이름
        self.important = False  # 무지개로 그린 중요 항목 ("!" 로 시작 + 미완료) - render 가 정함
        self.rainbow_phase = 0.0  # 무지개가 흐른 정도 (TodoPanel 의 타이머가 민다)
        self._tag_color = tag_color
        self._reminders_provider = reminders_provider
        self._snippets_provider = snippets_provider
        # 태그 막대에 지금 칠한 색. 바뀔 때만 스타일시트를 다시 건다 (위젯마다 스타일시트를 걸면
        # 행을 만들 때 느려지므로 태그 없는 행은 아무것도 걸지 않는다 - 빈 QFrame 은 투명)
        self._bar_color = None
        self._editing = False
        self._hover = False
        self._press_pos = None  # 드래그 시작 판정용 누른 지점
        self._dragging = False

        layout = QHBoxLayout(self)
        layout.setSpacing(6)  # 여백은 레벨에 따라 set_state 가 정한다
        self._layout = layout

        # 자식 위젯은 모두 이 행을 부모로 만든다 - 부모 없이 setVisible(True) 하면
        # 레이아웃에 들어가기 전까지 최상위 창으로 떠서 화면 가운데가 깜빡인다 (그리고 느리다)
        # 접기/펼치기 버튼. 하위가 없어도 자리는 비워 둬서 체크박스 위치를 맞춘다
        self.btn_toggle = _ToggleButton(self)
        self.btn_toggle.setObjectName("toggle")
        self.btn_toggle.setFixedSize(TOGGLE_SIZE, TOGGLE_SIZE)
        self.btn_toggle.setFocusPolicy(Qt.NoFocus)
        self.btn_toggle.setCursor(Qt.PointingHandCursor)
        self.btn_toggle.clicked.connect(
            lambda: self.collapse_toggled.emit(self.item["id"])
        )
        policy = self.btn_toggle.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.btn_toggle.setSizePolicy(policy)

        # 태그 막대 (행 높이만큼) + 체크박스. 태그가 없어도 막대 자리는 비워 둔다
        self.tag_bar = QFrame(self)
        self.tag_bar.setFixedWidth(TAG_BAR_WIDTH)
        lead = QHBoxLayout()
        lead.setSpacing(TAG_BAR_GAP)

        # 둥근 네모를 직접 그린다 (스타일시트 indicator 는 모서리가 계단처럼 깨짐)
        self.check = CheckBox(parent=self)
        self.check.setCursor(Qt.PointingHandCursor)
        self.check.setFocusPolicy(Qt.NoFocus)
        self.check.toggled.connect(lambda on: self.toggled.emit(self.item["id"], on))
        lead.addWidget(self.btn_toggle, 0, Qt.AlignTop)
        lead.addWidget(self.tag_bar)
        lead.addWidget(self.check, 0, Qt.AlignTop)

        self.label = QLabel(self)
        self.label.setTextFormat(Qt.RichText)
        # RichText 라벨은 기본값(링크 클릭)이면 마우스 이동을 삼켜서 행의 드래그가 시작되지 않는다
        self.label.setTextInteractionFlags(Qt.NoTextInteraction)
        self.label.setWordWrap(True)
        self.label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.label.setToolTip(
            "클릭하여 선택 · 더블클릭하여 수정 · 드래그하여 이동 (Ctrl: 복사)"
        )

        # 수정 입력칸은 처음 수정할 때 만든다 (행마다 미리 만들면 목록을 펼칠 때 느려진다)
        self.editor = None

        self.btn_delete = QPushButton("✕", self)
        self.btn_delete.setObjectName("delete")
        self.btn_delete.setFixedSize(16, 16)
        self.btn_delete.setFocusPolicy(Qt.NoFocus)
        self.btn_delete.setCursor(Qt.PointingHandCursor)
        self.btn_delete.setToolTip("삭제")
        self.btn_delete.clicked.connect(lambda: self.deleted.emit(self.item["id"]))
        # hover 할 때만 보이되, 숨겨도 자리는 유지해서 줄바꿈이 흔들리지 않게
        policy = self.btn_delete.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.btn_delete.setSizePolicy(policy)
        self.btn_delete.hide()

        layout.addLayout(lead)
        layout.addWidget(self.label, 1)
        layout.addWidget(self.btn_delete, 0, Qt.AlignTop)

    def set_state(
        self, item: dict, depth: int, context=False, has_children=False, origin=""
    ):
        """보여줄 항목과 자리를 (다시) 정하고 그린다.
        context: 검색 / 날짜별 보기에는 맞지 않지만 맞는 항목의 상위라서 보이는 행 (흐리게)
        has_children: 하위가 있으면 접기 꺾쇠 버튼을 보인다 (item["collapsed"] 가 방향을 정함)
        origin: 미완료 페이지에서 행 끝에 붙일 원래 페이지 이름 ("" 이면 붙이지 않음)
        구분선 할 일은 체크박스 / 글자를 숨기고 paintEvent 가 가로선을 긋는다."""
        self.item = item
        self.depth = depth
        self.context = context
        self.origin = origin
        self.separator = todo_store.is_separator(item["text"])
        self._layout.setContentsMargins(ROW_PAD + self.indent(), 2, ROW_PAD, 2)
        self.btn_toggle.setVisible(has_children)
        self.check.setVisible(not self.separator)
        self.label.setVisible(not self.separator and not self._editing)
        # 구분선은 숨긴 글자 칸이 자리를 지켜야 ✕ 가 오른쪽 끝에 남고 가로선이 행 끝까지 간다
        # (구분선은 고치지 않으므로 편집칸과 자리를 나눌 일이 없다)
        policy = self.label.sizePolicy()
        if policy.retainSizeWhenHidden() != self.separator:
            policy.setRetainSizeWhenHidden(self.separator)
            self.label.setSizePolicy(policy)
        # 표시만 맞춘다 - toggled 가 다시 완료 처리를 부르지 않게
        self.check.blockSignals(True)
        self.check.setChecked(item["done"])
        self.check.blockSignals(False)
        self.render()

    def indent(self) -> int:
        """레벨에 따른 왼쪽 들여쓰기(px)"""
        return _indent(self.depth)

    def render(self, now: datetime = None):
        now = now or datetime.now().astimezone()
        t = theme.current()
        s = t.todo_scale
        done = self.item["done"]
        # 구분선에는 태그 막대를 칠하지 않는다
        tag_color = None if self.separator else self._tag_color(self.item.get("tag"))
        collapsed = bool(self.item.get("collapsed"))
        self.check.set_box_size(px(12, s) + 2)  # 네모 12px(글자 배율) + 테두리
        self.btn_toggle.set_collapsed(collapsed)
        self.btn_toggle.setToolTip("하위 펼치기" if collapsed else "하위 접기")
        if tag_color != self._bar_color:
            self._bar_color = tag_color
            self.tag_bar.setStyleSheet(
                f"background: {tag_color}; border: none;"
                f" border-radius: {TAG_BAR_WIDTH // 2}px;"
                if tag_color
                else ""
            )
        line_style = f"font-family:{t.font_family}; font-size:{px(12, s)}px;"
        if self.separator:
            # 숨긴 글자 칸은 한 줄 높이만 - 행 높이가 보통 할 일과 같다. 가로선은 paintEvent
            self.label.setText(f'<div style="{line_style}">&nbsp;</div>')
            self.update()
            return
        emoji_style = f"font-size:{px(EMOJI_PX, s)}px;"
        # 중요 항목("!" 로 시작)은 "!" 를 빼고, 미완료면 글자마다 흐르는 무지개색 (완료 / 잘라냄 / 문맥 행은 보통)
        shown = todo_store.display_body(self.item["text"])
        self.important = (
            todo_store.is_important(self.item["text"])
            and not done
            and not self.cut
            and not self.context
        )
        marks, mark_style = (), ""
        if self.mark_level > 0 and not self.context:
            marks = todo_filter.match_spans(shown, self.mark_query)
            mark = QColor(HIGHLIGHT_COLOR)
            mark.setAlpha(round(HIGHLIGHT_ALPHA * self.mark_level))
            mark_style = f"background-color:{mark.name(QColor.HexArgb)};"
        char_colors = (
            colors.rainbow(len(shown), self.rainbow_phase, t.bg)
            if self.important
            else None
        )
        body = (
            todo_store.to_html(
                self.item["text"],
                emoji_style,
                marks,
                mark_style,
                body=shown,
                char_colors=char_colors,
            )
            or "&nbsp;"
        )
        if self.cut:
            color = t.text_dim  # 잘라낸 항목 - 붙여넣으면 옮겨진다
        else:
            color = t.text_sub if done or self.context else t.todo_color
        html = f'<span style="color:{color};">{body}</span>'
        if done and t.todo_strike:
            html = f"<s>{html}</s>"

        due = todo_store.due_at(self.item)
        if due is not None:
            # 알람 시계는 강조색 (지났으면 경고색, 완료했으면 흐리게)
            overdue = not done and due <= now
            chip_color = t.text_warn if overdue else t.text_sub
            icon_color = t.text_sub if done else (t.text_warn if overdue else t.accent)
            icon = painted.alarm_img(
                icon_color, px(ALARM_PX, s), self.devicePixelRatioF()
            )
            html += (
                f"&nbsp;{icon}&nbsp;"
                f'<span style="color:{chip_color}; font-size:{px(11, s)}px;">'
                f"{due:%m/%d %H:%M}</span>"
            )
        if self.origin:  # 미완료 페이지: 어느 페이지의 할 일인지 (이름의 이모지도 본문처럼 감싼다)
            origin = todo_store.to_html(self.origin, f"font-size:{px(12, s)}px;")
            html += (
                f'&nbsp;<span style="color:{t.text_sub}; font-size:{px(11, s)}px;">'
                f"· {origin}</span>"
            )
        self.label.setText(f'<div style="{line_style}">{html}</div>')

    # ---- 수정 ----
    @property
    def editing(self) -> bool:
        return self._editing

    def start_edit(self):
        if self.separator:
            return  # 구분선은 고치지 않는다 (지우고 다시 넣는다)
        if self.editor is None:
            self.editor = TodoInput(
                self._reminders_provider, self._snippets_provider, self
            )
            self.editor.returnPressed.connect(self._commit_edit)
            self.editor.focus_lost.connect(self._commit_edit)
            self.editor.escaped.connect(self._cancel_edit)
            self._layout.insertWidget(
                self._layout.indexOf(self.label) + 1, self.editor, 1
            )
        self._editing = True
        self.label.hide()
        self.editor.setText(self.item["text"])
        self.editor.show()
        self.editor.setFocus()
        self.editor.end(False)

    def commit_edit(self):
        """고치던 글자로 마친다 (프로필을 바꾸기 전 - TodoPanel.finish_editing)"""
        self._commit_edit()

    def cancel_edit(self):
        """고치던 칸을 저장하지 않고 닫는다 (TodoPanel.reload)"""
        self._cancel_edit()

    def _commit_edit(self):
        if not self._editing:
            return
        self._finish_edit()
        text = self.editor.text().strip()
        if text and text != self.item["text"]:
            self.edited.emit(self.item["id"], text)

    def _cancel_edit(self):
        if self._editing:
            self._finish_edit()

    def _finish_edit(self):
        self._editing = False
        if self.editor.hasFocus():
            # 포커스를 가진 편집칸을 숨기면 Qt 가 포커스를 다음 위젯으로 넘기며 목록을 그쪽으로
            # 스크롤한다 (맨 위로 튀기도 함). 먼저 목록(부모 container)으로 돌려 둔다
            self.parentWidget().setFocus(Qt.OtherFocusReason)
        self.editor.hide()
        self.label.show()

    # ---- 이벤트 ----
    def mouseDoubleClickEvent(self, event):
        # 글자 위 더블클릭으로 수정 (라벨은 마우스를 받지 않아 행으로 올라온다)
        if (
            not self._editing
            and not self.separator
            and self.label.geometry().contains(event.position().toPoint())
        ):
            self.start_edit()
            return
        super().mouseDoubleClickEvent(event)

    # 행의 누름은 선택 / 드래그용으로 받아서 위젯 창 이동으로 넘어가지 않게 한다
    def mousePressEvent(self, event):
        if not self._editing and event.button() == Qt.LeftButton:
            self._press_pos = event.position().toPoint()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            self.drag_moved.emit()
            return
        if self._press_pos is not None and (event.buttons() & Qt.LeftButton):
            moved = (event.position().toPoint() - self._press_pos).manhattanLength()
            if moved >= QApplication.startDragDistance():
                self._press_pos = None
                self._dragging = True
                self.grabKeyboard()  # Esc 로 취소
                self.drag_started.emit(self)
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._dragging:
            self._stop_drag()
            self.drag_released.emit()
            return
        if self._press_pos is not None and event.button() == Qt.LeftButton:
            self._press_pos = None
            self.clicked.emit(self, event.modifiers())
            return
        self._press_pos = None
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if self._dragging and event.key() == Qt.Key_Escape:
            self._stop_drag()
            self.drag_canceled.emit()
            return
        if self._dragging and event.key() in (Qt.Key_Control, Qt.Key_Shift):
            self.drag_moved.emit()  # 복사(Ctrl) / 이동 표시를 바로 바꾼다
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if self._dragging and event.key() in (Qt.Key_Control, Qt.Key_Shift):
            self.drag_moved.emit()
            return
        super().keyReleaseEvent(event)

    def _stop_drag(self):
        self._dragging = False
        self.releaseKeyboard()

    def enterEvent(self, event):
        self._hover = True
        self.btn_delete.show()
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.btn_delete.hide()
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        # 선택 테두리는 TodoPanel._paint_selection 이 목록 위에 그린다 (이어진 행을 묶기 위해)
        if not (self._hover or self.separator or self.flash > 0):
            return
        t = theme.current()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        if self._hover or self.flash > 0:
            path = QPainterPath()
            path.addRoundedRect(
                QRectF(self.rect().adjusted(self.indent(), 0, 0, 0)),
                ROW_RADIUS,
                ROW_RADIUS,
            )
            if self._hover:
                painter.fillPath(path, t.overlay_color(ROW_HOVER_ALPHA))
            if self.flash > 0:
                flash = QColor(t.accent)
                flash.setAlpha(round(FLASH_ALPHA * self.flash))
                painter.fillPath(path, flash)
        if self.separator:
            # 태그 막대 자리 뒤부터 ✕ 자리 앞까지 (✕ 는 숨어도 자리를 둔다)
            left = self.tag_bar.geometry().right() + 1 + SEPARATOR_GAP
            right = self.btn_delete.geometry().left() - SEPARATOR_GAP
            y = self.height() // 2 + 0.5  # 픽셀 가운데 - 1px 선이 흐려지지 않게
            alpha = SEPARATOR_ALPHA // 2 if self.cut else SEPARATOR_ALPHA
            painter.setPen(QPen(t.overlay_color(alpha), 1))
            painter.drawLine(QPointF(left, y), QPointF(right, y))


class TodoPanel(QWidget):
    """TODO 목록 + 입력창. 상태는 todo_store 로 바로바로 저장한다. (선택 상태는 저장하지 않음)"""

    # 우클릭 "내보내기" - todo_export.KINDS 중 하나 ("page" 현재 페이지 / "all" 전체 페이지 / "archived" 보관 항목)
    export_requested = Signal(str)
    # 우클릭 "가져오기" - todo_import.MODES 중 하나 ("single" 한 페이지로 / "sections" 섹션마다 페이지로)
    import_requested = Signal(str)
    page_changed = Signal(int)  # 지금 페이지가 바뀜 - 페이지 id (위젯이 cfg 에 저장)
    # 페이지 우클릭 "미완료 페이지 표시"를 바꿈 - 보일지 (위젯이 cfg 에 저장)
    pending_visibility_changed = Signal(bool)
    # 페이지 우클릭 "캘린더 페이지 표시"를 바꿈 - 보일지 (위젯이 cfg 에 저장)
    calendar_visibility_changed = Signal(bool)
    calendar_filters_changed = Signal(dict)  # 캘린더 페이지의 보이기 칩 (위젯이 cfg 에 저장)
    items_changed = Signal()  # 목록을 다시 그림 (할 일이 바뀌었을 수 있다 - 캘린더 창이 다시 읽는다)
    pages_changed = Signal()  # 페이지 목록 / 지금 페이지가 바뀜 (캘린더 창의 페이지 드롭다운)
    calendar_requested = Signal()  # 입력칸 왼쪽 캘린더 버튼 - 위젯이 캘린더 창을 띄운다
    task_open_requested = Signal(object)  # 캘린더 페이지에서 진행 중 Task 를 누름 (calendar_data.Entry)

    def __init__(
        self,
        snippets_provider,
        custom_tags_provider,
        add_custom_tag,
        undo_limit_provider,
        confirm_delete,
        page_id=None,
        show_pending=None,
        remember_scroll=None,
        show_calendar=None,
        calendar_filters=None,
        parent=None,
    ):
        """snippets_provider: () -> {트리거: 문구} (입력칸 스니펫 치환)
        custom_tags_provider: () -> [{"id", "name", "color"}] (사용자 태그, widget_config.custom_tags)
        add_custom_tag: (이름, 색) -> 새 태그 id (cfg 에 추가하고 저장)
        undo_limit_provider: () -> 되돌릴 수 있는 최근 삭제 수 (widget_config.undo_limit)
        confirm_delete: (지울 개수) -> bool. ✕ / 우클릭 "삭제" 전에 묻는다 (설정에 따라 묻지 않고 True)
        page_id: 처음 보여줄 페이지 (cfg todo_page, 없는 페이지면 첫 페이지)
        show_pending: () -> bool. 맨 앞 고정 페이지 "미완료"를 보일지 (widget_config.show_pending_page)
        remember_scroll: () -> bool. 페이지마다 보던 스크롤 자리를 기억할지 (widget_config.remember_scroll)
        show_calendar: () -> bool. 고정 페이지 "캘린더"를 보일지 (widget_config.show_calendar_page)
        calendar_filters: () -> dict. 캘린더 보이기 토글 (cfg calendar_filters - 창과 함께 씀)"""
        super().__init__(parent)
        self._show_pending = show_pending or (lambda: True)
        self._show_calendar = show_calendar or (lambda: True)
        self._calendar_filters = calendar_filters or (lambda: None)
        self._calendar_provider = lambda days, archived: []  # set_calendar_provider (TaskPinApp)
        self._calendar_pane = None  # 캘린더 페이지를 처음 볼 때 만든다
        self._remember_scroll = remember_scroll or (lambda: True)
        self._snippets_provider = snippets_provider
        self._custom_tags_provider = custom_tags_provider
        self._add_custom_tag = add_custom_tag
        self._undo_limit_provider = undo_limit_provider
        self._confirm_delete = confirm_delete
        self._nav_keys = {}  # 목록 키 {(키 조합, ...): 동작} - set_nav_keys (설정 단축키)
        self._nav_pending = ()  # 두 키 단축키에서 지금까지 누른 키
        self._nav_timer = QTimer(self)
        self._nav_timer.setSingleShot(True)
        self._nav_timer.setInterval(NAV_SEQUENCE_MS)
        self._nav_timer.timeout.connect(self._clear_nav_pending)
        self.set_nav_keys(widget_config.DEFAULT_SHORTCUTS)
        # 페이지 (엑셀 시트처럼 독립된 목록). self._items 는 모든 페이지의 할 일이다 -
        # 리마인더 알림 / 팝업 완료는 모든 페이지에, 화면 / 검색 / 정리 / 내보내기는 지금 페이지에
        self._pages = todo_pages.load()  # 실제 페이지 (맨 앞 고정 "미완료"는 _nav_pages)
        page_ids = [page["id"] for page in self._pages]
        self._page_id = page_id if page_id in self._nav_ids() else page_ids[0]
        # 마지막으로 본 실제 페이지 - 고정 페이지에서 할 일을 넣을 곳 (_real_page_id)
        self._last_real_page = self._page_id if not self._fixed() else page_ids[0]
        self._items = todo_store.load_todos()
        for item in self._items:
            if item["page_id"] not in page_ids:  # 페이지가 사라진 할 일은 첫 페이지로
                item["page_id"] = page_ids[0]
        todo_tree.detach_orphans(self._items)
        self._rows = []  # 지금 보이는 행 (화면 순서)
        # 항목 id -> 행. 다른 페이지 / 접힘 / 거름으로 숨은 행도 지우지 않고 다시 쓴다
        # (페이지를 넘길 때마다 행을 새로 만들면 할 일이 많은 페이지에서 눈에 띄게 느리다)
        self._row_cache = {}
        self._selected = set()  # 선택한 항목 id
        self._anchor_id = (
            None  # 마지막으로 클릭한 항목 (Shift 범위 기준 / 하위 추가 대상)
        )
        # 페이지 id -> 마지막으로 고른 항목 (선택이 없을 때 ↑↓ 를 여기서 시작, 실행 중에만)
        self._last_ids = {}
        # 페이지 id -> 떠날 때의 스크롤 자리 (설정 "페이지 스크롤 기억", 실행 중에만 - 프로필을 바꾸면 비움)
        self._scroll_pos = {}
        # 잘라내기 / 복사: {"cut": bool, "ids": 맨 위 항목 id (잘라내기), "items": 하위까지 사본}
        self._clipboard = None
        self._cut_ids = set()  # 잘라낸 항목 + 하위 (붙여넣기 전까지 흐리게)
        # 거르는 중에 보이는 항목 id (todo_filter.visible) / None 이면 전체
        self._shown_ids = None

        # 드래그 중 상태 (_begin_drag ~ _end_drag)
        self._drag_ids = None  # 옮길 항목 id (화면 순서) / None 이면 드래그 중 아님
        self._drag_moving = set()  # 옮길 항목 + 그 하위 (놓을 수 없는 자리)
        self._drag_target = None  # _drop_target 결과
        self._drag_ghost = None  # 커서를 따라다니는 행 그림
        self._ghost_pixmaps = {}  # 복사(Ctrl) 여부 -> 그림 (+ 배지 유무)
        self._drag_copy = False  # 지금 그림이 복사 표시인지
        self._drag_hotspot = QPoint()
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setInterval(AUTO_SCROLL_MS)
        self._scroll_timer.timeout.connect(self._auto_scroll)

        # 검색 하이라이트: 검색어가 바뀌면 진하게 -> HIGHLIGHT_HOLD_MS 유지 -> 서서히 지움
        self._mark_query = ""
        self._mark_level = 0.0
        self._mark_hold = QTimer(self)
        self._mark_hold.setSingleShot(True)
        self._mark_hold.setInterval(HIGHLIGHT_HOLD_MS)
        self._mark_fade = QVariantAnimation(self)
        self._mark_fade.setStartValue(1.0)
        self._mark_fade.setEndValue(0.0)
        self._mark_fade.setDuration(HIGHLIGHT_FADE_MS)
        self._mark_fade.valueChanged.connect(self._set_mark_level)
        self._mark_hold.timeout.connect(self._mark_fade.start)

        # 찾아 보여준 행의 깜빡임 (reveal_item): 두 번 맥박 친 뒤 사라진다
        self._flash_id = None
        self._flash_anim = QVariantAnimation(self)
        self._flash_anim.setDuration(FLASH_MS)
        self._flash_anim.setStartValue(0.0)
        self._flash_anim.setKeyValueAt(0.15, 1.0)
        self._flash_anim.setKeyValueAt(0.35, 0.35)
        self._flash_anim.setKeyValueAt(0.55, 1.0)
        self._flash_anim.setEndValue(0.0)
        self._flash_anim.valueChanged.connect(self._set_flash)

        # 중요 항목의 무지개가 흐르게 - 보이는 행에 중요 항목이 있고 위젯이 보일 때만 돈다 (_update_rainbow)
        self._rainbow_phase = 0.0
        self._rainbow_timer = QTimer(self)
        self._rainbow_timer.setInterval(RAINBOW_TICK_MS)
        self._rainbow_timer.timeout.connect(self._tick_rainbow)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(4)
        self._root = root

        # 페이지 표시: 위치(위 / 아래 / 왼쪽 / 오른쪽)는 apply_appearance 의 _place_page_bar
        self.page_bar = PageBar(self)
        self.page_bar.page_selected.connect(self.set_page)
        self.page_bar.step_requested.connect(self.step_page)
        self.page_bar.add_requested.connect(self.add_page)
        self.page_bar.rename_requested.connect(self.rename_page)
        self.page_bar.move_requested.connect(self.move_page)
        # 칩을 끌어 놓은 자리는 표시 순서 - 맨 앞 고정 페이지 수만큼 빼서 실제 순서로
        self.page_bar.page_moved.connect(
            lambda page_id, index: self.move_page_to(
                page_id, index - (len(self._nav_ids()) - len(self._pages))
            )
        )
        self.page_bar.delete_requested.connect(self.delete_page)
        self.page_bar.pending_toggled.connect(self._on_pending_toggled)
        self.page_bar.calendar_toggled.connect(self._on_calendar_toggled)
        self._sync_page_bar()
        self._page_bar_pos = None

        self.filter_bar = FilterBar()  # 검색 / 날짜별 보기 (Ctrl+F, 우클릭 "검색")
        self.filter_bar.changed.connect(self._on_filter_changed)
        self.filter_bar.close_requested.connect(self.close_search)
        self.filter_bar.hide()
        root.addWidget(self.filter_bar)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setMinimumHeight(20)
        # 스크롤 영역 / 스크롤바는 포커스를 받지 않는다 - 스크롤바를 끈 뒤 ↑↓ 가 목록 스크롤이 아니라
        # 할 일 선택으로 가도록 (포커스는 목록(container)에 남거나, 없으면 위젯이 목록으로 넘긴다)
        self.scroll.setFocusPolicy(Qt.NoFocus)
        self.scroll.verticalScrollBar().setFocusPolicy(Qt.NoFocus)
        # 휠 / 자동 스크롤로 목록이 움직이면 놓을 자리 표시도 다시 계산
        self.scroll.verticalScrollBar().valueChanged.connect(self._update_drag)
        # 휠 / PgUp·PgDn 은 페이지 칩 줄처럼 미끄러진다 (값을 바로 정하는 곳은 먼저 stop)
        self._smooth = SmoothScroll(self.scroll)

        self.container = QWidget()
        # 행을 클릭하면 목록이 포커스를 받아 Esc(선택 해제)를 받는다
        self.container.setFocusPolicy(Qt.ClickFocus)
        self.container.installEventFilter(self)
        self.list_layout = QVBoxLayout(self.container)
        self.list_layout.setContentsMargins(0, 0, 4, 0)
        self.list_layout.setSpacing(2)

        self.empty_label = QLabel(EMPTY_TEXT)
        self.list_layout.addWidget(self.empty_label)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.container)

        self.drop_line = QFrame(self.container)  # 행 사이에 놓일 자리 표시
        self.drop_line.hide()
        self.drop_box = QFrame(self.container)  # 하위로 들어갈 행 표시
        self.drop_box.hide()
        self._middle = QHBoxLayout()  # 왼쪽 / 오른쪽 페이지 표시 | 목록
        self._middle.setSpacing(4)
        self._middle.addWidget(self.scroll, 1)
        root.addLayout(self._middle, 1)

        self.input = TodoInput(self.reminders, snippets_provider)
        self.input.setPlaceholderText(PLACEHOLDER)
        self.input.returnPressed.connect(self._on_input_return)
        self.input.escaped.connect(self._on_input_escaped)
        # 입력칸 맨 오른쪽 Enter(↵) 아이콘 - 누르면 Enter 와 같이 추가 (글자가 있을 때만 강조색으로 켜짐)
        self.enter_action = QAction(self.input)
        self.enter_action.setToolTip("추가 (Enter)")
        self.enter_action.triggered.connect(self._on_input_return)
        self.input.addAction(self.enter_action, QLineEdit.TrailingPosition)
        self.input.textChanged.connect(self._update_enter_action)
        # [캘린더 버튼][입력칸] - 버튼은 입력칸이 꺼져도(미완료 페이지) 누를 수 있다.
        # 캘린더 페이지에서는 줄째 숨긴다 (_apply_page_mode)
        self.btn_calendar = painted.IconButton(painted.calendar_pixmap)
        self.btn_calendar.clicked.connect(self.calendar_requested)
        self.set_calendar_shortcut("")
        self.input_row = QWidget()
        row = QHBoxLayout(self.input_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        row.addWidget(self.btn_calendar)
        row.addWidget(self.input, 1)
        root.addWidget(self.input_row)

        # 되돌리기 / 다시 실행: 마지막 저장 상태(_baseline)와 비교해 저장할 때마다 한 걸음씩 쌓는다
        self._history = todo_undo.History()
        self._baseline = None
        self._undo_hold = 0  # _undo_group 안 (여러 단계를 한 걸음으로)
        self._undo_effects = []  # 다음 걸음에 붙일 DB 부수효과 (삭제 이력 / 보관)
        self._reset_history()

        self.apply_appearance()
        self._apply_page_mode()
        self._rebuild()
        QTimer.singleShot(WARM_DELAY_MS, self._warm_rows)

    def _warm_rows(self):
        """아직 행이 없는 항목(다른 페이지 / 접힌 하위)의 행을 WARM_BATCH 개씩 미리 만들어 숨겨 둔다.
        행을 만들고 스타일을 입히는(polish) 일이 페이지를 처음 넘길 때 시간이 가장 많이 드는 부분이다."""
        pending = [item for item in self._items if item["id"] not in self._row_cache]
        for item in pending[:WARM_BATCH]:
            row = self._row_cache[item["id"]] = self._new_row()
            row.set_state(item, len(todo_tree.ancestors(self._items, item["id"])))
            row.ensurePolished()  # 자식까지 - 보일 때 다시 하지 않는다
        if len(pending) > WARM_BATCH:
            QTimer.singleShot(WARM_STEP_MS, self._warm_rows)

    def apply_appearance(self):
        """현재 테마(theme.current())로 다시 입힌다. 글자 크기 / 색은 우패널 설정을 따른다."""
        t = theme.current()
        self.setStyleSheet(_panel_style(t))
        # 입력칸은 둥근 테두리를 직접 그린다. 목록의 작은 버튼(▸ / ✕ / + / 칩)은 배경이 없다
        painted.set_boxes(
            self,
            [
                (QLineEdit, None, painted.input_box(t, border_alpha=30)),
                (QPushButton, None, None),
            ],
        )
        self.empty_label.setStyleSheet(
            f"font-size: {px(11, t.todo_scale)}px; color: {t.text_sub};"
        )
        self.drop_line.setStyleSheet(f"background: {t.accent}; border: none;")
        painted.set_box(
            self.drop_box,
            painted.box(ROW_RADIUS, None, t.accent, width=DROP_BOX_BORDER),
        )
        self.refresh_rows()
        self.container.update()  # 가이드 선 / 행 구분선 / 선택 테두리 색
        self._paint_enter_icon(t)
        # 캘린더 버튼은 입력칸 높이의 정사각형 (글자 배율을 따름)
        side = self.input.sizeHint().height()
        self.btn_calendar.setFixedSize(side, side)
        self.btn_calendar.set_icon_size(px(CALENDAR_ICON_PX, t.todo_scale))
        self.page_bar.apply_appearance()
        self.page_bar.set_counts(self._open_counts())  # 할 일 수 설정(하위 포함 / 최상위만)
        self._place_page_bar(t.page_bar)
        if self._calendar_pane is not None:
            self._calendar_pane.apply_appearance()

    def _place_page_bar(self, position: str):
        """페이지 표시를 목록 위 / 아래(이름 + 점) 또는 왼쪽 / 오른쪽(세로 점)에 놓는다."""
        if position == self._page_bar_pos:
            return
        self._root.removeWidget(self.page_bar)
        self._middle.removeWidget(self.page_bar)
        if position == "top":
            self._root.insertWidget(0, self.page_bar)  # 검색 줄보다 위
        elif position == "bottom":
            self._root.insertWidget(self._root.indexOf(self.input_row), self.page_bar)
        elif position == "left":
            self._middle.insertWidget(0, self.page_bar)
        else:
            self._middle.addWidget(self.page_bar)
        self.page_bar.set_vertical(position in ("left", "right"))
        self._page_bar_pos = position

    # ==================================================
    # 조회
    # ==================================================
    def items(self) -> list:
        """지금 페이지 목록 사본 (내보내기 "현재 페이지"용 - 미완료 페이지면 모은 할 일)"""
        return self._page_items()

    def all_items(self) -> list:
        """모든 페이지의 할 일 (내보내기 "전체 페이지"용)"""
        return list(self._items)

    def pages(self) -> list:
        """실제 페이지 [{"id", "name"}] 순서대로 (고정 페이지 "미완료"는 빼고)"""
        return [dict(page) for page in self._pages]

    def is_pending_page(self) -> bool:
        """지금 페이지가 맨 앞 고정 페이지 "미완료"인지"""
        return self._pending()

    def page_name(self) -> str:
        """지금 페이지 이름 (내보내기 파일 이름 / 제목)"""
        return self._current_page()["name"]

    def has_current(self) -> bool:
        """고른 할 일이 있는지 (메뉴 키로 그 행의 메뉴를 띄울 수 있는지)"""
        return self._current_row() is not None

    def _page_items(self) -> list:
        """지금 페이지의 할 일 (self._items 순서 그대로, 같은 dict).
        미완료 페이지면 모든 페이지에서 날짜가 있고 하지 않은 할 일 (시각 순 - todo_filter.pending)"""
        if self._pending():
            return todo_filter.pending(self._items)
        if self._calendar():  # 목록 대신 달력 - 목록 동작은 할 일이 없어 저절로 아무것도 하지 않는다
            return []
        return [item for item in self._items if item["page_id"] == self._page_id]

    def _page_ids(self) -> list:
        """실제 페이지 id (고정 페이지 "미완료" 제외)"""
        return [page["id"] for page in self._pages]

    def _nav_pages(self) -> list:
        """페이지 표시 / 넘기기 순서: 맨 앞 고정 페이지 "미완료"(설정으로 숨길 수 있음) + 실제 페이지"""
        pinned = [todo_pages.pending_page()] if self._show_pending() else []
        if self._show_calendar():
            pinned.append(todo_pages.calendar_page())
        return pinned + self._pages

    def _nav_ids(self) -> list:
        return [page["id"] for page in self._nav_pages()]

    def _pending(self) -> bool:
        """지금 페이지가 고정 페이지 "미완료"인지 - 모은 목록이라 추가 / 자리 바꾸기는 막는다"""
        return self._page_id == todo_pages.PENDING_ID

    def _fixed(self) -> bool:
        """지금 페이지가 고정 페이지(미완료 / 캘린더)인지 - 넣을 자리가 없어 추가 / 자리 바꾸기는 막는다"""
        return todo_pages.is_fixed(self._page_id)

    def _calendar(self) -> bool:
        """지금 페이지가 고정 페이지 "캘린더"인지 - 목록 대신 달력"""
        return self._page_id == todo_pages.CALENDAR_ID

    def _real_page_id(self) -> int:
        """할 일을 넣을 실제 페이지 (고정 페이지를 보는 중이면 마지막으로 본 실제 페이지, 없으면 첫 페이지)"""
        if not self._fixed():
            return self._page_id
        ids = self._page_ids()
        return self._last_real_page if self._last_real_page in ids else ids[0]

    def _sync_page_bar(self):
        self.page_bar.set_pages(self._nav_pages(), self._page_id)
        self.pages_changed.emit()  # 페이지 추가 / 이름 / 순서 / 삭제 / 넘기기가 모두 여기를 지난다

    def _page_of(self, item_id):
        item = self._find(item_id)
        return item["page_id"] if item is not None else None

    def reminders(self) -> list:
        """미완료 리마인더 [(datetime, 본문)]"""
        result = []
        for item in self._items:
            due = todo_store.due_at(item)
            if due is not None and not item["done"]:
                result.append((due, todo_store.strip_reminder(item["text"])))
        return result

    def _find(self, item_id: str):
        return next((item for item in self._items if item["id"] == item_id), None)

    def _tag_color(self, key):
        """태그 키의 색. 기본 태그 / 사용자 태그 순으로 찾고, 없으면 None"""
        if key in TAG_COLORS:
            return TAG_COLORS[key][1]
        return next(
            (tag["color"] for tag in self._custom_tags_provider() if tag["id"] == key),
            None,
        )

    def _selected_ids(self) -> list:
        """선택한 항목 id (화면 순서)"""
        return [
            row.item["id"] for row in self._rows if row.item["id"] in self._selected
        ]

    # ==================================================
    # 변경 (모두 저장까지 수행)
    # ==================================================
    def add_item(self, text: str):
        """선택한 항목이 있으면 그 하위 맨 뒤로 넣는다 (마지막으로 클릭한 항목 우선).
        고른 항목이 구분선이면 하위가 아니라 그 바로 아래(같은 상위)에 넣는다.
        거르는 중이면 새 항목이 숨지 않도록 전체 보기로 돌아간다 (검색 줄은 열어 둔다).
        미완료 페이지에는 넣지 않는다 (모은 목록이라 자리가 없다)."""
        if self._fixed():
            return
        self._show_all()
        item = todo_store.new_item(text, self._page_id)
        anchor_id = self._add_parent_id()
        if anchor_id is not None and todo_store.is_separator(
            self._find(anchor_id)["text"]
        ):
            parent_id, before_id = self._below(anchor_id)
        else:
            parent_id, before_id = anchor_id, None
        self._items.append(item)
        if parent_id is not None or before_id is not None:
            # 완료된 상위 아래로 들어가면 상위는 다시 미완료가 된다 (todo_tree.move)
            todo_tree.move(self._items, item["id"], parent_id, before_id)
            todo_tree.expand_ancestors(self._items, item["id"])  # 접힌 상위면 펼쳐서 보이게
        self._save_and_rebuild()
        self._reveal(next(row for row in self._rows if row.item is item))

    def add_separator_below(self, anchor_id=None):
        """우클릭 "아래에 구분선 추가": 그 행 바로 아래(같은 상위)에 구분선을 넣고 고른다. 행이 없으면 맨 뒤에.
        완료된 상위 아래면 구분선도 완료로 둔다 (구분선 때문에 상위가 미완료로 돌아가지 않게)."""
        if self._fixed():
            return
        self._show_all()
        item = todo_store.new_item(todo_store.SEPARATOR, self._page_id)
        parent_id, before_id = (
            self._below(anchor_id) if self._find(anchor_id) is not None else (None, None)
        )
        parent = self._find(parent_id)
        if parent is not None:
            item["done"] = parent["done"]
        self._items.append(item)
        if parent_id is not None or before_id is not None:
            todo_tree.move(self._items, item["id"], parent_id, before_id)
        self._save_and_rebuild()
        self._select_only(item["id"])
        self._reveal(next(row for row in self._rows if row.item is item))

    def _below(self, item_id, skip=()):
        """item_id 바로 아래(같은 상위) 자리: (상위 id, 이 형제 앞). 형제는 같은 페이지에서, skip 은 건너뛴다"""
        item = self._find(item_id)
        return item.get("parent_id"), todo_tree.next_sibling_id(
            self._page_items(), item_id, skip
        )

    def _show_all(self):
        """새로 넣은 항목이 숨지 않도록 전체 보기로 (검색 줄은 열어 둔다)"""
        self.filter_bar.reset()
        self._stop_highlight()

    # ---- 잘라내기 / 복사 / 붙여넣기 ----
    def copy_selected(self):
        """복사(Ctrl+C / 설정 단축키): 선택 항목을 하위와 함께 사본으로 담는다 (붙여넣을 때마다 새 할 일)."""
        self._take_selected(cut=False)

    def cut_selected(self):
        """잘라내기(Ctrl+X / 설정 단축키): 선택 항목(하위와 함께)을 흐리게 표시만 해 두고, 붙여넣으면 그 자리로
        옮긴다 (다른 페이지로도). 붙여넣기 전에는 아무것도 바뀌지 않는다 - Esc / 다시 복사하면 풀린다.
        미완료 페이지에서는 자리를 옮기는 동작이라 하지 않는다 (복사는 된다)."""
        if not self._fixed():
            self._take_selected(cut=True)

    def _take_selected(self, cut: bool):
        """선택 항목을 앱 클립보드에: 하위까지 사본(items), 맨 위 id(ids)와 그때의 레벨(levels -
        붙여넣을 때 원래 레벨을 지킨다)"""
        ids = self._selected_ids()
        if not ids:
            return
        roots = todo_tree.top_selected(self._items, ids)
        self._set_clipboard(
            {
                "cut": cut,
                "ids": roots,
                "levels": {
                    root_id: len(todo_tree.ancestors(self._items, root_id))
                    for root_id in roots
                },
                "items": [dict(item) for item in todo_tree.subtrees(self._items, ids)],
            }
        )

    def cancel_cut(self):
        if self._cut_ids:
            self._set_clipboard(None)

    def _set_clipboard(self, clip):
        """앱 클립보드를 바꾸고 잘라낸 표시를 맞춘다. 시스템 클립보드에도 Markdown 체크리스트로 넣는다
        (`- [ ] 할 일` - 다른 앱에 붙여넣기)."""
        self._clipboard = clip
        self._cut_ids = (
            {item["id"] for item in clip["items"]} if clip and clip["cut"] else set()
        )
        if clip is not None:
            QApplication.clipboard().setText(
                todo_export.to_text(clip["items"], self._sort_key)
            )
        for row in self._rows:
            cut = row.item["id"] in self._cut_ids
            if row.cut != cut:
                row.cut = cut
                row.render()

    def _can_paste(self) -> bool:
        clip = self._clipboard
        if clip is None or self._fixed():
            return False
        return not clip["cut"] or any(self._find(i) for i in clip["ids"])

    def paste(self):
        """붙여넣기(Ctrl+V / 설정 단축키): 지금 행 바로 아래에, 원래 레벨을 지켜 넣고 고른다
        (지금 행보다 깊으면 한 단계 아래까지 - todo_tree.paste_target). 선택이 없으면 최상위 맨 뒤.
        복사한 항목은 새 할 일로, 잘라낸 항목은 하위와 함께 옮긴다 (다른 페이지에서 잘라냈으면 이 페이지로).
        잘라낸 묶음 안에 붙여넣으면 그대로 두고 잘라내기만 푼다."""
        clip = self._clipboard
        if not self._can_paste():
            return
        row = self._current_row()
        anchor_id = row.item["id"] if row is not None else None
        if clip["cut"]:
            roots = [i for i in clip["ids"] if self._find(i) is not None]
            moving = {item["id"] for item in todo_tree.subtrees(self._items, roots)}
            self._set_clipboard(None)  # 잘라낸 것은 한 번만 붙여넣는다
            if anchor_id in moving:
                return
            # 자리는 옮기기 전에 정한다 (옮겨질 항목은 뒤 형제 / 첫 하위로 고르지 않음)
            targets = self._paste_targets(anchor_id, clip, moving)
            for item in self._items:
                if item["id"] in moving:
                    item["page_id"] = self._page_id
            for root_id in roots:
                todo_tree.move(self._items, root_id, *targets[root_id])
        else:
            targets = self._paste_targets(anchor_id, clip)
            roots = self._insert_copies(clip["items"], targets.__getitem__)
        self._show_all()
        self._finish_insert(roots)

    def _paste_targets(self, anchor_id, clip: dict, skip=()) -> dict:
        """맨 위 항목 id -> (상위, 이 형제 앞). 각자 잘라내기 / 복사할 때의 레벨을 지킨다."""
        page_items = self._page_items()
        return {
            root_id: todo_tree.paste_target(
                page_items, anchor_id, clip["levels"].get(root_id, 0), skip
            )
            for root_id in clip["ids"]
        }

    def _insert_copies(self, batch: list, target_of) -> list:
        """batch(하위까지 든 항목 사본)를 새 id 로 지금 페이지에 넣는다.
        target_of: 원본 맨 위 항목 id -> (상위, 이 형제 앞). 맨 위 복사본 id 들을 돌려준다
        (저장 / 다시 그리기는 부르는 쪽에서)."""
        batch_ids = {item["id"] for item in batch}
        originals = [item["id"] for item in batch if item.get("parent_id") not in batch_ids]
        clones = todo_tree.clone(batch)
        created = datetime.now().astimezone().strftime(todo_store.DATETIME_FMT)
        for clone in clones:
            clone["page_id"] = self._page_id
            clone["created"] = created
        roots = [clone["id"] for clone in clones if clone["parent_id"] is None]
        self._items.extend(clones)
        for original_id, root_id in zip(originals, roots):
            # 완료된 상위 아래로 미완료가 들어가면 상위는 다시 미완료 (todo_tree.move 규칙)
            todo_tree.move(self._items, root_id, *target_of(original_id))
        return roots

    def _finish_insert(self, roots: list):
        """붙여넣기 / 복사 드래그 뒤: 저장하고 넣은 항목(맨 위)을 골라 보여준다."""
        for root_id in roots:
            todo_tree.expand_ancestors(self._items, root_id)  # 접힌 상위로 넣었으면 펼침
        self._save_and_rebuild()
        shown = [root_id for root_id in roots if self._find(root_id) is not None]
        if not shown:
            return
        self._selected = set(shown)
        self._anchor_id = shown[-1]  # 이어서 붙여넣으면 그 아래로
        self._apply_selection()
        row = self._current_row()
        if row is not None:
            self._reveal(row, NAV_SCROLL_MARGIN)

    def reload(self, page_id=None, keep_copy: bool = False):
        """DB 가 바뀐 뒤 ("모든 데이터 초기화" / 프로필 바꾸기): 페이지 / 할 일을 다시 읽어 page_id 페이지
        (없으면 첫 페이지)를 보여준다. 선택 / 잘라내기 / 검색도 푼다 (없어진 항목의 행은 지워진다).
        keep_copy: 복사해 둔 항목은 남긴다 - 사본이라 다른 프로필에도 붙여넣을 수 있다 (잘라낸 것은 푼다)."""
        self._end_drag()
        # 여기서 고치던 글자를 저장하면 이미 바뀐 DB 에 옛 목록을 쓴다 (save_todos 는 목록에 없는 행을 지움).
        # 저장은 DB 를 바꾸기 전에 finish_editing 으로 하고, 여기서는 고치던 칸을 닫기만 한다
        for row in self._rows:
            if row.editing:
                row.cancel_edit()
        self._pages = todo_pages.load()
        page_ids = [page["id"] for page in self._pages]
        self._items = todo_store.load_todos()
        # 페이지가 사라진 할 일은 첫 페이지로 (__init__ 과 같이)
        for item in self._items:
            if item["page_id"] not in page_ids:
                item["page_id"] = page_ids[0]
        todo_tree.detach_orphans(self._items)
        self._page_id = page_id if page_id in self._nav_ids() else page_ids[0]
        self._last_real_page = self._page_id if not self._fixed() else page_ids[0]
        self._selected.clear()
        self._anchor_id = None
        self._last_ids.clear()
        self._scroll_pos.clear()  # 프로필을 바꾸면(초기화도) 맨 위부터
        clip = self._clipboard
        if not (keep_copy and clip is not None and not clip["cut"]):
            self._clipboard = None
        self._cut_ids = set()
        self._reset_history()  # 다른 DB 의 걸음은 되돌리지 않는다
        self._show_all()
        self._apply_page_mode()
        self._rebuild()
        self._smooth.stop()
        self.scroll.verticalScrollBar().setValue(0)
        self._sync_page_bar()
        self.page_changed.emit(self._page_id)
        # 새 DB 의 다른 페이지 행도 미리 만들어 둔다
        QTimer.singleShot(WARM_DELAY_MS, self._warm_rows)

    def finish_editing(self):
        """그 자리에서 고치던 행이 있으면 지금 글자로 마친다 - 프로필(DB)을 바꾸기 **전에** 불러
        지금 DB 에 저장되게 한다 (reload 는 고치던 칸을 저장하지 않고 닫는다)."""
        for row in self._rows:
            if row.editing:
                row.commit_edit()

    def toggle_collapse(self, item_id: str):
        """▸/▾ 버튼: 하위를 접거나 펼친다 (숨은 하위는 _rebuild 가 선택에서 뺀다).
        펼쳤으면 펼친 하위의 마지막 행까지 보이게 스크롤한다."""
        item = self._find(item_id)
        if item is not None and todo_tree.set_collapsed(
            self._items, item_id, not item.get("collapsed")
        ):
            self._save_and_rebuild()
            if not item.get("collapsed"):
                self._reveal_subtree(item_id)

    def _reveal_subtree(self, item_id: str):
        """item_id 행과 그 아래 보이는 하위 행들을 화면에 보인다.
        하위가 화면보다 길면 상위 행을 맨 위에 두고 들어가는 만큼만 보인다."""
        idx = next(
            (i for i, row in enumerate(self._rows) if row.item["id"] == item_id), None
        )
        if idx is None:
            return
        parent = self._rows[idx]
        last = parent
        for row in self._rows[idx + 1 :]:
            if row.depth <= parent.depth:
                break
            last = row
        self._reveal(last, NAV_SCROLL_MARGIN)
        # 마지막 행을 맞추느라 상위가 위로 밀려났으면 상위를 다시 맨 위로
        self.scroll.ensureWidgetVisible(parent, 0, NAV_SCROLL_MARGIN)

    def set_all_collapsed(self, collapsed: bool):
        """우클릭 "모두 접기" / "모두 펼치기". 지금 행은 화면에 남겨 둔다. (미완료 페이지는 계층 없이 보임)"""
        if not self._fixed() and todo_tree.set_all_collapsed(
            self._page_items(), collapsed
        ):
            self._save_and_rebuild()
            row = self._current_row()
            if row is not None:
                self._reveal(row, NAV_SCROLL_MARGIN)

    def _add_parent_id(self):
        if self._anchor_id in self._selected:
            return self._anchor_id
        selected = self._selected_ids()
        return selected[0] if selected else None

    def toggle_selected(self):
        """체크 단축키(기본 Space): 선택 항목을 완료 / 해제한다. 하나라도 미완료면 모두 완료,
        모두 완료면 모두 해제 (구분선은 빼고, 상위 / 하위 규칙은 체크박스와 같다 - todo_tree.set_done).
        완료 / 해제로 자리가 바뀌어도 지금 행을 화면에 남긴다."""
        items = [self._find(item_id) for item_id in self._selected_ids()]
        items = [
            item
            for item in items
            if item is not None and not todo_store.is_separator(item["text"])
        ]
        if not items:
            return
        done = not all(item["done"] for item in items)
        changed = False
        for item in items:
            changed = todo_tree.set_done(self._items, item["id"], done) or changed
        if changed:
            self._save_and_rebuild()
            row = self._current_row()
            if row is not None:
                self._reveal(row, NAV_SCROLL_MARGIN)

    def shift_level(self, step: int):
        """단계 올리기(-1, 기본 <) / 내리기(+1, 기본 >): 선택 항목을 하위와 함께 한 단계씩 옮긴다.
        내리기는 화면에서 바로 위 형제의 하위 맨 뒤로 (위 형제가 없거나 구분선이면 그대로),
        올리기는 상위 바로 뒤 형제로 (최상위면 그대로). 거르는 중에는 숨은 형제가 있어 옮기지 않는다.
        이어진 형제를 함께 고르면 순서를 지킨다 (내리기는 앞부터, 올리기는 뒤부터 옮김)."""
        if self._shown_ids is not None or self._fixed():
            return
        roots = todo_tree.top_selected(self._items, self._selected_ids())
        changed = False
        for root_id in roots if step > 0 else list(reversed(roots)):
            scope = self._page_items()  # 앞에서 옮긴 결과를 보고 다시 정한다
            if step > 0:
                parent_id = todo_tree.indent_target(
                    scope,
                    root_id,
                    self._sort_key,
                    lambda item: not todo_store.is_separator(item["text"]),
                )
                target = (parent_id, None) if parent_id is not None else None
            else:
                target = todo_tree.outdent_target(scope, root_id)
            if target is not None:
                changed = todo_tree.move(self._items, root_id, *target) or changed
                todo_tree.expand_ancestors(self._items, root_id)  # 접힌 상위로 들어가면 펼침
        if changed:
            self._save_and_rebuild()
            row = self._current_row()
            if row is not None:
                self._reveal(row, NAV_SCROLL_MARGIN)

    def set_done(self, item_id: str, done: bool):
        """완료하면 하위도 모두 완료, 해제하면 상위와 하위를 모두 해제"""
        if todo_tree.set_done(self._items, item_id, done):
            self._save_and_rebuild()

    def edit_item(self, item_id: str, text: str):
        item = self._find(item_id)
        if item is None:
            return
        if todo_store.parse_reminder(text) != todo_store.parse_reminder(item["text"]):
            # 리마인더 시각을 바꿨다면 미룬 시각/알림 기록을 초기화해 새로 알리도록
            item["snooze_until"] = None
            item["fired"] = None
        item["text"] = text
        self._save_and_rebuild()

    def delete_item(self, item_id: str):
        """행의 ✕: 확인(설정에 따라 생략)한 뒤 그 항목만 지운다. 하위 항목은 한 단계 위로 올라간다."""
        if self._find(item_id) is not None and self._confirm_delete(1):
            self._delete([item_id])

    def delete_selected(self) -> bool:
        """우클릭 "삭제" / Delete 키: 확인(설정에 따라 생략)한 뒤 선택 항목을 완료 처리 없이 지운다.
        하위는 한 단계씩 위로 올라간다. 지웠으면 True"""
        ids = self._selected_ids()
        return bool(ids) and self._confirm_delete(len(ids)) and self._delete(ids)

    def _delete(self, ids: list) -> bool:
        """ids 를 차례로 지운다(하위는 한 단계씩 위로). 되돌릴 수 있도록 지울 때의 항목과 자리를
        한 묶음으로 삭제 이력에 남긴다 (manager/todo_trash). 지웠으면 True"""
        entries = []
        for item_id in ids:
            # 바로 뒤 형제는 같은 페이지 안에서 (최상위 형제가 다른 페이지 항목이 되지 않게)
            page = self._page_of(item_id)
            info = todo_tree.removal(
                [item for item in self._items if item["page_id"] == page], item_id
            )
            if info is None:
                continue
            entries.append({"item": dict(self._find(item_id)), **info})
            todo_tree.remove_promote(self._items, item_id)
        if not entries:
            return False
        batch = todo_trash.record(entries)
        if batch is not None:  # 되돌리면 이 묶음은 이력에서 빠지고, 다시 실행하면 다시 보인다
            self._undo_effects.append((todo_undo.TRASH, batch, False, True))
        self._save_and_rebuild()
        return True

    def restore_deleted(self, batch: dict):
        """우클릭 "삭제 이력": 그 묶음을 지운 순서의 반대로 되돌린다 (함께 지운 하위가 다시 상위 아래로).
        지울 때의 페이지로 돌아가고(그 페이지가 없어졌으면 지금 페이지로) 그 페이지를 보여준다.
        거르는 중이면 되돌린 항목이 숨지 않도록 전체 보기로 돌아가고, 되돌린 항목을 선택해 보여준다."""
        restored, page_ids = [], self._page_ids()
        for entry in reversed(batch["entries"]):
            item = todo_store.normalize(entry["item"])
            if item["page_id"] not in page_ids:
                # 지운 페이지의 할 일은 지금 페이지로 (미완료 페이지를 보는 중이면 첫 페이지로)
                item["page_id"] = self._real_page_id()
            # 자리(상위 / 뒤 형제 / 하위)는 같은 페이지에 있을 때만 따른다
            same_page = [
                other_id
                for other_id in (entry["parent_id"], entry["before_id"])
                if self._page_of(other_id) == item["page_id"]
            ]
            if todo_tree.restore(
                self._items,
                item,
                entry["parent_id"] if entry["parent_id"] in same_page else None,
                entry["before_id"] if entry["before_id"] in same_page else None,
                [c for c in entry["child_ids"] if self._page_of(c) == item["page_id"]],
            ):
                todo_tree.expand_ancestors(self._items, item["id"])
                restored.append(item["id"])
        todo_trash.mark_restored(batch["batch"])
        # Ctrl+Z 로 이 되돌림을 다시 되돌리면 묶음이 이력에 다시 보인다
        self._undo_effects.append((todo_undo.TRASH, batch["batch"], True, False))
        if restored:
            # 지금 행은 되돌린 묶음의 첫 항목 (거꾸로 넣었으므로 마지막)
            self._show_items(restored)
        else:
            self._record()

    def reveal_item(self, item_id) -> bool:
        """알림 팝업 클릭 / 미완료 페이지 "원래 페이지에서 보기": 그 할 일의 페이지로 넘어가 접힌 상위를
        펴고 골라서 보이게 한 뒤 깜빡여 알려 준다. 없는 할 일(지워지거나 보관됨)이면 False"""
        if self._find(item_id) is None:
            return False
        todo_tree.expand_ancestors(self._items, item_id)
        self._show_items([item_id])
        self.container.setFocus(Qt.OtherFocusReason)
        self._flash(item_id)
        return True

    def _show_items(self, ids: list):
        """ids(같은 페이지)가 보이도록 거름을 풀고 그 페이지로 넘어가 고른 뒤, 지금 행(ids 의 마지막)을 보인다.
        (상태를 바꾼 뒤에 부르므로 저장도 한다)"""
        self._show_all()
        self.set_page(self._page_of(ids[-1]))
        self._save_and_rebuild()
        self._selected = set(ids)
        self._anchor_id = ids[-1]
        self._apply_selection()
        row = self._current_row()
        if row is not None:
            self._reveal(row)

    def _flash(self, item_id):
        """그 할 일의 행을 잠깐 깜빡인다 (행은 id 로 기억해 두므로 목록을 다시 그려도 이어진다)."""
        self._flash_anim.stop()
        self._set_flash(0.0)
        self._flash_id = item_id
        self._flash_anim.start()

    def _set_flash(self, level):
        row = self._row_cache.get(self._flash_id)
        if row is not None:
            row.flash = level
            row.update()

    def set_tag(self, tag):
        """우클릭 "태그": 선택 항목 모두에 태그(todo_store.TAGS 중 하나 / None)를 붙인다."""
        changed = False
        for item in self._items:
            if item["id"] in self._selected and item.get("tag") != tag:
                item["tag"] = tag
                changed = True
        if changed:
            self._save_and_rebuild()

    def clear_done(self, scope: str = "page"):
        """우클릭 "완료 항목 정리": 완료 항목을 목록에서 뺀다. DB 에서는 지우지 않고 보관 처리한다.
        scope: "selected" 선택한 완료 항목(하위 포함) / "page" 지금 페이지 / "all" 모든 페이지 (경고 확인 창)"""
        done = self._done_ids(scope)
        if not done or (scope == "all" and not self._confirm_clear_all(done)):
            return
        todo_store.archive_items(done)
        self._undo_effects.append((todo_undo.ARCHIVE, tuple(done), False, True))
        done_ids = set(done)
        self._items = [item for item in self._items if item["id"] not in done_ids]
        self._save_and_rebuild()

    def _done_ids(self, scope: str) -> list:
        """정리할 완료 항목 id (clear_done / 메뉴의 개수). 선택 항목은 선택한 완료 항목과 그 하위
        (완료한 상위의 하위는 규칙상 모두 완료 - 미완료 상위를 골라도 그 아래 완료 항목은 넣지 않는다)"""
        if scope == "selected":
            done = {item["id"] for item in self._items if item["done"]}
            roots = [i for i in self._selected_ids() if i in done]
            return [
                i for i in todo_tree.with_descendants(self._items, roots) if i in done
            ]
        items = self._items if scope == "all" else self._page_items()
        return [item["id"] for item in items if item["done"]]

    def _confirm_clear_all(self, done: list) -> bool:
        """모든 페이지 정리는 지금 페이지만이 아니라는 것을 크게 보여주고 묻는다 (매번 - 다시 묻지 않음 없음)."""
        counts = {}
        for item_id in done:
            page_id = self._find(item_id)["page_id"]
            counts[page_id] = counts.get(page_id, 0) + 1
        parts = [
            f"{page['name']} {counts[page['id']]}개"
            for page in self._pages
            if page["id"] in counts
        ]
        detail = ", ".join(parts[:CLEAR_ALL_PAGES_SHOWN])
        if len(parts) > CLEAR_ALL_PAGES_SHOWN:
            detail += f" 외 {len(parts) - CLEAR_ALL_PAGES_SHOWN}개 페이지"
        dialog = ConfirmDialog(
            "모든 페이지 완료 항목 정리",
            "지금 보는 페이지만이 아니라 모든 페이지의 완료 항목을 정리할까요?",
            confirm_text="모두 정리",
            value_caption=f"완료 항목 {len(done)}개 · {len(counts)}개 페이지",
            value="모든 페이지",
            note=(
                f"{detail}\n정리한 항목은 목록에서 빠지고 다시 되돌릴 수 없습니다."
                " (우클릭 → 내보내기 → 보관 항목 전체에서 볼 수 있습니다)"
            ),
            danger=True,
            parent=self,
        )
        return dialog.exec_over(self.window())

    def snooze(self, item_id: str, until: datetime):
        item = self._find(item_id)
        if item is not None:
            item["snooze_until"] = until.strftime(todo_store.DATETIME_FMT)
            item["fired"] = None
            self._save_and_rebuild()

    def pop_due(self, now: datetime) -> list:
        """알릴 차례가 된 항목들을 알림 처리(fired)하고 돌려준다."""
        due_items = [item for item in self._items if todo_store.is_due(item, now)]
        for item in due_items:
            item["fired"] = todo_store.due_key(todo_store.due_at(item))
        if due_items:
            todo_store.save_todos(self._items)
        return due_items

    # ==================================================
    # 표시
    # ==================================================
    def refresh_rows(self):
        """지난 리마인더 색 등 시간에 따라 바뀌는 표시만 갱신.
        거르는 중에 시간이 지나 보일 항목이 바뀌면(오늘 -> 지연 등) 목록을 다시 만든다."""
        now = datetime.now().astimezone()
        if self._filtering() and self._visible(now)[0] != self._shown_ids:
            self._rebuild()
            return
        self._update_counts(now)
        for row in self._rows:
            row.render(now)
        self._update_rainbow()

    def _update_rainbow(self):
        """보이는 행에 중요 항목이 있고 위젯이 보일 때만 무지개 타이머를 돌린다."""
        if self.isVisible() and any(row.important for row in self._rows):
            if not self._rainbow_timer.isActive():
                self._rainbow_timer.start()
        else:
            self._rainbow_timer.stop()

    def _tick_rainbow(self):
        """무지개를 조금 밀고 중요 항목 행만 다시 그린다."""
        rows = [row for row in self._rows if row.important]
        if not rows or not self.isVisible():
            self._rainbow_timer.stop()
            return
        self._rainbow_phase = (self._rainbow_phase + RAINBOW_PHASE_STEP) % 1.0
        now = datetime.now().astimezone()
        for row in rows:
            row.rainbow_phase = self._rainbow_phase
            row.render(now)

    def showEvent(self, event):
        super().showEvent(event)
        self._update_rainbow()  # 숨었다 보이면 무지개를 다시 흐르게
        self._sync_enter_ratio()  # 처음 뜰 때 실제 화면 배율로 Enter 아이콘을 다시 그림

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.DevicePixelRatioChange:  # 다른 배율의 모니터로 옮김
            self._sync_enter_ratio()

    def _sync_enter_ratio(self):
        """Enter 아이콘을 그린 배율이 지금 화면 배율과 다르면 다시 그린다 (생성 때는 화면이 없어 1.0)."""
        if getattr(self, "_enter_ratio", None) != self.devicePixelRatioF():
            self._paint_enter_icon(theme.current())

    # ==================================================
    # 검색 / 날짜별 보기
    # ==================================================
    def open_search(self):
        """Ctrl+F / 우클릭 "검색": 검색 줄을 열고 검색칸으로 커서 이동 (이미 열려 있으면 이동만)
        캘린더 페이지에는 목록이 없어 열지 않는다."""
        if self._calendar():
            return
        if self.filter_bar.isHidden():
            self.filter_bar.show()
            self._update_counts(datetime.now().astimezone())
        self.filter_bar.edit.setFocus(Qt.ShortcutFocusReason)
        self.filter_bar.edit.selectAll()

    def close_search(self):
        """검색 줄을 닫고 필터를 푼다. 포커스는 목록으로 - 검색칸에서 빠져 E / C 같은 글자 단축키가
        다시 동작하고, 바로 ↑↓ 로 할 일을 고를 수 있게"""
        self.container.setFocus(Qt.OtherFocusReason)
        self.filter_bar.reset()
        self.filter_bar.hide()
        self._stop_highlight()
        self._rebuild()

    def _on_filter_changed(self):
        """보기 / 검색어가 바뀜. 검색어가 바뀌었을 때만 하이라이트를 다시 시작한다 (칩만 바꾸면 그대로)."""
        query = self.filter_bar.query()
        if query != self._mark_query:
            if query.strip():
                self._mark_query = query
                self._mark_fade.stop()
                self._mark_level = 1.0
                self._mark_hold.start()
            else:
                self._stop_highlight()
        self._rebuild()

    def _stop_highlight(self):
        self._mark_hold.stop()
        self._mark_fade.stop()
        self._mark_query = ""
        self._mark_level = 0.0

    def _set_mark_level(self, level):
        self._mark_level = level
        for row in self._rows:
            row.mark_level = level
            row.render()

    def _filtering(self) -> bool:
        bar = self.filter_bar
        return not bar.isHidden() and todo_filter.is_active(bar.view(), bar.query())

    def _visible(self, now: datetime):
        return todo_filter.visible(
            self._page_items(), self.filter_bar.view(), self.filter_bar.query(), now
        )

    def _update_counts(self, now: datetime):
        if not self.filter_bar.isHidden():
            self.filter_bar.set_counts(
                todo_filter.counts(self._page_items(), self.filter_bar.query(), now)
            )

    def _reveal(self, row: "TodoRow", margin: int = 50):
        """row 가 보이도록 스크롤한다 (위아래 margin px 여유). 목록을 막 다시 만들었으면 스크롤 범위가
        아직 옛 크기라서(레이아웃 요청이 대기 중) 레이아웃을 지금 끝낸 뒤에 맞춘다 - 맨 아래 행이 잘리지 않게"""
        self._smooth.stop()  # 휠로 미끄러지던 중이면 남은 만큼 밀려 행이 다시 가려지지 않게
        self.list_layout.activate()
        QApplication.sendPostedEvents(None, QEvent.LayoutRequest)
        self.scroll.ensureWidgetVisible(row, 0, margin)

    def _save_and_rebuild(self):
        todo_tree.detach_orphans(
            self._items
        )  # 상위가 지워지거나 보관된 항목은 최상위로
        todo_store.save_todos(self._items)
        self._record()  # 되돌리기 한 걸음 (바뀐 것이 없으면 쌓지 않음)
        self._rebuild()

    @staticmethod
    def _sort_key(item: dict):
        due = todo_store.due_at(item)  # 행에 표시되는 시각(미룬 시각 우선)과 같은 기준
        return (item["done"], due is None, due or datetime.min.replace(tzinfo=UTC))

    def _rebuild(self):
        """목록을 지금 상태로 맞춘다. 있던 항목의 행은 다시 쓰고(상태만 갱신) 새 항목만 행을 만든다.
        체크 / 접기 / 페이지 넘기기마다 행을 모두 새로 만들면 항목이 많을 때 눈에 띄게 느려진다.
        보이지 않게 된 행(다른 페이지 / 접힘 / 거름)은 숨겨 두고, 지워지거나 보관된 항목의 행만 지운다."""
        self._end_drag()  # 드래그 중이던 행이 사라질 수 있으므로 (리마인더 팝업에서 완료 등)

        # 하위는 상위 바로 밑에. 형제끼리 미완료 -> 완료 순, 각각 리마인더 일시가 빠른 순
        # 리마인더 없는 항목은 그 뒤에 self._items 순서(= 드래그로 정한 순서) 그대로 (안정 정렬)
        # 거르는 중에는 접힘을 무시한다 (맞는 항목이 접힌 상위 아래에 숨지 않게)
        # 미완료 페이지는 계층 없이 시각 순 한 목록 (행 끝에 원래 페이지 이름)
        pending = self._pending()
        if pending:
            ordered = [(item, 0) for item in self._page_items()]
            parents = set()
        else:
            ordered = todo_tree.flatten(
                self._page_items(), self._sort_key, hide_collapsed=not self._filtering()
            )
            parents = {item.get("parent_id") for item in self._items}
        names = {page["id"]: page["name"] for page in self._pages} if pending else {}
        now = datetime.now().astimezone()
        context = set()
        self._shown_ids = None
        if self._filtering():
            # 거를 때도 상위가 함께 남으므로 펼친 순서 / 레벨은 그대로 둔다
            self._shown_ids, context = self._visible(now)
            ordered = [pair for pair in ordered if pair[0]["id"] in self._shown_ids]
        self._update_counts(now)

        self._rows = []
        for item, depth in ordered:
            row = self._row_cache.get(item["id"])
            if row is None:
                row = self._row_cache[item["id"]] = self._new_row()
            row.mark_query = self._mark_query
            row.mark_level = self._mark_level
            row.cut = item["id"] in self._cut_ids
            row.rainbow_phase = self._rainbow_phase
            row.set_state(
                item,
                depth,
                context=item["id"] in context,
                has_children=item["id"] in parents,
                origin=names.get(item["page_id"], ""),
            )
            self._rows.append(row)
        shown = {row.item["id"] for row in self._rows}
        alive = {item["id"] for item in self._items}
        for item_id, row in list(self._row_cache.items()):
            if item_id in shown:
                continue
            if item_id in alive:  # 다른 페이지 / 접힘 / 거름 - 다시 보일 때 쓴다
                self._stash_row(row)
            else:  # 지워지거나 보관된 항목
                del self._row_cache[item_id]
                self._drop_row(row)
        # 화면 순서대로 놓는다 (자리가 바뀐 행만 옮김)
        for idx, row in enumerate(self._rows):
            placed = self.list_layout.itemAt(idx)
            if placed is None or placed.widget() is not row:
                self.list_layout.removeWidget(row)
                self.list_layout.insertWidget(idx, row)
            if row.isHidden():
                # 새 행은 지금 보여야 첫 레이아웃 계산에 들어간다. 레이아웃의 지연 표시를 기다리면
                # 그 사이 목록 높이가 잠깐 줄어 스크롤 범위가 0 이 되고 위치가 맨 위로 잘린다
                row.show()

        self.page_bar.set_counts(self._open_counts())
        self.empty_label.setText(
            EMPTY_FILTERED_TEXT if self._shown_ids is not None else EMPTY_TEXT
        )
        self.empty_label.setVisible(not ordered)
        # 지워지거나 보관된 항목, 거르는 중에 숨은 항목은 선택에서 뺀다 (숨은 항목에 태그 등이 붙지 않게)
        ids = {row.item["id"] for row in self._rows}
        self._selected &= ids
        if self._anchor_id not in ids:
            self._anchor_id = None
        self._apply_selection()
        self._update_rainbow()
        if self._calendar():
            self._refresh_calendar_pane()
        self.items_changed.emit()

    def _open_counts(self) -> dict:
        """페이지 id -> 체크 안 한 할 일 수 (구분선 제외) - 페이지 이름 칩 / 바로가기에 표시.
        설정(Appearance "페이지 할 일 수")에 따라 하위 포함 / 최상위 할 일만.
        고정 페이지 "미완료"는 계층 없이 모은 목록이라 늘 모은 할 일 수"""
        top_only = theme.current().page_count == "top"
        counts = dict.fromkeys(self._page_ids(), 0)
        for item in self._items:
            if item["done"] or todo_store.is_separator(item["text"]):
                continue
            if top_only and item.get("parent_id") is not None:
                continue
            counts[item["page_id"]] = counts.get(item["page_id"], 0) + 1
        counts[todo_pages.PENDING_ID] = len(todo_filter.pending(self._items))
        # 캘린더: 오늘이 날짜인 하지 않은 할 일 수
        today = datetime.now().astimezone().date()
        counts[todo_pages.CALENDAR_ID] = calendar_data.today_open(self._items, today)
        return counts

    def _new_row(self) -> "TodoRow":
        row = TodoRow(
            self.reminders,
            self._snippets_provider,
            self._tag_color,
            parent=self.container,
        )
        row.toggled.connect(self.set_done)
        row.deleted.connect(self.delete_item)
        row.edited.connect(self.edit_item)
        row.collapse_toggled.connect(self.toggle_collapse)
        row.clicked.connect(self._on_row_clicked)
        row.drag_started.connect(self._begin_drag)
        row.drag_moved.connect(self._update_drag)
        row.drag_released.connect(self._finish_drag)
        row.drag_canceled.connect(self._end_drag)
        return row

    def _stash_row(self, row: "TodoRow"):
        """지금은 보이지 않는 행을 숨겨 둔다 (레이아웃에서 빼고, 행은 그대로 둬서 다시 쓴다)."""
        if row.isHidden():
            return
        focus = QApplication.focusWidget()
        if focus is not None and row.isAncestorOf(focus):
            # 포커스를 가진 행을 숨기면 Qt 가 다음 위젯으로 포커스를 넘기며 목록을 스크롤한다
            self.container.setFocus(Qt.OtherFocusReason)
        row.hide()
        self.list_layout.removeWidget(row)

    def _drop_row(self, row: "TodoRow"):
        self._stash_row(row)
        row.deleteLater()

    # ==================================================
    # 캘린더 (고정 페이지 "캘린더" / 캘린더 창이 함께 쓰는 할 일 쪽 동작)
    # ==================================================
    def tag_color(self, key):
        """태그 키의 색 (캘린더 막대 / 점). 없으면 None"""
        return self._tag_color(key)

    def set_calendar_shortcut(self, keys: str):
        """캘린더 버튼 툴팁에 설정 단축키(PortableText, "" 이면 없음)를 붙인다 (ClockWidget.apply_shortcuts)."""
        text = QKeySequence(keys, QKeySequence.PortableText).toString(QKeySequence.NativeText)
        self.btn_calendar.setToolTip(f"캘린더 열기 ({text})" if text else "캘린더 열기")

    def real_page_id(self) -> int:
        """캘린더에서 추가한 할 일이 기본으로 들어갈 페이지 (마지막으로 본 실제 페이지 - _real_page_id)"""
        return self._real_page_id()

    def target_page_name(self) -> str:
        """캘린더에서 추가한 할 일이 들어갈 페이지 이름 (_real_page_id)"""
        page_id = self._real_page_id()
        return next((page["name"] for page in self._pages if page["id"] == page_id), "")

    def add_dated(self, text: str, day, at=None, page_id=None):
        """캘린더(창 / 페이지)에서 그날 할 일 추가: 리마인더 토큰이 없으면 day 의 at(기본 09:00) 토큰을 붙여
        page_id 페이지(창의 "추가할 페이지", 없거나 None 이면 마지막으로 본 실제 페이지)의 최상위 맨 뒤에 넣는다.
        이미 지난 시각이면 알린 것으로 쳐서 팝업이 뜨지 않는다. 되돌리기 한 걸음이다. 넣은 할 일 id (본문이 비면 None)"""
        text = calendar_data.dated_text(text, day, at)
        if not todo_store.strip_reminder(text):
            return None
        if page_id not in self._page_ids():
            page_id = self._real_page_id()
        item = todo_store.new_item(text, page_id)
        calendar_data.past_fired(item, datetime.now().astimezone())
        self._items.append(item)
        self._save_and_rebuild()
        return item["id"]

    def set_calendar_provider(self, provider):
        """provider: (날짜 목록, 보관 포함 여부) -> [calendar_data.Entry] (TaskPinApp - Task 는 DB 에서 읽는다)"""
        self._calendar_provider = provider
        self.refresh_calendar()

    def refresh_calendar(self):
        """캘린더 페이지를 보는 중이면 다시 읽는다 (Task / 날짜 / 보이기 설정이 바뀜)."""
        if self._calendar():
            self._refresh_calendar_pane()

    def _refresh_calendar_pane(self):
        pane = self._ensure_calendar_pane()
        pane.set_filters(self._calendar_filters())
        pane.refresh()

    def _ensure_calendar_pane(self) -> CalendarPane:
        """캘린더 페이지를 처음 볼 때 달력을 만들어 목록 자리 옆에 (숨겨) 둔다."""
        if self._calendar_pane is None:
            pane = CalendarPane(
                lambda days, archived: self._calendar_provider(days, archived),
                self.target_page_name,
                self._snippets_provider,
                self.tag_color,
                parent=self,
            )
            pane.todo_toggled.connect(self.set_done)
            pane.todo_open.connect(self.reveal_item)
            pane.todo_add.connect(self.add_dated)
            pane.task_open.connect(self.task_open_requested)
            pane.filters_changed.connect(self.calendar_filters_changed)
            pane.hide()
            self._middle.insertWidget(self._middle.indexOf(self.scroll) + 1, pane, 1)
            self._calendar_pane = pane
        return self._calendar_pane

    # ==================================================
    # 페이지 (엑셀 시트처럼 독립된 목록 - manager/todo_pages, 표시는 ui/page_bar)
    # ==================================================
    def set_page(self, page_id: int):
        """그 페이지로 넘긴다. 선택은 풀고, 검색 줄은 그대로 두어 새 페이지에서 다시 거른다.
        설정 "페이지 스크롤 기억"이 켜져 있으면 떠나는 페이지의 스크롤 자리를 남기고, 돌아온 페이지는
        그 자리로 (처음 보는 페이지는 맨 위)."""
        if page_id == self._page_id or page_id not in self._nav_ids():
            return
        # 미끄러지는 중이면 가려던 자리를 남긴다
        self._scroll_pos[self._page_id] = self._smooth.value()
        self._page_id = page_id
        if not self._fixed():
            self._last_real_page = page_id
        self._selected.clear()
        self._anchor_id = None
        self._apply_page_mode()
        self._rebuild()
        self._restore_scroll()
        self._sync_page_bar()
        self.page_changed.emit(page_id)

    def _restore_scroll(self):
        """지금 페이지의 남겨 둔 스크롤 자리로 (기억을 껐거나 처음 보는 페이지면 맨 위).
        막 다시 그린 목록은 스크롤 범위가 아직 옛 크기라서 레이아웃을 지금 끝낸 뒤에 맞춘다 (_reveal 과 같이)."""
        value = self._scroll_pos.get(self._page_id, 0) if self._remember_scroll() else 0
        self._smooth.stop()  # 떠난 페이지에서 미끄러지던 것이 새 페이지를 밀지 않게
        bar = self.scroll.verticalScrollBar()
        if value:
            self.list_layout.activate()
            QApplication.sendPostedEvents(None, QEvent.LayoutRequest)
        bar.setValue(value)

    def _paint_enter_icon(self, t: theme.Theme):
        """입력칸 Enter 아이콘을 지금 테마 색으로: 켜짐 = 강조색, 꺼짐(글자 없음) = 흐린 색"""
        ratio = self.devicePixelRatioF()
        self._enter_ratio = ratio
        icon = QIcon()
        icon.addPixmap(painted.enter_pixmap(t.accent, ENTER_ICON_PX, ratio), QIcon.Normal)
        icon.addPixmap(
            painted.enter_pixmap(t.text_dim, ENTER_ICON_PX, ratio), QIcon.Disabled
        )
        self.enter_action.setIcon(icon)
        self._update_enter_action()

    def _update_enter_action(self, *_):
        """글자가 있을 때만 누를 수 있고, 미완료 페이지(입력칸 꺼짐)에서는 숨긴다."""
        self.enter_action.setVisible(not self._fixed())
        self.enter_action.setEnabled(bool(self.input.text().strip()))

    def _apply_page_mode(self):
        """고정 페이지(미완료 / 캘린더)에서는 입력칸을 끈다 (모은 목록이라 넣을 자리가 없다).
        캘린더 페이지는 목록 / 검색 줄 / 입력칸 대신 달력을 보인다 (열려 있던 검색 줄은 떠날 때 다시 보인다).
        포커스를 가진 입력칸을 끄면 Qt 가 다음 위젯으로 넘기며 목록을 스크롤하므로 목록으로 먼저 돌린다."""
        fixed = self._fixed()
        calendar = self._calendar()
        if fixed and self.input.hasFocus():
            self.container.setFocus(Qt.OtherFocusReason)
        self.input.setEnabled(not fixed)
        self._update_enter_action()
        self._update_placeholder()
        if calendar:
            pane = self._ensure_calendar_pane()
            if not self.filter_bar.isHidden():
                self._search_was_open = True
                self.filter_bar.hide()
            focused = self.isAncestorOf(QApplication.focusWidget())
            self.scroll.hide()
            self.input_row.hide()
            pane.show()
            if focused:
                pane.setFocus(Qt.OtherFocusReason)
        elif self._calendar_pane is not None and not self._calendar_pane.isHidden():
            if self._calendar_pane.isAncestorOf(QApplication.focusWidget()) or (
                QApplication.focusWidget() is self._calendar_pane
            ):
                self.container.setFocus(Qt.OtherFocusReason)
            self._calendar_pane.hide()
            self.scroll.show()
            self.input_row.show()
            if getattr(self, "_search_was_open", False):
                self._search_was_open = False
                self.filter_bar.show()

    def _update_placeholder(self):
        if self._fixed():
            text = PLACEHOLDER_PENDING if self._pending() else PLACEHOLDER_CALENDAR
        else:  # 선택한 채로 입력하면 하위로 들어간다는 것을 보여준다
            text = PLACEHOLDER_CHILD if self._selected else PLACEHOLDER
        self.input.setPlaceholderText(text)

    def step_page(self, step: int):
        """앞(-1) / 뒤(+1) 페이지 (단축키 Ctrl+PgUp / Ctrl+PgDown, 페이지 표시 위 휠). 끝에서는 멈춘다."""
        ids = self._nav_ids()
        idx = ids.index(self._page_id) + step
        if 0 <= idx < len(ids):
            self.set_page(ids[idx])

    def go_page_edge(self, last: bool):
        """맨 앞(고정 페이지 "미완료") / 맨 뒤 페이지 (단축키 Ctrl+Shift+PgUp / Ctrl+Shift+PgDown)"""
        ids = self._nav_ids()
        self.set_page(ids[-1] if last else ids[0])

    def open_page_switcher(self):
        """페이지 바로가기 창(F5): 이름으로 찾아 고른 페이지로 넘어간다."""
        dialog = PageSwitcher(
            self._nav_pages(), self._page_id, self._open_counts(), parent=self
        )
        if dialog.exec_over(self.window()):
            self.set_page(dialog.page_id())

    def add_page(self):
        """새 페이지("페이지 N")를 맨 뒤에 만들고 그리로 넘어간다."""
        page = todo_pages.add(todo_pages.next_name(self._pages))
        if page is not None:
            self._pages = todo_pages.load()
            self._record()
            self.set_page(page["id"])

    def import_pages(self, pages: list) -> int:
        """가져오기: todo_import.parse 결과([{"name", "items"}])를 페이지마다 맨 뒤 새 페이지로 넣고
        첫 새 페이지로 넘어간다. 만든 페이지 수를 돌려준다 (페이지를 만들지 못하면 그 페이지는 건너뜀)."""
        with self._undo_group():  # 가져온 페이지 + 할 일을 한 걸음으로
            return self._import_pages(pages)

    def _import_pages(self, pages: list) -> int:
        made_ids = []
        for page in pages:
            made = todo_pages.add(page["name"])
            if made is None:
                continue
            for item in page["items"]:
                item["page_id"] = made["id"]
            self._items.extend(page["items"])  # 문서 순서 그대로 (형제 순서 = 목록 순서)
            made_ids.append(made["id"])
        if not made_ids:
            return 0
        self._pages = todo_pages.load()
        todo_store.save_todos(self._items)
        self.set_page(made_ids[0])  # 다시 그리기 / 페이지 표시까지
        return len(made_ids)

    def rename_page(self):
        """지금 페이지 이름 바꾸기 (태그 추가 창을 색 칸 없이 쓴다, 이름에도 스니펫이 바뀐다).
        고정 페이지 "미완료"는 바꾸지 않는다."""
        if self._fixed():
            return
        page = self._current_page()
        dialog = TagDialog(
            title="페이지 이름",
            ok_text="변경",
            name=page["name"],
            with_color=False,
            placeholder="이름 (예: 업무)",
            max_length=todo_pages.NAME_MAX,
            snippets_provider=self._snippets_provider,
            parent=self,
        )
        if dialog.exec_over(self.window()):
            name = todo_pages.clean_name(dialog.name(), page["name"])
            todo_pages.rename(page["id"], name)
            self._reload_pages()
            self._record()

    def move_page(self, step: int):
        """지금 페이지를 앞(-1) / 뒤(+1)로 옮긴다. (고정 페이지 "미완료"는 늘 맨 앞)"""
        if self._fixed():
            return
        ids = self._page_ids()
        idx = ids.index(self._page_id)
        if 0 <= idx + step < len(ids):
            self.move_page_to(self._page_id, idx + step)

    def move_page_to(self, page_id: int, index: int):
        """페이지를 index 자리로 옮긴다. index 는 실제 페이지 순서 (앞/뒤로 옮기기)"""
        if todo_pages.is_fixed(page_id):
            return
        ids = self._page_ids()
        order = todo_pages.moved(ids, page_id, index)
        if order != ids:
            todo_pages.reorder(order)
            self._reload_pages()
            self._record()

    def delete_page(self):
        """지금 페이지를 지운다 (마지막 한 장은 지우지 않는다). 남은 할 일은 한 묶음으로 삭제 이력에 넣어
        되돌릴 수 있게 하고(페이지가 없으니 되돌리면 그때 보던 페이지로), 앞 페이지(없으면 뒤)로 넘어간다.
        고정 페이지 "미완료"는 지우지 않는다."""
        if len(self._pages) < 2 or self._fixed():
            return
        page = self._current_page()
        ids = [
            item["id"]
            for item, _ in todo_tree.flatten(
                self._page_items(), self._sort_key, hide_collapsed=False
            )
        ]
        dialog = ConfirmDialog(
            "페이지 삭제",
            f"'{page['name']}' 페이지를 삭제할까요?",
            confirm_text="삭제",
            note=(
                f"할 일 {len(ids)}개는 삭제 이력으로 옮겨져 되돌릴 수 있습니다."
                if ids
                else ""
            ),
            danger=True,
            parent=self,
        )
        if not dialog.exec_over(self.window()):
            return
        page_ids = self._page_ids()
        idx = page_ids.index(page["id"])
        neighbor = page_ids[idx - 1] if idx > 0 else page_ids[idx + 1]
        with self._undo_group():  # 할 일 삭제 + 페이지 삭제를 한 걸음으로 (Ctrl+Z 면 페이지째 돌아옴)
            self._delete(ids)
            todo_pages.remove(page["id"])
            self._pages = todo_pages.load()
            self.set_page(neighbor)
        self._scroll_pos.pop(page["id"], None)

    def move_to_page(self, page_id: int):
        """우클릭 "페이지로 이동": 선택 항목을 하위와 함께 그 페이지의 최상위 맨 뒤로 옮긴다."""
        if self._fixed() or page_id not in self._page_ids():
            return
        moving = set()
        for root_id in todo_tree.top_selected(self._items, self._selected_ids()):
            root = self._find(root_id)
            root["parent_id"] = None
            for item in [root] + todo_tree.descendants(self._items, root_id):
                item["page_id"] = page_id
                moving.add(item["id"])
        if not moving:
            return
        # 옮기는 항목끼리의 순서(형제 순서)는 그대로 두고 맨 뒤로
        self._items[:] = [item for item in self._items if item["id"] not in moving] + [
            item for item in self._items if item["id"] in moving
        ]
        self.clear_selection()
        self._save_and_rebuild()

    def _on_calendar_toggled(self, visible: bool):
        """페이지 우클릭 "캘린더 페이지 표시": 위젯이 설정에 저장한 뒤 페이지 표시를 맞춘다."""
        self.calendar_visibility_changed.emit(visible)
        self.sync_pending_page()

    def _on_pending_toggled(self, visible: bool):
        """페이지 우클릭 "미완료 페이지 표시": 위젯이 설정에 저장한 뒤 페이지 표시를 맞춘다."""
        self.pending_visibility_changed.emit(visible)
        self.sync_pending_page()

    def sync_pending_page(self):
        """설정(미완료 / 캘린더 페이지 표시)이 바뀐 뒤: 숨겼는데 그 페이지를 보는 중이면 첫 페이지로 넘기고
        페이지 표시를 다시 맞춘다 (설정 가져오기에서도 부른다)."""
        if self._page_id not in self._nav_ids():
            self.set_page(self._pages[0]["id"])
        else:
            self._sync_page_bar()

    def _current_page(self) -> dict:
        return next(page for page in self._nav_pages() if page["id"] == self._page_id)

    def _reload_pages(self):
        self._pages = todo_pages.load()
        self._sync_page_bar()

    # ==================================================
    # 되돌리기 / 다시 실행 (manager/todo_undo)
    # ==================================================
    def _reset_history(self):
        """기록을 비우고 지금 상태를 기준으로 (처음 / 프로필 바꾸기 / 초기화)"""
        self._history.clear()
        self._undo_effects = []
        self._baseline = todo_undo.snapshot(self._items, self._pages)

    def _record(self):
        """마지막 기준 이후 바뀐 것을 한 걸음으로 쌓고 기준을 지금으로 (_undo_group 안에서는 끝날 때 한 번)"""
        if self._undo_hold:
            return
        change = todo_undo.diff(
            self._baseline, self._items, self._pages, self._undo_effects
        )
        self._undo_effects = []
        if change is not None:
            self._history.push(change)
        self._baseline = todo_undo.snapshot(self._items, self._pages)

    @contextmanager
    def _undo_group(self):
        """안에서 일어난 여러 변경(저장)을 한 걸음으로 묶는다 (페이지 삭제 / 가져오기)"""
        self._undo_hold += 1
        try:
            yield
        finally:
            self._undo_hold -= 1
            if not self._undo_hold:
                self._record()

    def undo_label(self):
        """되돌릴 걸음 이름 (메뉴) / 없으면 None"""
        return self._history.undo_label()

    def redo_label(self):
        return self._history.redo_label()

    def undo(self):
        """되돌리기 (Ctrl+Z / 설정 단축키): 마지막 걸음 전으로"""
        self._step_history(undo=True)

    def redo(self):
        """다시 실행 (Ctrl+Y · Ctrl+Shift+Z / 설정 단축키): 되돌린 걸음을 다시"""
        self._step_history(undo=False)

    def _step_history(self, undo: bool):
        """걸음 하나를 되돌리거나 다시 적용한다: DB 부수효과(삭제 이력 / 보관) -> 페이지 -> 할 일 순으로 맞춰
        저장하고, 바뀐 할 일의 페이지로 가서 골라 보인다. 끌거나 행을 고치는 중에는 하지 않는다."""
        if self._drag_ids is not None or any(row.editing for row in self._rows):
            return
        change = self._history.undo_step() if undo else self._history.redo_step()
        if change is None:
            return
        side = todo_undo.BEFORE if undo else todo_undo.AFTER
        # 보관 / 보관 해제는 save_todos 보다 먼저 (보관하지 않은 행 중 목록에 없는 행은 저장이 지운다)
        for kind, target, before, after in change["effects"]:
            value = before if undo else after
            if kind == todo_undo.TRASH:
                if value:
                    todo_trash.unmark_restored(target)
                else:
                    todo_trash.mark_restored(target)
            elif kind == todo_undo.ARCHIVE:
                if value:
                    todo_store.archive_items(list(target))
                else:
                    todo_store.unarchive_items(list(target))
        pages = change["pages_" + side]
        if todo_undo.snapshot([], self._pages)["pages"] != pages:
            todo_pages.restore(pages)
            self._pages = todo_pages.load()
        self._items = todo_undo.apply(change, self._items, side)
        page_ids = self._page_ids()
        for item in self._items:
            if item["page_id"] not in page_ids:  # 페이지가 없어진 할 일은 첫 페이지로 (__init__ 과 같이)
                item["page_id"] = page_ids[0]
        todo_tree.detach_orphans(self._items)
        todo_store.save_todos(self._items)
        self._baseline = todo_undo.snapshot(self._items, self._pages)
        self._end_cut_if_gone()
        self._show_change(change, side)

    def _end_cut_if_gone(self):
        """잘라 둔 항목이 되돌리기로 없어졌으면 잘라내기를 푼다"""
        if self._cut_ids and not all(self._find(i) for i in self._clipboard["ids"]):
            self._set_clipboard(None)

    def _show_change(self, change: dict, side: str):
        """되돌린 / 다시 적용한 걸음의 할 일이 있는 페이지로 가서 그 할 일을 골라 보인다.
        할 일이 모두 빠졌으면(추가를 되돌림) 그 할 일이 있던 페이지만 보여준다.
        캘린더 페이지를 보는 중이고 페이지 목록이 그대로면 떠나지 않는다 (바뀐 것이 달력에 바로 보인다)."""
        other = todo_undo.AFTER if side == todo_undo.BEFORE else todo_undo.BEFORE
        if self._calendar() and change["pages_" + side] == change["pages_" + other]:
            return
        ids = todo_undo.changed_ids(change)
        page_ids = self._page_ids()
        target = None
        for item_id in ids:
            state = change[side].get(item_id) or change[other].get(item_id)
            if state is not None and state.get("page_id") in page_ids:
                target = state["page_id"]
                break
        if target is None:  # 페이지만 바뀜: 다시 생긴 페이지, 아니면 지금 페이지 (없어졌으면 첫 페이지)
            restored = [
                page["id"]
                for page in change["pages_" + side]
                if page["id"] not in {p["id"] for p in change["pages_" + other]}
            ]
            if restored and restored[0] in page_ids:
                target = restored[0]
            elif self._page_id in self._nav_ids():
                target = self._page_id
            else:
                target = page_ids[0]
        shown = [
            item_id
            for item_id in ids
            if (item := self._find(item_id)) is not None and item["page_id"] == target
        ]
        if shown and not self._fixed():
            for item_id in shown:
                todo_tree.expand_ancestors(self._items, item_id)  # 접힌 상위 아래면 펴서 보이게
            self._show_items(shown)
        else:
            if target != self._page_id:
                self.set_page(target)
            else:
                self._rebuild()
            self._sync_page_bar()
        self.container.setFocus(Qt.OtherFocusReason)

    # ==================================================
    # 선택
    # ==================================================
    def _on_row_clicked(self, row: "TodoRow", modifiers):
        """클릭: 그 행만 / Ctrl: 하나씩 추가·빼기 / Shift: 마지막으로 클릭한 행부터 범위"""
        item_id = row.item["id"]
        order = [r.item["id"] for r in self._rows]
        if modifiers & Qt.ShiftModifier and self._anchor_id in order:
            a, b = sorted((order.index(self._anchor_id), order.index(item_id)))
            span = set(order[a : b + 1])
            self._selected = (
                self._selected | span if modifiers & Qt.ControlModifier else span
            )
        elif modifiers & Qt.ControlModifier:
            if item_id in self._selected:
                self._selected.discard(item_id)
            else:
                self._selected.add(item_id)
                self._anchor_id = item_id
        else:
            self._selected = {item_id}
            self._anchor_id = item_id
        self.container.setFocus(Qt.MouseFocusReason)
        self._apply_selection()

    def _select_only(self, item_id):
        self._selected = {item_id}
        self._anchor_id = item_id
        self._apply_selection()

    def clear_selection(self):
        if self._selected:
            self._selected.clear()
            self._anchor_id = None
            self._apply_selection()

    def _apply_selection(self):
        current = self._current_id()
        if current is not None:  # 선택을 풀어도 ↑↓ 를 여기서 다시 시작한다
            self._last_ids[self._page_id] = current
        self.container.update()  # 선택 테두리 (_paint_selection)
        self._update_placeholder()

    def _selection_blocks(self) -> list:
        """화면에서 이어진 선택 행 묶음 [[row, ...], ...]"""
        blocks, block = [], []
        for row in self._rows:
            if row.item["id"] in self._selected:
                block.append(row)
            elif block:
                blocks.append(block)
                block = []
        if block:
            blocks.append(block)
        return blocks

    def _paint_list(self):
        """목록(container)에 직접 그리는 것: 행 구분선 -> 하위 레벨 가이드 선 -> 선택 테두리.
        container 의 Paint 이벤트에서 부르므로 행(자식)보다 먼저, 행의 hover 배경 아래에 그려진다."""
        if not self._rows:
            return
        t = theme.current()
        painter = QPainter(self.container)
        painter.setRenderHint(QPainter.Antialiasing)
        if t.todo_row_lines:
            self._paint_row_lines(painter, t)
        if t.todo_guides:
            self._paint_guides(painter, t)
        self._paint_selection(painter, t)
        painter.end()

    def _paint_row_lines(self, painter: QPainter, t: theme.Theme):
        """행 구분선: 이웃 행 사이 간격의 첫 픽셀 줄"""
        painter.setPen(QPen(t.overlay_color(ROW_LINE_ALPHA), 1))
        for upper, lower in zip(self._rows, self._rows[1:]):
            y = upper.geometry().bottom() + 1.5  # 픽셀 가운데 - 1px 선이 흐려지지 않게
            geo = lower.geometry()
            painter.drawLine(QPointF(geo.left(), y), QPointF(geo.right() + 1, y))

    def _paint_guides(self, painter: QPainter, t: theme.Theme):
        """하위 레벨 가이드 선: 상위의 ▸/▾ 가운데에서 내려와 하위 행들 왼쪽을 잇는 세로선.
        행마다 자기 위 간격부터 아래 끝까지 그어서 같은 상위 아래 이어진 행끼리는 한 줄이 된다."""
        color = QColor(t.accent)
        color.setAlpha(GUIDE_ALPHA)
        painter.setPen(QPen(color, 1))
        gap = self.list_layout.spacing()
        for row in self._rows:
            geo = row.geometry()
            for level in range(row.depth):
                x = geo.left() + ROW_PAD + _indent(level) + TOGGLE_SIZE // 2 + 0.5
                painter.drawLine(
                    QPointF(x, geo.top() - gap), QPointF(x, geo.bottom() + 1)
                )

    def _paint_selection(self, painter: QPainter, t: theme.Theme):
        """선택 테두리: 이어진 선택 행 묶음마다 둥근 사각형 하나.
        왼쪽 끝은 묶음에서 가장 얕은 레벨의 들여쓰기에 맞춘다."""
        blocks = self._selection_blocks()
        if not blocks:
            return
        painter.setPen(QPen(QColor(t.accent), SELECTED_BORDER))
        painter.setBrush(Qt.NoBrush)
        half = SELECTED_BORDER / 2
        for block in blocks:
            top = block[0].geometry().top()
            bottom = block[-1].geometry().bottom() + 1
            left = min(row.geometry().left() + row.indent() for row in block)
            right = block[0].geometry().right() + 1
            rect = QRectF(left, top, right - left, bottom - top)
            painter.drawRoundedRect(
                rect.adjusted(half, half, -half, -half), ROW_RADIUS, ROW_RADIUS
            )

    # ==================================================
    # 우클릭 메뉴
    # ==================================================
    def _row_at(self, global_pos: QPoint):
        for row in self._rows:
            if row.rect().contains(row.mapFromGlobal(global_pos)):
                return row
        return None

    def contextMenuEvent(self, event):
        """우패널 메뉴. 선택하지 않은 행에서 열면 그 행만 선택하고, 빈 곳에서 열면 선택을 푼다.
        메뉴 키 / Shift+F10 은 커서 자리가 아니라 지금 행에서 연다 (show_current_menu)."""
        if self._calendar():  # 달력의 줄 메뉴는 CalendarPane 이 띄운다
            event.accept()
            return
        if event.reason() == QContextMenuEvent.Keyboard:
            self.show_current_menu()
            return
        row = self._row_at(event.globalPos())
        if row is None:
            self.clear_selection()
        elif row.item["id"] not in self._selected:
            self._select_only(row.item["id"])
        self._show_menu(event.globalPos(), row)

    def show_current_menu(self):
        """메뉴 키: 지금 행(마지막으로 고른 행)을 보이게 하고 그 바로 아래에 메뉴를 띄운다.
        (키보드 메뉴 이벤트의 위치는 목록 가운데라 그대로 쓰면 엉뚱한 행에서 열린다)
        고른 행이 없으면 목록 왼쪽 위에 빈 곳 메뉴를 띄운다."""
        if self._calendar():
            return
        row = self._current_row()
        if row is not None:
            self._reveal(row, NAV_SCROLL_MARGIN)
            pos = row.mapToGlobal(QPoint(ROW_PAD + row.indent(), row.height()))
        else:
            pos = self.scroll.viewport().mapToGlobal(QPoint(ROW_PAD, ROW_PAD))
        self._show_menu(pos, row)

    def _show_menu(self, pos: QPoint, row):
        """row: 메뉴를 연 행 (빈 곳이면 None) - "아래에 구분선 추가" 자리"""
        t = theme.current()
        menu = QMenu(self)
        pending = self._fixed()  # 미완료 페이지: 모은 목록이라 추가 / 자리 바꾸기는 끈다

        if pending and row is not None:
            item_id = row.item["id"]
            menu.addAction(
                menus.icon("open"),
                "원래 페이지에서 보기",
                lambda: self.reveal_item(item_id),
            )
            menu.addSeparator()

        # 연관된 것끼리 묶는다: 찾기·이동 / 접기 / 추가·삭제 / 태그 / 정리·내보내기
        menu.addAction(menus.icon("search"), "검색", self.open_search)
        self._add_move_page_menu(menu)
        menu.addSeparator()

        page_items = self._page_items()
        parents = {item.get("parent_id") for item in page_items}
        folds = [
            bool(item.get("collapsed")) for item in page_items if item["id"] in parents
        ]
        act_fold = menu.addAction(
            menus.icon("collapse"), "모두 접기", lambda: self.set_all_collapsed(True)
        )
        act_fold.setEnabled(not pending and not all(folds))
        act_unfold = menu.addAction(
            menus.icon("expand"), "모두 펼치기", lambda: self.set_all_collapsed(False)
        )
        act_unfold.setEnabled(not pending and any(folds))
        menu.addSeparator()

        undo_label, redo_label = self.undo_label(), self.redo_label()
        act_undo = menu.addAction(
            menus.icon("undo"),
            f"되돌리기 ({undo_label})\tCtrl+Z" if undo_label else "되돌리기\tCtrl+Z",
            self.undo,
        )
        act_undo.setEnabled(undo_label is not None)
        act_redo = menu.addAction(
            menus.icon("redo"),
            f"다시 실행 ({redo_label})\tCtrl+Y" if redo_label else "다시 실행\tCtrl+Y",
            self.redo,
        )
        act_redo.setEnabled(redo_label is not None)
        act_add = menu.addAction(menus.icon("add"), "추가", self.focus_input)
        anchor_id = row.item["id"] if row is not None else None
        act_line = menu.addAction(
            menus.icon("line"),
            "아래에 구분선 추가",
            lambda: self.add_separator_below(anchor_id),
        )
        for action in (act_add, act_line):
            action.setEnabled(not pending)
        act_delete = menu.addAction(menus.icon("delete"), "삭제", self.delete_selected)
        act_delete.setEnabled(bool(self._selected))
        self._add_history_menu(menu)
        menu.addSeparator()

        # 탭 뒤는 메뉴 오른쪽에 흐리게 보이는 키 (고정 키 - 설정에서 다른 키를 더 정할 수 있다)
        act_cut = menu.addAction(menus.icon("cut"), "잘라내기\tCtrl+X", self.cut_selected)
        act_copy = menu.addAction(menus.icon("copy"), "복사\tCtrl+C", self.copy_selected)
        for action in (act_cut, act_copy):
            action.setEnabled(bool(self._selected))
        act_cut.setEnabled(bool(self._selected) and not pending)
        act_paste = menu.addAction(menus.icon("paste"), "붙여넣기\tCtrl+V", self.paste)
        act_paste.setEnabled(self._can_paste())
        menu.addSeparator()

        self._add_tag_menu(menu, t)
        menu.addSeparator()

        self._add_clear_menu(menu)
        self._add_export_menu(menu, bool(page_items))
        self._add_import_menu(menu)

        menu.exec(pos)

    def _add_clear_menu(self, menu: QMenu):
        """우클릭 "완료 항목 정리" 서브메뉴: 선택 항목 / 이 페이지 / 모든 페이지(경고 확인 창)"""
        clear = QMenu("완료 항목 정리", menu)  # 부모를 준다 - _add_history_menu 참고
        clear.setIcon(menus.icon("clean"))
        menu.addMenu(clear)
        any_done = False
        for scope, label in (
            ("selected", "선택 항목"),
            ("page", "이 페이지"),
            ("all", "모든 페이지…"),
        ):
            count = len(self._done_ids(scope))
            action = clear.addAction(
                f"{label}  ({count})" if count else label,
                lambda _=False, sc=scope: self.clear_done(sc),
            )
            action.setEnabled(bool(count))
            any_done = any_done or bool(count)
        clear.setEnabled(any_done)

    def _add_export_menu(self, menu: QMenu, has_page_items: bool):
        """우클릭 "내보내기" 서브메뉴: 현재 페이지 / 전체 페이지 / 보관 항목 전체 (Markdown)"""
        export_menu = QMenu("내보내기", menu)  # 부모를 준다 - _add_history_menu 참고
        export_menu.setIcon(menus.icon("export"))
        menu.addMenu(export_menu)
        act_page = export_menu.addAction(
            "현재 페이지…", lambda: self.export_requested.emit(todo_export.PAGE)
        )
        act_page.setEnabled(has_page_items)
        act_all = export_menu.addAction(
            "전체 페이지…", lambda: self.export_requested.emit(todo_export.ALL)
        )
        act_all.setEnabled(bool(self._items))
        act_archived = export_menu.addAction(
            "보관 항목 전체…",
            lambda: self.export_requested.emit(todo_export.ARCHIVED),
        )
        act_archived.setEnabled(bool(todo_store.load_archived()))

    def _add_import_menu(self, menu: QMenu):
        """우클릭 "가져오기" 서브메뉴: Markdown 체크리스트를 새 페이지로 (한 페이지 / ## 섹션마다 페이지).
        새 페이지를 만들므로 미완료 페이지에서도 켠다."""
        import_menu = QMenu("가져오기", menu)  # 부모를 준다 - _add_history_menu 참고
        import_menu.setIcon(menus.icon("import"))
        menu.addMenu(import_menu)
        import_menu.addAction(
            "한 페이지로…", lambda: self.import_requested.emit(todo_import.SINGLE)
        )
        import_menu.addAction(
            "섹션마다 페이지로…",
            lambda: self.import_requested.emit(todo_import.SECTIONS),
        )

    def _add_tag_menu(self, menu: QMenu, t: theme.Theme):
        """우클릭 "태그" 서브메뉴: 기본 6색 -> 태그 없음 -> 사용자 태그 -> + 태그 추가"""
        # 선택 항목들의 지금 태그는 메뉴 한 칸을 강조색 테두리로 감싼다 (checked 항목 - 체크 표시 대신,
        # menus.CHECK_RING 으로 MenuStyle 이 그린다)
        tag_menu = QMenu("태그", menu)  # 부모를 준다 - _add_history_menu 참고
        tag_menu.setIcon(menus.icon("tag"))
        tag_menu.setProperty(menus.CHECK_RING, True)
        menu.addMenu(tag_menu)
        tag_menu.setEnabled(bool(self._selected))
        tags = {item.get("tag") for item in self._items if item["id"] in self._selected}
        # 선택 항목이 모두 같은 태그일 때만 표시 ("태그 없음"은 표시하지 않음)
        current = tags.pop() if len(tags) == 1 else None

        def add_tag_action(icon, name, key):
            action = tag_menu.addAction(icon, name, lambda _=False: self.set_tag(key))
            if key is not None and key == current:
                action.setCheckable(True)
                action.setChecked(True)

        for key in todo_store.TAGS:
            name, color = TAG_COLORS[key]
            add_tag_action(_tag_icon(color), name, key)
        tag_menu.addSeparator()
        add_tag_action(_tag_icon("", t.menu_disabled), "태그 없음", None)
        # 태그 없음 아래: 사용자가 추가한 태그 + 추가
        for tag in self._custom_tags_provider():
            add_tag_action(_tag_icon(tag["color"]), tag["name"], tag["id"])
        tag_menu.addAction(menus.icon("add"), "태그 추가…", self._create_tag)

    def _add_history_menu(self, menu: QMenu):
        """우클릭 "삭제 이력" 서브메뉴: 최근 n번의 삭제 중 되돌리지 않은 묶음 (최신 순).
        누르면 되돌린다."""
        # menu.addMenu("제목") 으로 만든 서브메뉴는 이 함수가 끝나면 PySide 가 지워 버린다
        # (addAction(글자, 함수) 를 넣었을 때) - 부모를 준 QMenu 로 만들어 붙인다
        history = QMenu("삭제 이력", menu)
        history.setIcon(menus.icon("history"))
        menu.addMenu(history)
        batches = todo_trash.recent(self._undo_limit_provider())
        history.setEnabled(bool(batches))
        metrics = history.fontMetrics()
        for batch in batches:
            texts = [
                todo_store.strip_reminder(entry["item"]["text"]) or "(빈 할 일)"
                for entry in batch["entries"]
            ]
            more = f" 외 {len(texts) - 1}개" if len(texts) > 1 else ""
            first = metrics.elidedText(texts[0], Qt.ElideRight, HISTORY_TEXT_PX)
            # "YYYY-MM-DD HH:MM:SS" -> "MM/DD HH:MM"
            stamp = batch["deleted_at"]
            when = f"{stamp[5:7]}/{stamp[8:10]} {stamp[11:16]}"
            history.addAction(
                f"{first}{more}  ·  {when}",
                lambda _=False, b=batch: self.restore_deleted(b),
            )

    def _add_move_page_menu(self, menu: QMenu):
        """우클릭 "페이지로 이동" 서브메뉴: 다른 페이지들 (선택이 있을 때만)"""
        move_menu = QMenu("페이지로 이동", menu)  # 부모를 준다 - _add_history_menu 참고
        move_menu.setIcon(menus.icon("move"))
        menu.addMenu(move_menu)
        others = [page for page in self._pages if page["id"] != self._page_id]
        move_menu.setEnabled(bool(self._selected) and bool(others) and not self._fixed())
        for page in others:
            move_menu.addAction(
                page["name"], lambda _=False, pid=page["id"]: self.move_to_page(pid)
            )

    def _create_tag(self):
        """태그 메뉴 "+ 태그 추가…": 이름 / 색을 골라 사용자 태그로 저장하고 선택 항목에 붙인다."""
        dialog = TagDialog(parent=self)
        if dialog.exec_over(self.window()):
            self.set_tag(self._add_custom_tag(dialog.name(), dialog.color()))

    # ==================================================
    # 드래그로 순서 / 레벨 변경
    # ==================================================
    def _begin_drag(self, row: "TodoRow"):
        """선택한 행을 끌면 선택 항목 전부, 아니면 그 행만 (선택도 그 행으로 바뀐다)"""
        item_id = row.item["id"]
        if item_id not in self._selected:
            self._select_only(item_id)
        if self._shown_ids is not None or self._fixed():
            # 거르는 중에는 옮기지 않는다 - 숨은 형제 사이 어디에 놓일지 알 수 없다 (미완료 페이지는 자리가 없다)
            return
        self._drag_ids = todo_tree.top_selected(self._items, self._selected_ids())
        self._drag_moving = set(self._drag_ids)
        for moving_id in self._drag_ids:
            self._drag_moving.update(
                other["id"] for other in todo_tree.descendants(self._items, moving_id)
            )
        self._drag_target = None

        self._drag_hotspot = row.mapFromGlobal(QCursor.pos())
        count = len(self._drag_ids)
        self._ghost_pixmaps = {
            copy: self._ghost_pixmap(row, count, copy) for copy in (False, True)
        }
        self._drag_copy = self._drag_copying()
        self._drag_ghost = self._make_ghost(row, self._ghost_pixmaps[self._drag_copy])
        self._drag_ghost.move(QCursor.pos() - self._drag_hotspot)
        self._drag_ghost.show()
        self._scroll_timer.start()
        self._update_drag()

    @staticmethod
    def _drag_copying() -> bool:
        """Ctrl 을 누르고 있으면 놓을 때 복사 (Shift / 그냥은 이동)"""
        return bool(QGuiApplication.queryKeyboardModifiers() & Qt.ControlModifier)

    @staticmethod
    def _ghost_pixmap(row: "TodoRow", count: int, copy: bool) -> QPixmap:
        """끌고 가는 행 그림 (여러 개면 개수 배지, 복사면 + 배지)"""
        t = theme.current()
        shot = row.grab()
        ratio = shot.devicePixelRatio()
        pixmap = QPixmap(shot.size())
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(0.5, 0.5, row.width() - 1, row.height() - 1)
        painter.setPen(QPen(QColor(t.accent), 1))
        painter.setBrush(QColor(t.bg))
        painter.drawRoundedRect(rect, ROW_RADIUS, ROW_RADIUS)
        painter.drawPixmap(0, 0, shot)
        badges = (["+"] if copy else []) + ([str(count)] if count > 1 else [])
        right = row.width() - 4
        for text in reversed(badges):  # 오른쪽부터: 개수, 그 왼쪽에 +
            width = 22 if text != "+" else DRAG_BADGE
            badge = QRectF(right - width, 2, width, DRAG_BADGE)
            painter.setBrush(QColor(t.accent))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(badge, DRAG_BADGE / 2, DRAG_BADGE / 2)
            painter.setPen(QColor(t.on_accent))
            painter.drawText(badge, Qt.AlignCenter, text)
            right -= width + 4
        painter.end()
        return pixmap

    @staticmethod
    def _make_ghost(row: "TodoRow", pixmap: QPixmap) -> QLabel:
        """커서를 따라다니는 반투명 행 그림 창"""
        ghost = QLabel(
            None, Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowTransparentForInput
        )
        ghost.setAttribute(Qt.WA_TranslucentBackground, True)
        ghost.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        ghost.setAttribute(Qt.WA_ShowWithoutActivating, True)
        ghost.setWindowOpacity(DRAG_GHOST_OPACITY)
        ghost.setPixmap(pixmap)
        ghost.resize(row.size())
        return ghost

    def _cursor_in_list(self) -> bool:
        viewport = self.scroll.viewport()
        return viewport.rect().contains(viewport.mapFromGlobal(QCursor.pos()))

    def _update_drag(self, *_):
        """커서 위치(또는 스크롤)에 맞춰 끌고 가는 그림과 놓을 자리 표시를 옮긴다."""
        if self._drag_ids is None:
            return
        pos = QCursor.pos()
        self._drag_ghost.move(pos - self._drag_hotspot)
        copying = self._drag_copying()
        if copying != self._drag_copy:  # Ctrl 을 누르거나 떼면 + 배지를 붙이거나 뗀다
            self._drag_copy = copying
            self._drag_ghost.setPixmap(self._ghost_pixmaps[copying])
        target = None
        if self._cursor_in_list():
            target = self._drop_target(self.container.mapFromGlobal(pos).y())
        self._drag_target = target
        self._show_drop_mark(target[2] if target is not None else None)

    def _finish_drag(self):
        """놓음: Ctrl 을 누르고 있으면 복사, 아니면(Shift 포함) 이동"""
        ids, target = self._drag_ids, self._drag_target
        action = self._copy_items if self._drag_copying() else self._move_items
        self._end_drag()
        if ids and target is not None:
            # 놓은 행이 이 시그널을 보내는 중이므로 행을 지우는(rebuild) 이동은 끝난 뒤에
            QTimer.singleShot(0, lambda: action(ids, target[0], target[1]))

    def _end_drag(self):
        """드래그 끝 / 취소(Esc)"""
        if self._drag_ids is None:
            return
        self._drag_ids = None
        self._drag_moving = set()
        self._drag_target = None
        self._scroll_timer.stop()
        self._drag_ghost.hide()
        self._drag_ghost.deleteLater()
        self._drag_ghost = None
        self._ghost_pixmaps = {}
        self._show_drop_mark(None)

    def _drop_target(self, y: int):
        """끌고 있는 항목들을 y 에 놓았을 때의 자리. 행 높이를 3등분해서
        위쪽(행 사이 여백 포함)은 그 행 앞, 가운데는 그 행의 하위 맨 뒤, 아래쪽은 다음 행 앞.
        구분선 행은 하위를 두지 않으므로 가운데도 다음 행 앞이다.

        Returns
        -------
        None : 끌고 있는 항목(또는 그 하위) 위 - 놓아도 아무 일 없음
        (새 상위 id, 이 id 앞으로 / None 이면 형제 맨 뒤, 표시) :
            표시는 ("line", 표시선 y, 레벨) 또는 ("box", 하위로 들어갈 행)
        """
        moving = self._drag_moving
        for row in self._rows:
            geo = row.geometry()
            if row.item["id"] in moving and geo.top() <= y <= geo.bottom():
                return None
        rows = [row for row in self._rows if row.item["id"] not in moving]
        if not rows:
            return None

        for idx, row in enumerate(rows):
            geo = row.geometry()
            if y > geo.bottom():
                continue
            third = geo.height() / 3
            if y < geo.top() + third:
                return (
                    row.item["parent_id"],
                    row.item["id"],
                    ("line", geo.top() - 1, row.depth),
                )
            if y < geo.bottom() - third and not row.separator:
                return row.item["id"], None, ("box", row)
            if idx + 1 < len(rows):
                nxt = rows[idx + 1]
                return (
                    nxt.item["parent_id"],
                    nxt.item["id"],
                    ("line", geo.bottom() + 1, nxt.depth),
                )
            break
        return None, None, ("line", rows[-1].geometry().bottom() + 1, 0)

    def _show_drop_mark(self, mark):
        """_drop_target 의 표시를 그린다. None 이면 모두 숨긴다."""
        if mark is not None and mark[0] == "line":
            _, y, depth = mark
            x = _indent(depth)
            self.drop_line.setGeometry(
                x,
                y - DROP_LINE_WIDTH // 2,
                self.container.width() - 4 - x,
                DROP_LINE_WIDTH,
            )
            self.drop_line.raise_()
            self.drop_line.show()
        else:
            self.drop_line.hide()

        if mark is not None and mark[0] == "box":
            row = mark[1]
            self.drop_box.setGeometry(row.geometry().adjusted(row.indent(), 0, 0, 0))
            self.drop_box.raise_()
            self.drop_box.show()
        else:
            self.drop_box.hide()

    def _auto_scroll(self):
        """드래그 중 커서가 목록 위/아래 끝(또는 그 바깥)에 있으면 계속 스크롤한다.
        끝에서 멀어질수록 빠르게. 스크롤되면 valueChanged 로 놓을 자리가 다시 계산된다."""
        viewport = self.scroll.viewport()
        pos = viewport.mapFromGlobal(QCursor.pos())
        if not (
            -AUTO_SCROLL_MARGIN <= pos.x() <= viewport.width() + AUTO_SCROLL_MARGIN
        ):
            return
        if pos.y() < AUTO_SCROLL_MARGIN:
            depth = AUTO_SCROLL_MARGIN - pos.y()
        elif pos.y() > viewport.height() - AUTO_SCROLL_MARGIN:
            depth = -(pos.y() - (viewport.height() - AUTO_SCROLL_MARGIN))
        else:
            return
        step = min(AUTO_SCROLL_MAX_STEP, 2 + abs(depth) // 3)
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.value() - step if depth > 0 else bar.value() + step)

    def _move_items(self, ids: list, parent_id, before_id):
        """ids 를 (하위와 함께) parent_id 아래 before_id 앞으로 (None 이면 형제 맨 뒤로) 옮긴다."""
        if todo_tree.move_many(self._items, ids, parent_id, before_id):
            for item_id in ids:
                todo_tree.expand_ancestors(self._items, item_id)  # 접힌 상위로 넣었으면 펼침
            self._save_and_rebuild()

    def _copy_items(self, ids: list, parent_id, before_id):
        """Ctrl 드래그: ids 를 하위와 함께 복사해 parent_id 아래 before_id 앞에 넣고 복사본을 고른다."""
        batch = [dict(item) for item in todo_tree.subtrees(self._items, ids)]
        if batch:
            target = (parent_id, before_id)
            self._finish_insert(self._insert_copies(batch, lambda _id: target))

    # ==================================================
    # 이벤트 / 입력칸
    # ==================================================
    def eventFilter(self, obj, event):
        if obj is self.container:
            if event.type() == QEvent.Paint:
                self._paint_list()  # 행(자식)보다 먼저, 목록 위에 그린다
            elif event.type() == QEvent.LayoutRequest:
                self.container.update()  # 행 높이가 바뀌면(수정 중 등) 테두리도 다시
            elif (
                event.type() == QEvent.MouseButtonPress
                and event.button() == Qt.LeftButton
            ):
                # 목록 빈 곳 클릭: 선택 해제 (누름은 그대로 올려 보내 위젯 창 이동은 유지)
                # 행에서 올라온 우클릭 누름까지 지우면 여러 개를 선택한 채 우클릭할 수 없다
                self.clear_selection()
            elif event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
                self.clear_selection()
                self.cancel_cut()
                return True
            elif (
                event.type() == QEvent.KeyPress
                and self.container.hasFocus()  # 행 편집칸에서 올라온 키는 그대로 둔다
                and self.handle_nav_key(event.key(), event.modifiers())
            ):
                return True  # 스크롤 영역의 화살표 스크롤 대신 선택을 옮긴다 (Delete 는 삭제)
            elif (
                event.type() == QEvent.KeyPress
                and event.key() in (Qt.Key_PageUp, Qt.Key_PageDown)
                and not event.modifiers()
            ):
                # 설정 목록 키가 아닌 PgUp / PgDn: 한 화면씩 휠처럼 미끄러지게 (Qt 기본은 바로 건너뜀)
                page = self.scroll.verticalScrollBar().pageStep()
                self._smooth.scroll_by(-page if event.key() == Qt.Key_PageUp else page)
                return True
        return super().eventFilter(obj, event)

    # ==================================================
    # 키보드 이동
    # ==================================================
    def set_nav_keys(self, mapping: dict):
        """설정 단축키 중 목록 키(삭제 / 잘라내기 / 복사 / 붙여넣기 / 위 / 아래 / 접기 / 펼치기 / 맨 위 / 맨 아래).
        mapping: {동작: PortableText} ("" 이면 끔, "G, G" 처럼 두 키도 됨). 고정 키(FIXED_NAV_KEYS)는 따로 늘 된다."""
        self._nav_keys = {}
        for action in widget_config.LIST_SHORTCUTS:
            sequence = QKeySequence(mapping.get(action, ""), QKeySequence.PortableText)
            if not sequence.isEmpty():
                combos = tuple(
                    plain_symbol(sequence[i].toCombined())
                    for i in range(sequence.count())
                )
                self._nav_keys[combos] = action
        self._clear_nav_pending()

    def _clear_nav_pending(self):
        self._nav_pending = ()
        self._nav_timer.stop()

    def _nav_action(self, key, modifiers) -> str:
        """누른 키의 목록 동작. "" 이면 목록 키가 아니고, NAV_PENDING 이면 두 키 단축키의 첫 키라
        다음 키를 기다린다 (NAV_SEQUENCE_MS 안에). 방향키는 숫자패드 표시를 떼고 비교한다.
        설정 키에 없으면 고정 키(↑↓←→ / Home / End / Delete / Ctrl+X·C·V)를 본다."""
        if key in MODIFIER_KEYS:
            return ""  # Shift+G 의 Shift 만 눌렸을 때 - 기다리던 키를 지우지 않는다
        modifiers = Qt.KeyboardModifiers(modifiers) & ~Qt.KeypadModifier
        try:
            combo = plain_symbol(QKeyCombination(modifiers, Qt.Key(key)).toCombined())
        except ValueError:  # Qt.Key 에 없는 키 코드
            self._clear_nav_pending()
            return ""
        # 기다리던 키에 이어서, 아니면 이 키부터 새로 맞춰 본다
        tries = [(*self._nav_pending, combo), (combo,)] if self._nav_pending else [(combo,)]
        for pressed in tries:
            action = self._nav_keys.get(pressed)
            if action is not None:
                self._clear_nav_pending()
                return action
            if any(
                len(keys) > len(pressed) and keys[: len(pressed)] == pressed
                for keys in self._nav_keys
            ):
                self._nav_pending = pressed
                self._nav_timer.start()
                return NAV_PENDING
        self._clear_nav_pending()
        return FIXED_NAV_KEYS.get(combo, "")

    def handle_nav_key(self, key, modifiers=Qt.NoModifier) -> bool:
        """목록 키보드 이동 / 편집. 처리했으면 True
        위 / 아래(기본·고정 ↑↓): 위 / 아래 행 (선택이 없으면 마지막으로 고른 행, 없으면 보이는 영역 가운데 행부터)
        접기(기본·고정 ←): 펼친 상위면 접고, 아니면 상위 행으로 / 펼치기(기본·고정 →): 접힌 상위면 펴고, 펼쳤으면 첫 하위 행으로
        (검색 / 날짜별 보기 중에는 접힘을 무시하므로 접기 / 펼치기는 이동만 한다)
        맨 위 / 맨 아래(기본 gg / Shift+G, 고정 Home / End): 처음 / 마지막 행
        삭제(기본·고정 Delete): 선택 항목 삭제 (확인 창은 설정에 따름)
        잘라내기 / 복사 / 붙여넣기(기본·고정 Ctrl+X / C / V)
        체크(기본 Space): 선택 항목 완료 / 해제
        단계 올리기 / 내리기(기본 < / >): 선택 항목을 한 단계 위 / 아래 레벨로 (shift_level)
        캘린더 페이지에서는 달력이 받는다 (날 / 달 이동)."""
        if self._calendar():
            pane = self._ensure_calendar_pane()
            pane.setFocus(Qt.OtherFocusReason)
            return pane.handle_key(key, modifiers)
        action = self._nav_action(key, modifiers)
        if not action:
            return False
        # 이후 키도 목록이 받도록 (입력칸 Esc 뒤 / 포커스 위젯이 없을 때 넘어온 경우)
        self.container.setFocus(Qt.OtherFocusReason)
        if action == NAV_PENDING:
            return True
        edits = {
            "todo_delete": self._delete_by_key,
            "todo_cut": self.cut_selected,
            "todo_copy": self.copy_selected,
            "todo_paste": self.paste,
            "todo_check": self.toggle_selected,
            "todo_outdent": lambda: self.shift_level(-1),
            "todo_indent": lambda: self.shift_level(1),
        }
        if action in edits:
            edits[action]()
            return True
        if not self._rows:
            return True
        current = self._current_row()
        if action == "todo_first":
            target = self._rows[0]
        elif action == "todo_last":
            target = self._rows[-1]
        elif current is None:
            target = self._last_row() or self._middle_row()
        elif action in ("todo_up", "todo_down"):
            idx = self._rows.index(current) + (-1 if action == "todo_up" else 1)
            target = self._rows[min(max(idx, 0), len(self._rows) - 1)]
        else:
            target = self._tree_step(current, expand=action == "todo_expand")
        if target is not None:
            self._select_only(target.item["id"])
            self._reveal(target, NAV_SCROLL_MARGIN)
        return True

    def _delete_by_key(self):
        """Delete 키: 선택 항목을 지우고, 지운 첫 행 자리의 행을 골라 이어서 지우거나 움직이게 한다."""
        rows = [row for row in self._rows if row.item["id"] in self._selected]
        if not rows:
            return
        idx = self._rows.index(rows[0])
        if self.delete_selected() and self._rows:
            target = self._rows[min(idx, len(self._rows) - 1)]
            self._select_only(target.item["id"])
            self._reveal(target, NAV_SCROLL_MARGIN)

    def _current_id(self):
        """키보드 이동 / 수정의 기준 항목: 마지막으로 고른 항목 (선택이 없으면 None)"""
        if not self._selected:
            return None
        if self._anchor_id in self._selected:
            return self._anchor_id
        ids = self._selected_ids()
        return ids[0] if ids else None

    def _current_row(self):
        current_id = self._current_id()
        if current_id is None:
            return None
        return next((row for row in self._rows if row.item["id"] == current_id), None)

    def _last_row(self):
        """이 페이지에서 마지막으로 골랐던 행 (선택을 푼 뒤 ↑↓ 의 시작점). 지금 안 보이면 None"""
        last_id = self._last_ids.get(self._page_id)
        return next((row for row in self._rows if row.item["id"] == last_id), None)

    def _middle_row(self):
        """목록에서 지금 보이는 영역의 가운데에 가장 가까운 행"""
        viewport = self.scroll.viewport()
        y = self.container.mapFrom(viewport, QPoint(0, viewport.height() // 2)).y()
        return min(self._rows, key=lambda row: abs(row.geometry().center().y() - y))

    def _tree_step(self, row: "TodoRow", expand: bool):
        """← / →: 접기 / 펴기는 그 자리에서 하고 None, 이동할 때는 옮겨 갈 행.
        미완료 페이지는 계층 없이 보이므로 아무것도 하지 않는다."""
        if self._fixed():
            return None
        item = row.item
        if todo_tree.has_children(self._items, item["id"]):
            # 거르는 중에는 접힘을 무시한다 - 바꿔도 화면이 그대로라 이동만 한다
            if not self._filtering() and bool(item.get("collapsed")) == expand:
                self.toggle_collapse(item["id"])
                return None
            if expand:
                idx = self._rows.index(row) + 1
                below = self._rows[idx] if idx < len(self._rows) else None
                if below is not None and below.item.get("parent_id") == item["id"]:
                    return below
                return None
        if not expand:
            parent_id = item.get("parent_id")
            return next((r for r in self._rows if r.item["id"] == parent_id), None)
        return None

    def edit_current(self, rename_page: bool = False):
        """할 일 수정(고정 F2 / 설정 단축키, 기본 Enter): 지금 행(마지막으로 고른 행)을 그 자리에서 수정한다.
        rename_page: 고른 할 일이 없으면 지금 페이지 이름을 바꾼다 (F2 만 - Enter 로 이름 창이 뜨지 않게).
        구분선은 고치지 않는다. 캘린더 페이지에서는 Enter 만 그날 할 일 추가 입력칸으로 (F2 는 아무것도 안 함)."""
        if self._calendar():
            if not rename_page:
                self._ensure_calendar_pane().agenda.focus_input()
            return
        row = self._current_row()
        if row is None:
            if rename_page:
                self.rename_page()
        elif not row.editing:
            self._reveal(row, NAV_SCROLL_MARGIN)
            row.start_edit()

    def focus_input(self):
        """할 일 추가 단축키 / 우클릭 "추가": 입력칸으로 커서 이동 (선택은 유지 - 하위로 추가)
        미완료 페이지에서는 입력칸이 꺼져 있다."""
        if self._fixed():
            return
        self.input.setFocus(Qt.ShortcutFocusReason)
        self.input.end(False)

    def _on_input_escaped(self):
        """Esc: 입력을 지우고 선택을 푼 뒤 목록으로 포커스를 옮긴다
        (E / C 같은 글자 단축키가 다시 동작하고, 바로 ↑↓ 로 할 일을 고를 수 있게)"""
        self.input.clear()
        self.container.setFocus(Qt.OtherFocusReason)
        self.clear_selection()

    def _on_input_return(self):
        text = self.input.text().strip()
        if text:
            self.add_item(text)
        self.input.clear()
