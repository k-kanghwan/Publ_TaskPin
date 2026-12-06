"""캘린더 그리기 부품 ("멍청한 뷰") - 별도 창(ui/calendar_window)과 TODO 고정 페이지 "캘린더"(CalendarPane)가 함께 쓴다.

- MonthGrid: 월간 6주 칸. full(창)은 칸마다 항목명 줄(시각은 목록 / 툴팁에, Task 는 옅은 막대, 할 일은 태그색 막대)을 들어가는 만큼
  쌓고 넘치면 "+N", compact(페이지)는 점 3개까지. 오늘은 강조색 동그라미, 고른 날은 옅은 강조색.
- WeekView: 7열 x 시간 축. Task 는 시작~종료 블록(겹치면 칸을 나눔), 할 일은 시각에 점 + 제목, 오늘 열에 지금 시각 선.
- DayAgenda: 고른 날의 Task / 할 일 목록 + 그날 할 일 추가 입력칸(`(@` 리마인더 피커 - 고른 날로 시작). 할 일은 체크, 지난 Task 는 눌러서 상세 업무를 펼친다.
- CalendarHost: 위 부품을 묶어 날짜 고르기 / 달·주 넘기기 / 보이기 토글 / 다시 읽기를 맡는 바탕.
  데이터는 읽지 않고 provider(날짜들, 보관 포함) -> [calendar_data.Entry] 로 받는다 (TaskPinApp 이 만든다).
둥근 모양과 글자는 모두 QPainter(Antialiasing)로 그린다 (스타일시트 border-radius 는 배율에서 깨짐).
"""

import calendar
import math
from datetime import date, datetime, timedelta

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from manager import calendar_data as cal
from manager import task_store
from ui import menus, painted, theme
from ui.smooth_scroll import SCROLL_ANIM_MS, SmoothScroll
from ui.task_history import RESULT_TEXT, time_range
from ui.reminder_picker import DEFAULT_TIME, TodoInput
from ui.theme import px

MONTH = "month"
WEEK = "week"
VIEWS = (MONTH, WEEK)
VIEW_LABELS = {MONTH: ("월", "월간 보기"), WEEK: ("주", "주간 보기 - Task를 시간표로 봅니다")}
ALL_PAGES = "전체"
AGENDA_MIN_ROWS = 3  # 페이지: 고른 날 목록이 적어도 보일 줄 수 (최소 높이)

RUNNING_COLOR = "#4caf50"  # 진행 중 Task (위젯 헤더의 Task 점 clock_widget.TASK_DOT_COLOR 와 같은 색)
RESULT_LABELS = {**RESULT_TEXT, task_store.RUNNING: "진행 중"}
FILTER_LABELS = {"task": "Task", "todo": "할 일", "done": "완료", "archived": "보관"}
FILTER_TIPS = {
    "task": "등록한 Task 기록",
    "todo": "날짜(리마인더)가 있는 할 일",
    "done": "완료한 할 일",
    "archived": '"완료 항목 정리"로 보관한 할 일',
}
NO_TITLE = "(업무명 없음)"
EMPTY_DAY = "이 날은 Task · 할 일이 없습니다"

GRID_LINE_ALPHA = 26
SELECTED_ALPHA = 40  # 고른 날 = 강조색 이 알파
HOVER_ALPHA = 12
TODAY_TINT_ALPHA = 14  # 주간 보기 오늘 열
TASK_FILL_ALPHA = 56  # Task 막대 / 블록 배경 = 결과 색 이 알파
BAR_WIDTH = 3
LINE_RADIUS = 3
MAX_DOTS = 3  # compact 칸의 점
DOT_RADIUS = 2.5
HOUR_PX = 40  # 주간 보기 한 시간 높이 (글자 배율을 곱함)
TIME_COL = 40  # 주간 보기 왼쪽 시각 칸
SLOT_MINUTES = 15  # 주간 보기 빈 칸 더블클릭 시각 단위 (Task 등록과 같음)
TOOLTIP_MAX = 8  # compact 칸 툴팁에 보일 항목 수
SNAP_DELAY_MS = 150  # 터치패드로 밀다 멈춘 뒤 가까운 주 줄로 맞추기까지
ELIDE_CACHE_MAX = 4000  # 칸 줄 말줄임 캐시 (넘으면 비움)
LOAD_MARGIN_WEEKS = 6  # 이어지는 월간 보기에서 보이는 주 앞뒤로 더 읽어 둘 주
DROPDOWN_MAX_W = 200  # 드롭다운 글자 최대 폭 (넘으면 말줄임, 글자 배율을 곱함)
DROPDOWN_PAD = 12  # 드롭다운 알약 좌우 여백
DROPDOWN_CHEVRON = 12  # 드롭다운 꺾쇠 칸


def _now() -> datetime:
    return datetime.now().astimezone()


def _today() -> date:
    return _now().date()


# ==================================================
# 색 / 글자
# ==================================================
def entry_color(t: theme.Theme, entry: cal.Entry, tag_color) -> str:
    """막대 / 점 색: Task 는 결과(완료 강조색 / 해제 경고색 / 지남 흐림 / 진행 중 초록), 할 일은 태그색"""
    if entry.kind == cal.TASK:
        return {
            task_store.COMPLETED: t.accent,
            task_store.RELEASED: t.text_warn,
            task_store.RUNNING: RUNNING_COLOR,
        }.get(entry.result, t.text_dim)
    return (tag_color(entry.tag) if entry.tag else None) or t.text_sub


def text_color(t: theme.Theme, entry: cal.Entry) -> str:
    if entry.kind == cal.TODO:
        if entry.archived or entry.done:
            return t.text_dim
        return t.text_warn if entry.overdue else t.text_main
    return t.text_sub if entry.result == task_store.EXPIRED else t.text_main


def _faded(entry: cal.Entry) -> bool:
    """흐리게 + 취소선 (완료 / 보관한 할 일)"""
    return entry.kind == cal.TODO and (entry.done or entry.archived)


def _title(entry: cal.Entry) -> str:
    return entry.title or (NO_TITLE if entry.kind == cal.TASK else "")


def _font(widget: QWidget, base: int, bold=False, strike=False) -> QFont:
    font = QFont(widget.font())
    font.setPixelSize(px(base, theme.current().todo_scale))
    font.setBold(bold)
    font.setStrikeOut(strike)
    return font


def _alpha(color: str, alpha: int) -> QColor:
    c = QColor(color)
    c.setAlpha(alpha)
    return c


def tooltip(entry: cal.Entry) -> str:
    """항목 툴팁 (글자만 - 사용자 입력이 RichText 로 해석되지 않게 앞에 공백 없는 일반 글)"""
    if entry.kind == cal.TASK:
        lines = [
            f"{time_range_of(entry)}  {_title(entry)}",
            f"Task · {RESULT_LABELS.get(entry.result, '')}",
        ]
        if entry.detail:
            lines += ["", entry.detail]
        return "\n".join(lines)
    state = (
        "보관"
        if entry.archived
        else ("완료" if entry.done else ("지남" if entry.overdue else ""))
    )
    head = f"{entry.start:%H:%M}  {entry.title}"
    tail = " · ".join(part for part in (entry.page_name, state) if part)
    return f"{head}\n{tail}" if tail else head


def time_range_of(entry: cal.Entry) -> str:
    return (
        f"{entry.start:%H:%M}–{entry.end:%H:%M}"
        if entry.end
        else f"{entry.start:%H:%M}"
    )


def calendar_style(t: theme.Theme) -> str:
    """창 / 페이지 공통 스타일시트 (둥근 배경은 painted 가 그림 - 여기서는 글자 / 투명 테두리만)"""
    s = t.todo_scale
    return f"""
    QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
    QScrollBar:vertical {{ background: transparent; width: 6px; margin: 0px; }}
    QScrollBar::handle:vertical {{ background: {t.overlay(50)}; border-radius: 3px; min-height: 20px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    QLabel#calTitle {{ color: {t.text_main}; font-size: {px(15, s)}px; font-weight: 600; }}
    QLabel#calDay {{ color: {t.text_main}; font-size: {px(12, s)}px; font-weight: 600; }}
    QLabel#calHint {{ color: {t.text_sub}; font-size: {px(11, s)}px; }}
    QPushButton#chip {{
        background: transparent; border: 1px solid transparent;
        font-size: {px(11, s)}px; padding: 2px 8px;
    }}
    QPushButton#calNav {{
        background: transparent; color: {t.text_main}; border: 1px solid transparent;
        font-size: {px(12, s)}px; padding: 3px 9px;
    }}
    QPushButton#calNav:focus {{ outline: none; }}
    QLineEdit {{
        background: transparent; color: {t.todo_color}; border: 1px solid transparent;
        font-size: {px(12, s)}px; padding: 3px 6px;
        selection-background-color: {t.accent}; selection-color: {t.on_accent};
    }}
"""


def calendar_boxes(t: theme.Theme) -> list:
    """set_boxes 규칙: 이동 버튼 / 보기 버튼(체크 = 강조색) / 입력칸. 칩은 스스로 그린다"""
    nav = painted.button_box(t)
    view = painted.box(
        6,
        t.overlay_color(16),
        t.overlay_color(36),
        hover_bg=t.overlay_color(40),
        down_bg=t.overlay_color(60),
        checked_bg=t.accent_rgba(60),
        checked_border=t.accent,
    )
    return [
        (QPushButton, "calNav", nav),
        (QPushButton, "calView", view),
        (QPushButton, None, None),
        (TodoInput, None, painted.input_box(t, border_alpha=30)),
    ]


# ==================================================
# 보이기 토글 칩
# ==================================================
class FilterChips(QWidget):
    """Task / 할 일 / 완료 / 보관 칩 (설정 calendar_filters - 창과 페이지가 함께 씀)"""

    changed = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self._chips = {}
        for key in cal.FILTER_KEYS:
            chip = painted.Chip(FILTER_LABELS[key], self)
            chip.setToolTip(FILTER_TIPS[key])
            chip.toggled.connect(self._on_toggled)
            self._chips[key] = chip
            layout.addWidget(chip)
        layout.addStretch(1)
        self.set_filters(cal.DEFAULT_FILTERS)

    def set_filters(self, filters: dict):
        filters = cal.clean_filters(filters)
        for key, chip in self._chips.items():
            chip.blockSignals(True)
            chip.setChecked(filters[key])
            chip.blockSignals(False)

    def filters(self) -> dict:
        return {key: chip.isChecked() for key, chip in self._chips.items()}

    def _on_toggled(self, _checked):
        self.changed.emit(self.filters())


# ==================================================
# 월간 보기
# ==================================================
class MonthGrid(QWidget):
    """월간 보기. 주 줄을 기준 주(_origin)부터 맨 윗줄까지의 주 수 _pos(소수)로 놓고 6줄 높이만큼 보여준다.

    continuous(창 / 페이지): 휠 한 칸에 한 주씩 미끄러져 이전 달과 다음 달이 이어진다 (SCROLL_ANIM_MS, 이어 굴리면
    목표가 쌓임, 멈추면 줄 경계). 터치패드는 바로 따라가고 멈추면 가까운 줄로. 보이는 달(shown_month)은
    가운데 줄의 달이고, 그 달이 아닌 날은 흐리게, 매달 1일 칸에는 달 이름을 붙인다 (compact 는 숫자 자리에 "M/1").
    continuous 가 아니면 늘 그달 첫 주에 맞춰 두고 휠은 step_requested(달 넘김)다.
    compact(페이지): 좁은 폭이라 칸에 항목명 대신 점, 높이는 필요한 만큼만(Fixed)."""

    day_clicked = Signal(object)  # date
    day_double_clicked = Signal(object)
    entry_clicked = Signal(object)  # Entry (full 만)
    entry_double_clicked = Signal(object)
    step_requested = Signal(int)  # compact 휠: 앞(-1) / 뒤(+1) 달
    moved = Signal()  # 보이는 자리가 바뀜 (continuous - 제목 / 읽어 둔 범위 확인)

    def __init__(self, compact: bool, tag_color, continuous: bool = False, parent=None):
        super().__init__(parent)
        self._compact = compact
        self._continuous = continuous
        self._tag_color = tag_color
        today = _today()
        self._origin = today
        self._pos = float(cal.week_index(today, date(today.year, today.month, 1)))
        self._target = self._pos  # 미끄러질 곳 (멈춰 있으면 _pos 와 같음)
        self._by_day = {}
        self._selected = today
        self._today = today
        self._hover = None
        self._hits = []  # [(QRectF, Entry)] - 마지막으로 그린 줄
        self._wheel = 0
        self._elided = {}  # (글자, 폭, 글꼴) -> 말줄임 결과 (미끄러지는 동안 같은 줄을 다시 재지 않게)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(SCROLL_ANIM_MS)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._set_pos)
        self._snap = QTimer(self)  # 터치패드로 밀다 멈추면 가까운 줄로
        self._snap.setSingleShot(True)
        self._snap.setInterval(SNAP_DELAY_MS)
        self._snap.timeout.connect(lambda: self._scroll_to(round(self._pos), True))
        self.setMouseTracking(True)
        self.setAttribute(Qt.WA_Hover, True)
        self.setFocusPolicy(Qt.NoFocus)
        # compact(페이지)는 필요한 높이만 받고 남는 높이는 아래 목록에 준다
        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed if compact else QSizePolicy.Expanding,
        )

    # ---- 값 ----
    def set_data(self, by_day: dict, selected: date, today: date):
        self._by_day = by_day
        self._selected = selected
        self._today = today
        self.update()

    def continuous(self) -> bool:
        return self._continuous

    def shown_month(self) -> tuple:
        """지금 보이는 달 (연, 월) - 가운데 줄의 달"""
        return cal.month_at(self._origin, self._pos)

    def target_month(self) -> tuple:
        """미끄러지는 중이면 도착할 곳의 달 (‹ › 를 이어 누를 때 기준)"""
        return cal.month_at(self._origin, self._target)

    def span_days(self) -> tuple:
        """지금 자리와 미끄러질 곳에서 보일 수 있는 첫날 / 끝날 (읽어 둘 범위)"""
        top = math.floor(min(self._pos, self._target))
        bottom = math.floor(max(self._pos, self._target)) + cal.VISIBLE_WEEKS
        return cal.week_of(self._origin, top), cal.week_of(
            self._origin, bottom
        ) + timedelta(days=6)

    def show_month(self, year: int, month: int, animate: bool = False):
        """그 달 1일이 든 주를 맨 윗줄로 (continuous 면 미끄러지게)"""
        self._scroll_to(cal.week_index(self._origin, date(year, month, 1)), animate)

    def ensure_visible(self, day: date, animate: bool = True):
        """day 가 든 줄이 6줄 안에 다 보이게 (이미 보이면 그대로)"""
        row = cal.week_index(self._origin, day)
        top = self._target
        if row < top:
            self._scroll_to(row, animate)
        elif row > top + cal.VISIBLE_WEEKS - 1:
            self._scroll_to(row - cal.VISIBLE_WEEKS + 1, animate)

    def _scroll_to(self, value: float, animate: bool):
        self._snap.stop()
        self._target = float(value)
        self._anim.stop()
        if (
            animate
            and self._continuous
            and self.isVisible()
            and self._target != self._pos
        ):
            self._anim.setStartValue(self._pos)
            self._anim.setEndValue(self._target)
            self._anim.start()
        else:
            self._set_pos(self._target)

    def _set_pos(self, value):
        value = float(value)
        if value == self._pos:
            return
        self._pos = value
        self.update()
        self.moved.emit()

    def sizeHint(self) -> QSize:
        return self.minimumSizeHint() if self._compact else QSize(620, 460)

    def minimumSizeHint(self) -> QSize:
        if not self._compact:
            return QSize(420, 300)
        # compact: 칸마다 날짜 숫자 + 그 아래 점 한 줄이 들어갈 높이 (모자라면 점이 숫자를 덮는다)
        number = QFontMetrics(_font(self, 11)).height() + 2
        return QSize(190, self._header_h() + 6 * (number + 3 + DOT_RADIUS * 2 + 5))

    # ---- 배치 ----
    def _header_h(self) -> int:
        return QFontMetrics(_font(self, 11)).height() + 6

    def _row_h(self) -> float:
        return max(1.0, (self.height() - self._header_h()) / cal.VISIBLE_WEEKS)

    def _row_top(self, index: int) -> float:
        return self._header_h() + (index - self._pos) * self._row_h()

    def _day_at(self, pos):
        top = self._header_h()
        if pos.y() < top or self.width() <= 0:
            return None
        col = min(6, max(0, int(pos.x() / (self.width() / 7))))
        index = math.floor(self._pos + (pos.y() - top) / self._row_h())
        return cal.week_of(self._origin, index) + timedelta(days=col)

    def _entry_at(self, pos):
        return next((entry for rect, entry in self._hits if rect.contains(pos)), None)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._elided.clear()

    # ---- 그리기 ----
    def paintEvent(self, event):
        t = theme.current()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        self._hits = []
        head = self._header_h()
        w = self.width() / 7
        row_h = self._row_h()
        shown = self.shown_month()

        painter.setFont(_font(self, 11))
        for i, name in enumerate(cal.header_names()):
            sunday = (cal.WEEK_START + i) % 7 == 6
            painter.setPen(QColor(t.text_warn if sunday else t.text_sub))
            painter.drawText(QRectF(i * w, 0, w, head), Qt.AlignCenter, name)

        # 줄은 머리줄 아래로 잘라 그린다 (미끄러지는 동안 윗줄이 머리줄을 덮지 않게)
        painter.save()
        painter.setClipRect(QRectF(0, head, self.width(), self.height() - head))
        first = math.floor(self._pos)
        line = QPen(t.overlay_color(GRID_LINE_ALPHA), 1)
        for index in range(first, first + cal.VISIBLE_WEEKS + 1):
            top = self._row_top(index)
            if top >= self.height():
                break
            painter.setPen(line)
            y = round(top) + 0.5
            painter.drawLine(QPointF(0, y), QPointF(self.width(), y))
            week = cal.week_of(self._origin, index)
            for col in range(7):
                day = week + timedelta(days=col)
                rect = QRectF(col * w, top, w, row_h)
                self._paint_cell(painter, t, rect, day, (day.year, day.month) == shown)
        if not self._compact:
            painter.setPen(line)
            for col in range(1, 7):
                x = round(col * w) + 0.5
                painter.drawLine(QPointF(x, head), QPointF(x, self.height()))
        painter.restore()

    def _paint_cell(self, painter, t, rect: QRectF, day: date, in_month: bool):
        inner = rect.adjusted(2, 2, -2, -2)
        if day == self._selected:
            painter.setPen(Qt.NoPen)
            painter.setBrush(_alpha(t.accent, SELECTED_ALPHA))
            painter.drawRoundedRect(inner, 5, 5)
        elif day == self._hover:
            painter.setPen(Qt.NoPen)
            painter.setBrush(t.overlay_color(HOVER_ALPHA))
            painter.drawRoundedRect(inner, 5, 5)

        number_font = _font(
            self, 12 if not self._compact else 11, bold=day == self._today
        )
        metrics = QFontMetrics(number_font)
        size = metrics.height() + 2
        if self._compact:
            number = QRectF(rect.center().x() - size / 2, rect.top() + 3, size, size)
        else:
            number = QRectF(rect.left() + 4, rect.top() + 3, size, size)
        sunday = day.weekday() == 6
        label = str(day.day)
        text_rect = number
        if day == self._today:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(t.accent))
            painter.drawEllipse(number)
            color = QColor(t.on_accent)
        elif self._compact and self._continuous and day.day == 1:
            # 이어지는 compact: 달 이름을 붙일 자리가 없으므로 숫자 자리에 "M/1" (달 경계가 보이게)
            label = f"{day.month}/1"
            text_rect = QRectF(rect.left(), number.top(), rect.width(), number.height())
            color = QColor(t.accent)
            number_font.setBold(True)
            if not in_month:
                color.setAlpha(140)
        else:
            color = QColor(t.text_warn if sunday else t.text_main)
            if not in_month:
                color.setAlpha(90)
        painter.setPen(color)
        painter.setFont(number_font)
        painter.drawText(text_rect, Qt.AlignCenter, label)
        if day.day == 1 and not self._compact:
            # 달이 바뀌는 칸: 숫자 옆에 달 이름 (이어지는 스크롤에서 경계가 보이게)
            label = QColor(t.accent if in_month else t.text_sub)
            painter.setPen(label)
            painter.setFont(_font(self, 11, bold=True))
            painter.drawText(
                QRectF(number.right() + 3, number.top(), rect.width(), number.height()),
                Qt.AlignLeft | Qt.AlignVCenter,
                f"{day.month}월",
            )

        entries = self._by_day.get(day, [])
        if not entries:
            return
        if self._compact:
            self._paint_dots(painter, t, rect, number, entries)
        else:
            self._paint_lines(painter, t, rect, number, entries, in_month)

    def _paint_dots(self, painter, t, rect, number, entries):
        shown = entries[:MAX_DOTS]
        gap = DOT_RADIUS * 2 + 3
        width = gap * len(shown) - 3 + (gap if len(entries) > MAX_DOTS else 0)
        x = rect.center().x() - width / 2 + DOT_RADIUS
        y = (
            number.bottom() + DOT_RADIUS + 2
        )  # 숫자 바로 아래 (칸 높이는 minimumSizeHint 가 보장)
        painter.setPen(Qt.NoPen)
        for entry in shown:
            color = QColor(entry_color(t, entry, self._tag_color))
            if _faded(entry):
                color.setAlpha(100)
            painter.setBrush(color)
            painter.drawEllipse(QPointF(x, y), DOT_RADIUS, DOT_RADIUS)
            x += gap
        if len(entries) > MAX_DOTS:  # 더 있음: 작은 +
            painter.setPen(QPen(QColor(t.text_sub), 1.2))
            r = DOT_RADIUS
            painter.drawLine(QPointF(x - r, y), QPointF(x + r, y))
            painter.drawLine(QPointF(x, y - r), QPointF(x, y + r))

    def _paint_lines(self, painter, t, rect, number, entries, in_month):
        font = _font(self, 11)
        line_h = QFontMetrics(font).height() + 3
        top = number.bottom() + 3
        avail = int((rect.bottom() - 3 - top) // line_h)
        if avail <= 0:
            return
        shown = entries if len(entries) <= avail else entries[: max(0, avail - 1)]
        y = top
        for entry in shown:
            line = QRectF(rect.left() + 3, y, rect.width() - 6, line_h - 1)
            self._paint_line(painter, t, line, entry, in_month)
            self._hits.append((line, entry))
            y += line_h
        if len(shown) < len(entries):
            painter.setPen(QColor(t.text_sub))
            painter.setFont(font)
            painter.drawText(
                QRectF(rect.left() + 6, y, rect.width() - 9, line_h - 1),
                Qt.AlignLeft | Qt.AlignVCenter,
                f"+{len(entries) - len(shown)}",
            )

    def _elide(self, font: QFont, text: str, width: float) -> str:
        key = (text, round(width), font.key())
        result = self._elided.get(key)
        if result is None:
            if len(self._elided) > ELIDE_CACHE_MAX:
                self._elided.clear()
            result = self._elided[key] = painted.elide_emoji_text(font, text, width)
        return result

    def _paint_line(self, painter, t, line: QRectF, entry, in_month):
        color = entry_color(t, entry, self._tag_color)
        painter.setPen(Qt.NoPen)
        if entry.kind == cal.TASK:
            painter.setBrush(_alpha(color, TASK_FILL_ALPHA if in_month else 28))
            painter.drawRoundedRect(line, LINE_RADIUS, LINE_RADIUS)
        bar = QColor(color)
        if _faded(entry) or not in_month:
            bar.setAlpha(110)
        painter.setBrush(bar)
        painter.drawRoundedRect(
            QRectF(line.left(), line.top() + 1, BAR_WIDTH, line.height() - 2), 1.5, 1.5
        )
        font = _font(
            self, 11, bold=entry.important and not _faded(entry), strike=_faded(entry)
        )
        pen = QColor(text_color(t, entry))
        if not in_month:
            pen.setAlpha(120)
        painter.setPen(pen)
        text = _title(entry)  # 시각은 오른쪽 목록 / 툴팁에 (칸에는 항목명만)
        area = line.adjusted(BAR_WIDTH + 4, 0, -2, 0)
        painted.draw_emoji_text(
            painter, area, self._elide(font, text, area.width()), font
        )

    # ---- 마우스 ----
    def mouseMoveEvent(self, event):
        pos = event.position()
        day = self._day_at(pos)
        if day != self._hover:
            self._hover = day
            self.update()
        self.setCursor(Qt.PointingHandCursor if self._entry_at(pos) else Qt.ArrowCursor)
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hover = None
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return super().mousePressEvent(event)
        pos = event.position()
        day = self._day_at(pos)
        if day is not None:
            self.day_clicked.emit(day)
        entry = self._entry_at(pos)
        if entry is not None:
            self.entry_clicked.emit(entry)

    def mouseDoubleClickEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        pos = event.position()
        entry = self._entry_at(pos)
        if entry is not None:
            self.entry_double_clicked.emit(entry)
            return
        day = self._day_at(pos)
        if day is not None:
            self.day_double_clicked.emit(day)

    def wheelEvent(self, event):
        event.accept()
        if not self._continuous:
            self._wheel += event.angleDelta().y()
            while abs(self._wheel) >= 120:
                step = -1 if self._wheel > 0 else 1
                self._wheel += 120 * step
                self.step_requested.emit(step)
            return
        pixel = event.pixelDelta().y()
        if pixel:  # 터치패드: 바로 따라가고, 멈추면 가까운 줄로
            self._anim.stop()
            self._target = self._pos - pixel / self._row_h()
            self._set_pos(self._target)
            self._snap.start()
            return
        self._wheel += event.angleDelta().y()
        steps = int(
            self._wheel / 120
        )  # 0 쪽으로 자름 - 고해상도 휠의 작은 값은 모았다가
        if steps:
            self._wheel -= steps * 120
            self._scroll_to(round(self._target) - steps, True)

    def event(self, event):
        if event.type() == QEvent.ToolTip:
            pos = QPointF(event.pos())
            entry = self._entry_at(pos)
            if entry is not None:
                QToolTip.showText(event.globalPos(), tooltip(entry), self)
            elif self._compact and (day := self._day_at(pos)) in self._by_day:
                entries = self._by_day[day]
                lines = [f"{e.start:%H:%M} {_title(e)}" for e in entries[:TOOLTIP_MAX]]
                if len(entries) > TOOLTIP_MAX:
                    lines.append(f"… +{len(entries) - TOOLTIP_MAX}")
                QToolTip.showText(event.globalPos(), "\n".join(lines), self)
            else:
                QToolTip.hideText()
                event.ignore()
            return True
        return super().event(event)


# ==================================================
# 주간 보기
# ==================================================
class _WeekHead(QWidget):
    """주간 보기 머리줄: 요일 + 날짜 (누르면 그날을 고름)"""

    day_clicked = Signal(object)

    def __init__(self, view: "WeekView"):
        super().__init__(view)
        self._view = view
        self.setFocusPolicy(Qt.NoFocus)

    def sizeHint(self) -> QSize:
        return QSize(400, QFontMetrics(_font(self, 12)).height() * 2 + 10)

    def paintEvent(self, event):
        t = theme.current()
        view = self._view
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        gutter = view.gutter()
        w = view.column_width()
        small, big = _font(self, 10), _font(self, 13, bold=True)
        half = self.height() / 2
        for i, day in enumerate(view.days()):
            x = gutter + i * w
            rect = QRectF(x + 2, 2, w - 4, self.height() - 4)
            if day == view.selected():
                painter.setPen(Qt.NoPen)
                painter.setBrush(_alpha(t.accent, SELECTED_ALPHA))
                painter.drawRoundedRect(rect, 5, 5)
            sunday = day.weekday() == 6
            painter.setPen(QColor(t.text_warn if sunday else t.text_sub))
            painter.setFont(small)
            painter.drawText(
                QRectF(x, 2, w, half - 2), Qt.AlignCenter, cal.weekday_name(day)
            )
            number = QRectF(x, half, w, half - 3)
            if day == view.today():
                size = QFontMetrics(big).height() + 2
                circle = QRectF(
                    number.center().x() - size / 2,
                    number.center().y() - size / 2,
                    size,
                    size,
                )
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(t.accent))
                painter.drawEllipse(circle)
                painter.setPen(QColor(t.on_accent))
            else:
                painter.setPen(QColor(t.text_warn if sunday else t.text_main))
            painter.setFont(big)
            painter.drawText(number, Qt.AlignCenter, str(day.day))
        painter.setPen(QPen(t.overlay_color(GRID_LINE_ALPHA), 1))
        painter.drawLine(
            QPointF(0, self.height() - 0.5), QPointF(self.width(), self.height() - 0.5)
        )

    def mousePressEvent(self, event):
        day = self._view.day_at_x(event.position().x())
        if event.button() == Qt.LeftButton and day is not None:
            self.day_clicked.emit(day)


class _WeekBody(QWidget):
    """주간 보기 시간 축 (스크롤 영역 안)"""

    def __init__(self, view: "WeekView"):
        super().__init__()
        self._view = view
        self._hits = []  # [(QRectF, Entry)]
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.NoFocus)

    def hour_px(self) -> int:
        return px(HOUR_PX, theme.current().todo_scale)

    def y_of(self, minutes: int) -> float:
        lo, _hi = self._view.hours()
        return 6 + (minutes - lo * 60) * self.hour_px() / 60

    def update_height(self):
        lo, hi = self._view.hours()
        self.setFixedHeight(round((hi - lo) * self.hour_px()) + 12)

    def paintEvent(self, event):
        t = theme.current()
        view = self._view
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        self._hits = []
        gutter, w = view.gutter(), view.column_width()
        lo, hi = view.hours()
        days = view.days()

        for i, day in enumerate(days):  # 오늘 / 고른 날 열
            x = gutter + i * w
            if day == view.selected():
                painter.fillRect(
                    QRectF(x, 0, w, self.height()),
                    _alpha(t.accent, TODAY_TINT_ALPHA + 8),
                )
            elif day == view.today():
                painter.fillRect(
                    QRectF(x, 0, w, self.height()), t.overlay_color(TODAY_TINT_ALPHA)
                )

        small = _font(self, 10)
        painter.setFont(small)
        for hour in range(lo, hi + 1):
            y = round(self.y_of(hour * 60)) + 0.5
            painter.setPen(QPen(t.overlay_color(GRID_LINE_ALPHA), 1))
            painter.drawLine(QPointF(gutter, y), QPointF(self.width(), y))
            if hour < hi:
                half = round(self.y_of(hour * 60 + 30)) + 0.5
                painter.setPen(
                    QPen(t.overlay_color(GRID_LINE_ALPHA // 2), 1, Qt.DotLine)
                )
                painter.drawLine(QPointF(gutter, half), QPointF(self.width(), half))
            painter.setPen(QColor(t.text_sub))
            painter.drawText(
                QRectF(0, y - 8, gutter - 6, 16),
                Qt.AlignRight | Qt.AlignVCenter,
                f"{hour:02d}",
            )
        painter.setPen(QPen(t.overlay_color(GRID_LINE_ALPHA), 1))
        for i in range(8):
            x = round(gutter + i * w) + 0.5
            painter.drawLine(QPointF(x, 0), QPointF(x, self.height()))

        for block in view.blocks():
            self._paint_block(painter, t, block, gutter, w)
        for entry in view.todos():
            self._paint_todo(painter, t, entry, gutter, w, days)

        now = _now()
        if now.date() in days and lo * 60 <= now.hour * 60 + now.minute <= hi * 60:
            x = gutter + days.index(now.date()) * w
            y = self.y_of(now.hour * 60 + now.minute)
            painter.setPen(QPen(QColor(t.accent), 1.5))
            painter.drawLine(QPointF(x, y), QPointF(x + w, y))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(t.accent))
            painter.drawEllipse(QPointF(x + 1, y), 3.5, 3.5)

    def _paint_block(self, painter, t, block, gutter, w):
        entry = block.entry
        sub = w / block.cols
        x = gutter + block.day_index * w + block.col * sub + 2
        top = self.y_of(block.start_min) + 1
        bottom = self.y_of(block.end_min) - 1
        rect = QRectF(x, top, sub - 4, max(8.0, bottom - top))
        color = entry_color(t, entry, self._view.tag_color)
        painter.setPen(Qt.NoPen)
        painter.setBrush(_alpha(color, TASK_FILL_ALPHA + 14))
        painter.drawRoundedRect(rect, 4, 4)
        painter.setBrush(QColor(color))
        painter.drawRoundedRect(
            QRectF(rect.left(), rect.top(), BAR_WIDTH, rect.height()), 1.5, 1.5
        )
        self._hits.append((rect, entry))
        font = _font(self, 11, bold=True)
        metrics = QFontMetrics(font)
        area = rect.adjusted(BAR_WIDTH + 4, 2, -3, -2)
        if area.height() < metrics.height() - 2 or area.width() < 12:
            return
        painter.save()
        painter.setClipRect(rect)
        painter.setPen(QColor(text_color(t, entry)))
        line = QRectF(area.left(), area.top(), area.width(), metrics.height())
        painted.draw_emoji_text(
            painter,
            line,
            painted.elide_emoji_text(font, _title(entry), area.width()),
            font,
        )
        small = _font(self, 10)
        if area.height() >= metrics.height() * 2:
            painter.setPen(QColor(t.text_sub))
            painter.setFont(small)
            painter.drawText(
                QRectF(area.left(), line.bottom(), area.width(), metrics.height()),
                Qt.AlignLeft | Qt.AlignVCenter,
                f"{time_range_of(entry)} · {RESULT_LABELS.get(entry.result, '')}",
            )
        painter.restore()

    def _paint_todo(self, painter, t, entry, gutter, w, days):
        index = days.index(entry.day)
        font = _font(self, 10, strike=_faded(entry))
        h = QFontMetrics(font).height() + 2
        y = self.y_of(entry.start.hour * 60 + entry.start.minute)
        rect = QRectF(gutter + index * w + 3, y - h / 2, w - 6, h)
        painter.setPen(Qt.NoPen)
        painter.setBrush(_alpha(theme.current().dialog_bg, 200))
        painter.drawRoundedRect(rect, h / 2, h / 2)
        color = QColor(entry_color(t, entry, self._view.tag_color))
        if _faded(entry):
            color.setAlpha(110)
        painter.setBrush(color)
        painter.drawEllipse(
            QPointF(rect.left() + 6, rect.center().y()),
            DOT_RADIUS + 0.5,
            DOT_RADIUS + 0.5,
        )
        painter.setPen(QColor(text_color(t, entry)))
        area = rect.adjusted(12, 0, -4, 0)
        painted.draw_emoji_text(
            painter,
            area,
            painted.elide_emoji_text(font, entry.title, area.width()),
            font,
        )
        self._hits.append((rect, entry))

    def entry_at(self, pos):
        # 나중에 그린 것(할 일)이 위에 있다
        return next(
            (entry for rect, entry in reversed(self._hits) if rect.contains(pos)), None
        )

    def moment_at(self, pos):
        """pos 의 날짜 / 시각 (SLOT_MINUTES 단위로 내림). 시각 칸 밖이면 None"""
        day = self._view.day_at_x(pos.x())
        if day is None:
            return None
        lo, hi = self._view.hours()
        minutes = lo * 60 + (pos.y() - 6) * 60 / self.hour_px()
        minutes = max(lo * 60, min(hi * 60 - SLOT_MINUTES, int(minutes)))
        minutes -= minutes % SLOT_MINUTES
        return datetime.combine(day, datetime.min.time()) + timedelta(minutes=minutes)

    def mouseMoveEvent(self, event):
        hit = self.entry_at(event.position())
        self.setCursor(Qt.PointingHandCursor if hit else Qt.ArrowCursor)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        pos = event.position()
        day = self._view.day_at_x(pos.x())
        if day is not None:
            self._view.day_clicked.emit(day)
        entry = self.entry_at(pos)
        if entry is not None:
            self._view.entry_clicked.emit(entry)

    def mouseDoubleClickEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        pos = event.position()
        entry = self.entry_at(pos)
        if entry is not None:
            self._view.entry_double_clicked.emit(entry)
            return
        moment = self.moment_at(pos)
        if moment is not None:
            self._view.slot_double_clicked.emit(moment)

    def event(self, event):
        if event.type() == QEvent.ToolTip:
            entry = self.entry_at(QPointF(event.pos()))
            if entry is not None:
                QToolTip.showText(event.globalPos(), tooltip(entry), self)
            else:
                QToolTip.hideText()
                event.ignore()
            return True
        return super().event(event)


class WeekView(QWidget):
    """주간 보기 (창 / 페이지): 머리줄 + 시간 축 스크롤"""

    day_clicked = Signal(object)
    entry_clicked = Signal(object)
    entry_double_clicked = Signal(object)
    slot_double_clicked = Signal(object)  # datetime (15분 단위)
    step_requested = Signal(int)

    def __init__(self, tag_color, parent=None):
        super().__init__(parent)
        self.tag_color = tag_color
        self._days = cal.week_days(_today())
        self._selected = self._today = _today()
        self._hours = cal.WEEK_HOURS
        self._blocks = []
        self._todos = []
        self._scrolled = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.head = _WeekHead(self)
        self.head.day_clicked.connect(self.day_clicked)
        layout.addWidget(self.head)
        self.body = _WeekBody(self)
        self.scroll = QScrollArea()
        self.scroll.setWidget(self.body)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setFocusPolicy(Qt.NoFocus)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarAlwaysOn
        )  # 머리줄과 열 폭을 맞춘다
        self._smooth = SmoothScroll(self.scroll)
        layout.addWidget(self.scroll, 1)

    def set_state(self, days, entries, selected, today):
        self._days = days
        self._selected = selected
        self._today = today
        self._hours, self._blocks = cal.week_blocks(entries, days)
        self._todos = [e for e in entries if e.kind == cal.TODO and e.day in days]
        self.body.update_height()
        self.head.update()
        self.body.update()
        if not self._scrolled and self.isVisible():
            self.scroll_to_now()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._scrolled:
            self.scroll_to_now()

    def scroll_to_now(self):
        """처음 보일 때: 지금 시각(오늘이 이 주가 아니면 08시)이 위에서 1/3쯤 오게"""
        self._scrolled = True
        now = _now()
        minutes = now.hour * 60 + now.minute if now.date() in self._days else 8 * 60
        y = self.body.y_of(minutes) - self.scroll.viewport().height() / 3
        self._smooth.stop()
        self.scroll.verticalScrollBar().setValue(max(0, round(y)))

    # ---- 배치 (머리줄 / 본문이 함께 씀) ----
    def days(self):
        return self._days

    def selected(self):
        return self._selected

    def today(self):
        return self._today

    def hours(self):
        return self._hours

    def blocks(self):
        return self._blocks

    def todos(self):
        return self._todos

    def gutter(self) -> int:
        return px(TIME_COL, theme.current().todo_scale)

    def column_width(self) -> float:
        return max(1.0, (self.body.width() - self.gutter()) / 7)

    def day_at_x(self, x: float):
        gutter = self.gutter()
        if x < gutter:
            return None
        index = int((x - gutter) / self.column_width())
        return self._days[index] if 0 <= index < 7 else None

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.head.setContentsMargins(0, 0, self.scroll.verticalScrollBar().width(), 0)
        self.head.update()

    def wheelEvent(self, event):
        event.ignore()  # 시간 축 스크롤은 본문이 받는다


# ==================================================
# 고른 날 목록
# ==================================================
class _AddEdit(TodoInput):
    """그날 할 일 추가 입력칸: 위젯 입력칸처럼 `(@` 리마인더 피커와 스니펫.
    Esc 는 비우고, 비어 있으면 빠져나간다 (escaped)"""

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            if self.text():
                self.clear()
            else:
                self.escaped.emit()
            return
        super().keyPressEvent(event)


class _AgendaList(QWidget):
    """고른 날의 항목 줄 (직접 그림). 할 일: 태그 막대 / 체크 / 시각 / 본문 / 페이지, Task: 시각 범위 / 업무명 / 결과
    (지난 Task 는 눌러서 상세 업무를 펼친다)"""

    def __init__(self, agenda: "DayAgenda"):
        super().__init__()
        self._agenda = agenda
        self._entries = []
        self._expanded = set()  # 상세를 펼친 Task id
        self._current = None  # 고른 줄의 (kind, id)
        self._hover = None
        self._rows = []  # [(QRectF 줄, QRectF 체크박스 | None, Entry)]
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.NoFocus)

    def set_entries(self, entries):
        alive = {e.id for e in entries if e.kind == cal.TASK}
        self._expanded &= alive
        if self._current and not any((e.kind, e.id) == self._current for e in entries):
            self._current = None
        self._entries = entries
        self._layout()

    def reveal(self, entry):
        self._current = (entry.kind, entry.id)
        if entry.kind == cal.TASK and entry.result != task_store.RUNNING:
            self._expanded.add(entry.id)
        self._layout()
        for rect, _box, row_entry in self._rows:
            if (row_entry.kind, row_entry.id) == self._current:
                self._agenda.ensure_visible(rect)

    def _row_h(self) -> int:
        return QFontMetrics(_font(self, 12)).height() + 10

    def row_height(self) -> int:
        return self._row_h()

    def _detail_lines(self, entry) -> list:
        if entry.kind != cal.TASK or entry.id not in self._expanded:
            return []
        return entry.detail.splitlines() or ["(상세 업무 없음)"]

    def _layout(self):
        row_h = self._row_h()
        detail_h = QFontMetrics(_font(self, 11)).height() + 2
        y, rows = 0, []
        box_px = px(painted.CHECK_BOX_PX, theme.current().todo_scale)
        for entry in self._entries:
            h = (
                row_h
                + len(self._detail_lines(entry)) * detail_h
                + (4 if self._detail_lines(entry) else 0)
            )
            rect = QRectF(0, y, self.width(), h)
            box = None
            if entry.kind == cal.TODO and not entry.archived:
                box = QRectF(10, y + (row_h - box_px) / 2, box_px, box_px)
            rows.append((rect, box, entry))
            y += h + 2
        self._rows = rows
        self.setMinimumHeight(max(row_h, round(y)))
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._layout()

    def paintEvent(self, event):
        t = theme.current()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        if not self._rows:
            painter.setPen(QColor(t.text_sub))
            painter.setFont(_font(self, 11))
            painter.drawText(
                QRectF(self.rect()).adjusted(8, 0, 0, 0),
                Qt.AlignLeft | Qt.AlignTop,
                EMPTY_DAY,
            )
            return
        row_h = self._row_h()
        for rect, box, entry in self._rows:
            key = (entry.kind, entry.id)
            if key == self._current:
                painter.setPen(Qt.NoPen)
                painter.setBrush(_alpha(t.accent, SELECTED_ALPHA))
                painter.drawRoundedRect(rect, 5, 5)
            elif key == self._hover:
                painter.setPen(Qt.NoPen)
                painter.setBrush(t.overlay_color(16))
                painter.drawRoundedRect(rect, 5, 5)
            if entry.kind == cal.TODO:
                self._paint_todo(painter, t, rect, box, entry, row_h)
            else:
                self._paint_task(painter, t, rect, entry, row_h)

    def _paint_bar(self, painter, color: QColor, rect: QRectF, row_h):
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(
            QRectF(rect.left() + 3, rect.top() + 5, BAR_WIDTH, row_h - 10), 1.5, 1.5
        )

    def _paint_todo(self, painter, t, rect, box, entry, row_h):
        if entry.tag:
            color = self._agenda.tag_color(entry.tag)
            if color:
                self._paint_bar(painter, QColor(color), rect, row_h)
        line = QRectF(rect.left(), rect.top(), rect.width(), row_h)
        x = 10
        if box is not None:
            n = box.width()
            radius = max(2.0, n / 4.5)
            if entry.done:
                painter.setPen(QPen(QColor(t.accent), 1))
                painter.setBrush(QColor(t.accent))
                painter.drawRoundedRect(
                    box.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius
                )
                pen = QPen(QColor(t.on_accent), max(1.4, n / 9))
                pen.setCapStyle(Qt.RoundCap)
                painter.setPen(pen)
                o = box.topLeft()
                painter.drawPolyline(
                    [
                        o + QPointF(n * 0.26, n * 0.52),
                        o + QPointF(n * 0.43, n * 0.69),
                        o + QPointF(n * 0.75, n * 0.33),
                    ]
                )
            else:
                painter.setPen(QPen(t.overlay_color(130), 1))
                painter.setBrush(Qt.NoBrush)
                painter.drawRoundedRect(
                    box.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius
                )
            x = box.right() + 8
        else:  # 보관: 체크박스 자리에 작은 글자
            painter.setPen(QColor(t.text_dim))
            painter.setFont(_font(self, 10))
            painter.drawText(QRectF(6, line.top(), 34, row_h), Qt.AlignCenter, "보관")
            x = 42
        small = _font(self, 11)
        metrics = QFontMetrics(small)
        time_w = metrics.horizontalAdvance("00:00") + 8
        painter.setPen(QColor(t.text_warn if entry.overdue else t.text_sub))
        painter.setFont(small)
        painter.drawText(
            QRectF(x, line.top(), time_w, row_h),
            Qt.AlignLeft | Qt.AlignVCenter,
            f"{entry.start:%H:%M}",
        )
        x += time_w
        page = f"· {entry.page_name}" if entry.page_name else ""
        page_w = (
            min(metrics.horizontalAdvance(page) + 6, (line.width() - x) * 0.4)
            if page
            else 0
        )
        font = _font(
            self, 12, bold=entry.important and not _faded(entry), strike=_faded(entry)
        )
        painter.setPen(QColor(text_color(t, entry)))
        area = QRectF(x, line.top(), line.width() - x - page_w - 6, row_h)
        painted.draw_emoji_text(
            painter,
            area,
            painted.elide_emoji_text(font, entry.title, area.width()),
            font,
        )
        if page:
            painter.setPen(QColor(t.text_dim))
            painter.setFont(small)
            painter.drawText(
                QRectF(line.right() - page_w - 6, line.top(), page_w, row_h),
                Qt.AlignRight | Qt.AlignVCenter,
                metrics.elidedText(page, Qt.ElideRight, round(page_w)),
            )

    def _paint_task(self, painter, t, rect, entry, row_h):
        color = entry_color(t, entry, self._agenda.tag_color)
        self._paint_bar(painter, QColor(color), rect, row_h)
        line = QRectF(rect.left(), rect.top(), rect.width(), row_h)
        small = _font(self, 11)
        metrics = QFontMetrics(small)
        x = 10
        range_w = metrics.horizontalAdvance("00:00–00:00") + 8
        painter.setPen(QColor(t.text_sub))
        painter.setFont(small)
        painter.drawText(
            QRectF(x, line.top(), range_w, row_h),
            Qt.AlignLeft | Qt.AlignVCenter,
            time_range(_Range(entry)),
        )
        x += range_w
        label = RESULT_LABELS.get(entry.result, "")
        label_w = metrics.horizontalAdvance(label) + 8
        font = _font(self, 12)
        painter.setPen(QColor(text_color(t, entry)))
        area = QRectF(x, line.top(), line.width() - x - label_w - 6, row_h)
        painted.draw_emoji_text(
            painter,
            area,
            painted.elide_emoji_text(font, _title(entry), area.width()),
            font,
        )
        painter.setPen(QColor(color))
        painter.setFont(small)
        painter.drawText(
            QRectF(line.right() - label_w - 6, line.top(), label_w, row_h),
            Qt.AlignRight | Qt.AlignVCenter,
            label,
        )
        lines = self._detail_lines(entry)
        if lines:
            detail_font = _font(self, 11)
            detail_h = QFontMetrics(detail_font).height() + 2
            painter.setPen(QColor(t.text_sub if entry.detail else t.text_dim))
            painter.setFont(detail_font)
            y = line.bottom()
            for text in lines:
                painter.drawText(
                    QRectF(10 + range_w, y, line.width() - range_w - 16, detail_h),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    QFontMetrics(detail_font).elidedText(
                        text, Qt.ElideRight, round(line.width() - range_w - 16)
                    ),
                )
                y += detail_h

    # ---- 마우스 ----
    def _row_at(self, pos):
        return next(
            (
                (rect, box, entry)
                for rect, box, entry in self._rows
                if rect.contains(pos)
            ),
            None,
        )

    def mouseMoveEvent(self, event):
        hit = self._row_at(event.position())
        key = (hit[2].kind, hit[2].id) if hit else None
        if key != self._hover:
            self._hover = key
            self.update()
        self.setCursor(Qt.PointingHandCursor if hit else Qt.ArrowCursor)

    def leaveEvent(self, event):
        self._hover = None
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        pos = event.position()
        hit = self._row_at(pos)
        if hit is None:
            return
        _rect, box, entry = hit
        self._current = (entry.kind, entry.id)
        if box is not None and box.adjusted(-4, -4, 4, 4).contains(pos):
            self._agenda.todo_toggled.emit(entry.id, not entry.done)
        elif entry.kind == cal.TASK:
            if entry.result == task_store.RUNNING:
                self._agenda.task_open.emit(entry)
            else:
                self._expanded ^= {entry.id}
                self._layout()
        elif not self._agenda.open_on_double and not entry.archived:
            self._agenda.todo_open.emit(entry.id)
        self.update()

    def mouseDoubleClickEvent(self, event):
        hit = self._row_at(event.position())
        if event.button() != Qt.LeftButton or hit is None:
            return
        _rect, box, entry = hit
        if box is not None and box.adjusted(-4, -4, 4, 4).contains(event.position()):
            return
        if (
            entry.kind == cal.TODO
            and not entry.archived
            and self._agenda.open_on_double
        ):
            self._agenda.todo_open.emit(entry.id)

    def contextMenuEvent(self, event):
        hit = self._row_at(QPointF(event.pos()))
        if hit is None:
            return
        entry = hit[2]
        self._current = (entry.kind, entry.id)
        self.update()
        menu = QMenu(self)
        if entry.kind == cal.TODO and not entry.archived:
            menu.addAction(
                menus.icon("open"),
                "원래 페이지에서 보기",
                lambda: self._agenda.todo_open.emit(entry.id),
            )
            menu.addAction(
                menus.icon("check"),
                "완료 해제" if entry.done else "완료",
                lambda: self._agenda.todo_toggled.emit(entry.id, not entry.done),
            )
        elif entry.kind == cal.TASK and entry.result == task_store.RUNNING:
            menu.addAction(
                menus.icon("rename"),
                "Task 수정",
                lambda: self._agenda.task_open.emit(entry),
            )
        elif entry.kind == cal.TASK:
            menu.addAction(
                menus.icon("collapse" if entry.id in self._expanded else "expand"),
                "상세 업무 접기" if entry.id in self._expanded else "상세 업무 보기",
                lambda: (
                    self._expanded.symmetric_difference_update({entry.id}),
                    self._layout(),
                ),
            )
        if not menu.isEmpty():
            menu.exec(event.globalPos())

    def event(self, event):
        if event.type() == QEvent.ToolTip:
            hit = self._row_at(QPointF(event.pos()))
            if hit is not None:
                QToolTip.showText(event.globalPos(), tooltip(hit[2]), self)
            else:
                QToolTip.hideText()
                event.ignore()
            return True
        return super().event(event)


class _Range:
    """task_history.time_range 에 넘길 시작 / 종료 (Entry 를 HistoryEntry 처럼)"""

    def __init__(self, entry):
        self.start_at = entry.start
        self.end_at = entry.end or entry.start


class PageDropdown(QPushButton):
    """모던한 드롭다운 (캘린더 창의 페이지 필터 / 추가할 페이지): 강조색을 옅게 채운 알약 + 강조색 테두리 + 꺾쇠 ⌄.
    누르면 버튼 아래에 앱 메뉴(ui/menus.MenuStyle - 지금 값은 강조색 ✓)가 뜬다. 고르면 picked(값).
    포커스는 받지 않는다 (창의 날 / 달 이동 키를 뺏지 않게)."""

    picked = Signal(object)

    def __init__(self, tip: str = "", separate_first: bool = False, parent=None):
        """separate_first: 메뉴에서 첫 항목("전체") 뒤에 구분선"""
        super().__init__(parent)
        self._options = []  # [(값, 이름)]
        self._value = None
        self._separate_first = separate_first
        self.setToolTip(tip)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.clicked.connect(self._open_menu)

    def set_options(self, options: list, value):
        """options: [(값, 이름)]. value 가 없는 값이면 첫 항목"""
        self._options = list(options)
        values = [v for v, _ in self._options]
        self._value = value if value in values else (values[0] if values else None)
        self.updateGeometry()
        self.update()

    def value(self):
        return self._value

    def label(self) -> str:
        return next((name for v, name in self._options if v == self._value), "")

    def _text_font(self) -> QFont:
        return _font(self, 12)

    def sizeHint(self) -> QSize:
        font = self._text_font()
        height = QFontMetrics(font).height() + 10
        limit = px(DROPDOWN_MAX_W, theme.current().todo_scale)
        text = min(painted.emoji_text_width(font, self.label()), limit)
        return QSize(round(text + DROPDOWN_PAD * 2 + DROPDOWN_CHEVRON + 4), height)

    def minimumSizeHint(self) -> QSize:
        hint = self.sizeHint()
        return QSize(min(hint.width(), hint.height() * 3), hint.height())

    def paintEvent(self, event):
        t = theme.current()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = rect.height() / 2
        active = self.isDown() or self.underMouse()
        fill = 70 if self.isDown() else (52 if active else 30)
        painter.setPen(QPen(_alpha(t.accent, 230 if active else 150), 1))
        painter.setBrush(_alpha(t.accent, fill))
        painter.drawRoundedRect(rect, radius, radius)

        font = self._text_font()
        area = rect.adjusted(DROPDOWN_PAD, 0, -(DROPDOWN_PAD + DROPDOWN_CHEVRON), 0)
        painter.setPen(QColor(t.text_main))
        painted.draw_emoji_text(
            painter,
            area,
            painted.elide_emoji_text(font, self.label(), area.width()),
            font,
        )
        # 꺾쇠 ⌄ (강조색)
        cx = rect.right() - DROPDOWN_PAD - DROPDOWN_CHEVRON / 2 + 2
        cy = rect.center().y()
        pen = QPen(QColor(t.accent), 1.6)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.drawPolyline(
            [
                QPointF(cx - 3.5, cy - 1.5),
                QPointF(cx, cy + 2),
                QPointF(cx + 3.5, cy - 1.5),
            ]
        )

    def _open_menu(self):
        menu = QMenu(self)
        for index, (value, name) in enumerate(self._options):
            act = menu.addAction(
                name.replace("&", "&&")
            )  # & 는 메뉴 단축 글자 표시가 되므로
            act.setCheckable(True)
            act.setChecked(value == self._value)
            act.triggered.connect(lambda _=False, v=value: self._pick(v))
            if index == 0 and self._separate_first and len(self._options) > 1:
                menu.addSeparator()
        menu.setMinimumWidth(self.width())
        menu.exec(self.mapToGlobal(QPoint(0, self.height() + 4)))
        self.setDown(False)
        self.update()

    def _pick(self, value):
        if value == self._value:
            return
        self._value = value
        self.updateGeometry()
        self.update()
        self.picked.emit(value)


class DayAgenda(QWidget):
    """고른 날 목록 + 그날 할 일 추가 (창의 오른쪽 패널 / 페이지의 아래 목록)"""

    todo_toggled = Signal(str, bool)
    todo_open = Signal(str)
    todo_add = Signal(str)
    task_open = Signal(object)  # 진행 중 Task 의 Entry
    escaped = Signal()  # 입력칸에서 빈 채로 Esc

    def __init__(
        self,
        snippets_provider,
        tag_color,
        open_on_double: bool,
        page_picker: bool = False,
        reminders_provider=None,
        short_caption: bool = False,
        parent=None,
    ):
        """short_caption: 날짜 줄을 짧게 "12/06 (일) · 오늘" (좁은 페이지 - 오른쪽 드롭다운 자리)
        page_picker: 날짜 줄 오른쪽에 "→ [추가할 페이지 ▾]" 드롭다운 (따로 한 줄을 두지 않아 높이를 아낌).
        없으면 placeholder 에 "→ 페이지".
        reminders_provider: () -> [(datetime, 본문)] (`(@` 피커에 보여줄 기존 리마인더, 없으면 빈 목록)"""
        super().__init__(parent)
        self.tag_color = tag_color
        self.open_on_double = (
            open_on_double  # 페이지: 한 번 클릭은 고르기만 (누르면 페이지를 떠나므로)
        )
        self._day = _today()
        self._at = None
        self._target = ""
        self._min_rows = 0
        self._short = short_caption
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        head = QHBoxLayout()
        head.setSpacing(6)
        self.caption = QLabel()
        self.caption.setObjectName("calDay")
        head.addWidget(self.caption)
        head.addStretch(1)
        self.target = None  # 추가할 페이지 드롭다운 (page_picker)
        if page_picker:
            hint = QLabel("추가 →")
            hint.setObjectName("calHint")
            hint.setToolTip("새 할 일을 넣을 페이지")
            head.addWidget(hint)
            self.target = PageDropdown("새 할 일을 넣을 페이지")
            head.addWidget(self.target)
        layout.addLayout(head)
        self.list = _AgendaList(self)
        self.scroll = QScrollArea()
        self.scroll.setWidget(self.list)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setFocusPolicy(Qt.NoFocus)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._smooth = SmoothScroll(self.scroll)
        layout.addWidget(self.scroll, 1)
        self.input = _AddEdit(
            reminders_provider or (lambda: []),
            snippets_provider,
            default_provider=self._picker_start,
        )
        self.input.returnPressed.connect(self._on_return)
        self.input.escaped.connect(self.escaped)
        layout.addWidget(self.input)

    def set_day(self, day: date, entries: list, today: date, target: str):
        if day != self._day:
            self._at = None
            self._smooth.stop()
            self.scroll.verticalScrollBar().setValue(0)
        self._day = day
        self._target = target
        delta = (day - today).days
        relative = {0: " · 오늘", 1: " · 내일", -1: " · 어제"}.get(delta, "")
        when = f"{day:%m/%d}" if self._short else f"{day:%Y-%m-%d}"
        self.caption.setText(f"{when} ({cal.weekday_name(day)}){relative}")
        self.list.set_entries(entries)
        self._update_placeholder()

    def set_min_rows(self, rows: int):
        """목록 칸이 적어도 rows 줄은 보이게 (페이지 - 위젯 최소 높이에 들어감). 글자 배율이 바뀌면 다시 부른다."""
        self._min_rows = rows
        self.scroll.setMinimumHeight(
            rows * (self.list.row_height() + 2) if rows else 0
        )

    def apply_appearance(self):
        if self._min_rows:
            self.set_min_rows(self._min_rows)

    def set_add_time(self, at):
        """주간 보기 빈 칸 더블클릭: 추가할 할 일의 시각 (None 이면 기본 09:00)"""
        self._at = at
        self._update_placeholder()

    def _update_placeholder(self):
        when = f"{self._day:%m/%d}" + (f" {self._at}" if self._at else "")
        # 드롭다운이 있으면 넣을 페이지는 거기서 보인다
        target = f" → {self._target}" if self._target and self.target is None else ""
        self.input.setPlaceholderText(f"+ {when}에 할 일 추가{target}")

    def focus_input(self):
        self.input.setFocus(Qt.ShortcutFocusReason)

    def reveal(self, entry):
        self.list.reveal(entry)

    def ensure_visible(self, rect: QRectF):
        self._smooth.stop()
        self.scroll.ensureVisible(
            0, round(rect.center().y()), 0, round(rect.height() / 2) + 8
        )

    def _on_return(self):
        text = self.input.full_text().strip()
        if not text:
            return
        self.input.clear()
        self.todo_add.emit(text)

    def add_time(self):
        return self._at

    def _picker_start(self) -> datetime:
        """`(@` 피커가 시작할 시각: 고른 날 + 주간 더블클릭 시각(없으면 09:00)"""
        hh, mm = map(int, (self._at or DEFAULT_TIME).split(":"))
        return datetime.combine(self._day, datetime.min.time()).replace(
            hour=hh, minute=mm
        ).astimezone()


# ==================================================
# 창 / 페이지 공통 바탕
# ==================================================
class CalendarHost(QWidget):
    """창(a)과 페이지(b)가 함께 쓰는 바탕 - 기능은 모두 여기에 두고 하위 클래스는 배치만 정한다
    (창을 고치면 페이지도 같이 바뀌게).
    머리줄(‹ › 오늘 / 제목) + 페이지 필터 + 보이기 칩 + [월][주] 토글 + 월간 / 주간 보기(stack) + 고른 날 목록
    (+ 추가할 페이지 드롭다운).
    provider: (날짜 목록, 보관 포함 여부) -> [Entry] / target_name: () -> 할 일을 넣을 페이지 이름
    pages_provider: () -> 실제 페이지 [{"id", "name"}] (TodoPanel.pages)
    default_target: () -> 할 일을 넣을 기본 페이지 id (TodoPanel.real_page_id - 마지막으로 본 실제 페이지)"""

    todo_toggled = Signal(str, bool)
    todo_open = Signal(str)
    todo_add = Signal(
        str, object, object, object
    )  # 글자, 날짜, 시각("HH:MM" / None), 페이지 id / None
    task_open = Signal(object)  # 진행 중 Task Entry
    filters_changed = Signal(dict)
    view_changed = Signal(str)  # 월 / 주를 바꿈 (저장은 창 / 페이지 쪽)
    page_filter_changed = Signal(object)  # 페이지 필터를 바꿈 - 페이지 id / None(전체) (프로필 DB 에 저장)

    def __init__(
        self,
        provider,
        target_name,
        snippets_provider,
        tag_color,
        compact: bool,
        pages_provider,
        default_target,
        parent=None,
        flags=None,
        reminders_provider=None,
    ):
        if flags is None:
            super().__init__(parent)
        else:
            super().__init__(parent, flags)
        self._provider = provider
        self._target_name = target_name
        self._pages_provider = pages_provider
        self._default_target = default_target
        self._compact = compact
        self._filters = dict(cal.DEFAULT_FILTERS)
        self._today = _today()
        self._selected = self._today
        self._view = MONTH
        self._page_filter = None  # 페이지 필터 (None = 전체 - 할 일만 거름)
        self._target_choice = None  # 사용자가 고른 추가할 페이지 (열려 있는 동안)
        self._entries = []  # 읽어 둔 범위의 항목 (보이기 / 페이지 필터를 거친)
        self._by_day = {}
        self._loaded = None  # 읽어 둔 (첫날, 끝날)
        self.setFocusPolicy(Qt.StrongFocus)

        self.btn_prev = self._nav_button("‹", "이전 (PgUp)", lambda: self.step(-1))
        self.btn_next = self._nav_button("›", "다음 (PgDn)", lambda: self.step(1))
        self.btn_today = self._nav_button("오늘", "오늘 (Home)", self.go_today)
        self.title = QLabel()
        self.title.setObjectName("calTitle")
        self.chips = FilterChips()
        self.chips.changed.connect(self._on_filters)
        self.page_filter = PageDropdown(
            "고른 페이지의 할 일만 봅니다 (Task는 모두 보입니다)", separate_first=True
        )
        self.page_filter.picked.connect(self._on_page_filter)

        self.month = MonthGrid(compact, tag_color, continuous=True)
        self.month.moved.connect(self._on_grid_moved)
        self.month.day_clicked.connect(self.select_day)
        self.month.day_double_clicked.connect(self._on_day_double)
        self.month.entry_clicked.connect(self._on_entry_clicked)
        self.month.entry_double_clicked.connect(self._on_entry_double)
        self.month.step_requested.connect(self.step)
        self.week = WeekView(tag_color)
        self.week.day_clicked.connect(self.select_day)
        self.week.entry_clicked.connect(self._on_entry_clicked)
        self.week.entry_double_clicked.connect(self._on_entry_double)
        self.week.slot_double_clicked.connect(self._on_slot_double)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.month)
        self.stack.addWidget(self.week)

        self._view_buttons = {}
        group = QButtonGroup(self)
        for view in VIEWS:
            text, tip = VIEW_LABELS[view]
            button = QPushButton(text)
            button.setObjectName("calView")
            button.setCheckable(True)
            button.setToolTip(tip)
            button.setFocusPolicy(Qt.NoFocus)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _=False, v=view: self.set_view(v))
            group.addButton(button)
            self._view_buttons[view] = button

        self.agenda = DayAgenda(
            snippets_provider,
            tag_color,
            open_on_double=compact,
            page_picker=True,
            reminders_provider=reminders_provider,
            short_caption=compact,
        )
        self.agenda.todo_toggled.connect(self.todo_toggled)
        self.agenda.todo_open.connect(self.todo_open)
        self.agenda.task_open.connect(self.task_open)
        self.agenda.todo_add.connect(
            lambda text: self.todo_add.emit(
                text, self._selected, self.agenda.add_time(), self._add_target()
            )
        )
        self.agenda.escaped.connect(lambda: self.setFocus(Qt.OtherFocusReason))
        self.agenda.target.picked.connect(self._on_target_picked)
        self._sync_view_widgets()

    def view_buttons(self) -> list:
        return list(self._view_buttons.values())

    def _nav_button(self, text, tip, slot) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName("calNav")
        button.setToolTip(tip)
        button.setFocusPolicy(Qt.NoFocus)
        button.setCursor(Qt.PointingHandCursor)
        button.clicked.connect(slot)
        return button

    def header_row(self) -> QHBoxLayout:
        """[‹][›][오늘] 제목 - 제목은 늘리지 않는다 (뒤에 붙일 것과 끝 여백은 부르는 쪽이)"""
        row = QHBoxLayout()
        row.setSpacing(4)
        row.addWidget(self.btn_prev)
        row.addWidget(self.btn_next)
        row.addWidget(self.btn_today)
        row.addSpacing(6)
        row.addWidget(self.title)
        return row

    def _add_target(self):
        """할 일을 넣을 페이지 id (None 이면 TodoPanel 이 마지막으로 본 실제 페이지)"""
        return self.agenda.target.value()

    # ---- 값 ----
    def set_filters(self, filters: dict):
        self._filters = cal.clean_filters(filters)
        self.chips.set_filters(self._filters)

    def _on_filters(self, filters: dict):
        self._filters = cal.clean_filters(filters)
        self.filters_changed.emit(dict(self._filters))
        self.refresh()

    def view(self) -> str:
        return self._view

    def selected(self) -> date:
        return self._selected

    def refresh(self):
        """provider 로 다시 읽어 그린다 (보이는 동안만 부른다)."""
        self._sync_pages()
        self._today = _today()
        if self._view == WEEK:
            days = cal.week_days(self._selected)
            self._load(days[0], days[-1])
            self.week.set_state(days, self._entries, self._selected, self._today)
        else:
            self._load(*self._month_range())
            self.month.set_data(self._by_day, self._selected, self._today)
        self.agenda.set_day(
            self._selected,
            self._by_day.get(self._selected, []),
            self._today,
            self._target_name(),
        )
        self._update_title()

    def _month_range(self) -> tuple:
        """월간 보기에서 읽어 둘 범위: 보일 수 있는 날(지금 자리 / 미끄러질 곳) + 고른 날, 이어지는 보기는
        앞뒤로 LOAD_MARGIN_WEEKS 를 더 (조금 굴릴 때마다 다시 읽지 않게)"""
        first, last = self.month.span_days()
        first, last = min(first, self._selected), max(last, self._selected)
        if self.month.continuous():
            margin = timedelta(weeks=LOAD_MARGIN_WEEKS)
            first, last = first - margin, last + margin
        return first, last

    def _load(self, first: date, last: date):
        days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
        entries = cal.visible(
            self._provider(days, self._filters["archived"]), self._filters
        )
        self._entries = cal.in_pages(entries, self._page_filter)
        self._by_day = cal.by_day(self._entries)
        self._loaded = (first, last)

    def _on_grid_moved(self):
        """월간 보기가 미끄러짐: 제목을 보이는 달로, 읽어 둔 범위를 벗어나면 다시 읽는다 (고른 날 목록은 그대로)."""
        self._update_title()
        if self._view != MONTH or self._loaded is None:
            return
        first, last = self.month.span_days()
        if first < self._loaded[0] or last > self._loaded[1]:
            self._load(*self._month_range())
            self.month.set_data(self._by_day, self._selected, self._today)

    def _update_title(self):
        """창: "2026년 12월" / "2026년 12월 · 12/06–12/12", 좁은 페이지(compact): "2026.12" / "12/06–12/12" """
        if self._view == WEEK:
            days = cal.week_days(self._selected)
            first, last = days[0], days[-1]
            span = f"{first:%m/%d}–{last:%m/%d}"
            year, month = self._selected.year, self._selected.month
            if self._compact:  # 좁은 폭: 같은 달이면 "12/6–12", 달이 걸치면 "12/27–1/2"
                tail = last.day if first.month == last.month else f"{last.month}/{last.day}"
                text = f"{first.month}/{first.day}–{tail}"
            else:
                text = f"{year}년 {month}월 · {span}"
            self.title.setToolTip(f"{year}년 {month}월 · {span}" if self._compact else "")
        else:
            year, month = self.month.shown_month()
            text = f"{year}.{month:02d}" if self._compact else f"{year}년 {month}월"
            self.title.setToolTip(f"{year}년 {month}월" if self._compact else "")
        self.title.setText(text)

    # ---- 고르기 / 넘기기 ----
    def select_day(self, day: date):
        """그날을 고른다. 월간 보기에서 화면 밖이면 보이게 (이어지는 보기는 미끄러지게, 페이지는 그 달로)."""
        if day == self._selected:
            return
        self._selected = day
        if self._view == MONTH:
            if self.month.continuous():
                self.month.ensure_visible(day)
            elif (day.year, day.month) != self.month.shown_month():
                self.month.show_month(day.year, day.month)
        self.refresh()

    def step(self, step: int):
        """앞 / 뒤 달 (주간 보기는 주). 달을 넘기면 그달의 같은 날짜(없으면 마지막 날)를 고른다.
        이어지는 보기는 미끄러지는 중이면 도착할 달 기준 (이어 누르면 계속 넘어감)."""
        if self._view == WEEK:
            self.select_day(self._selected + timedelta(days=7 * step))
            return
        year, month = cal.shift_month(*self.month.target_month(), step)
        day = min(self._selected.day, calendar.monthrange(year, month)[1])
        self._selected = date(year, month, day)
        self.month.show_month(year, month, animate=True)
        self.refresh()

    def go_today(self):
        today = _today()
        self._selected = today
        if self._view == MONTH:
            self.month.show_month(today.year, today.month, animate=True)
        self.refresh()

    def set_view(self, view: str, notify: bool = True):
        """월 / 주 보기. notify=False 는 저장해 둔 값으로 맞출 때 (view_changed 를 보내지 않음)"""
        if view in VIEWS and view != self._view:
            self._view = view
            if view == MONTH:  # 주간에서 고른 날의 달로
                self.month.show_month(self._selected.year, self._selected.month)
            self._sync_view_widgets()
            if notify:
                self.view_changed.emit(view)
            if self.isVisible():
                self.refresh()

    def _sync_view_widgets(self):
        self._view_buttons[self._view].setChecked(True)
        self.stack.setCurrentWidget(self.week if self._view == WEEK else self.month)

    # ---- 페이지 필터 / 추가할 페이지 ----
    def set_page_filter(self, page_id):
        """프로필에 기억한 값으로 맞춘다 (없는 페이지면 다음 refresh 에서 전체로)."""
        self._page_filter = page_id

    def page_filter_value(self):
        return self._page_filter

    def _sync_pages(self):
        """페이지 목록(추가 / 이름 / 순서 / 삭제 / 프로필)에 드롭다운 두 개를 맞춘다."""
        pages = self._pages_provider()
        ids = [page["id"] for page in pages]
        options = [(page["id"], page["name"]) for page in pages]
        if self._page_filter is not None and self._page_filter not in ids:
            self._page_filter = None  # 필터로 고른 페이지가 지워짐 - 전체로 (저장도)
            self.page_filter_changed.emit(None)
        self.page_filter.set_options([(None, ALL_PAGES), *options], self._page_filter)
        if self._target_choice not in ids:
            self._target_choice = None
        default = self._default_target()
        self.agenda.target.set_options(
            options, self._target_choice if self._target_choice is not None else default
        )

    def _on_page_filter(self, page_id):
        self._page_filter = page_id
        if page_id is not None:  # 추가한 할 일이 바로 보이게 추가할 페이지도 그 페이지로
            self._target_choice = page_id
        self.page_filter_changed.emit(page_id)
        self.refresh()

    def _on_target_picked(self, page_id):
        self._target_choice = page_id

    # ---- 클릭 ----
    def _on_day_double(self, day: date):
        self.select_day(day)
        self.agenda.set_add_time(None)
        self.agenda.focus_input()

    def _on_entry_clicked(self, entry):
        """칸의 줄을 누름: 그날을 고르고 목록에서 그 항목을 보인다. 창에서는 할 일을 위젯에서 보여주고,
        진행 중 Task 는 수정 창을 연다."""
        self.select_day(entry.day)
        self.agenda.reveal(entry)
        if entry.kind == cal.TODO and not entry.archived and not self._compact:
            self.todo_open.emit(entry.id)
        elif entry.kind == cal.TASK and entry.result == task_store.RUNNING:
            self.task_open.emit(entry)

    def _on_slot_double(self, moment):
        """주간 보기 빈 칸 더블클릭: 그날 그 시각으로 할 일을 추가한다."""
        self.select_day(moment.date())
        self.agenda.set_add_time(f"{moment:%H:%M}")
        self.agenda.focus_input()

    def _on_entry_double(self, entry):
        if entry.kind == cal.TODO and not entry.archived and self._compact:
            self.todo_open.emit(entry.id)

    # ---- 키 ----
    def handle_key(self, key, modifiers=Qt.NoModifier) -> bool:
        """날 / 달(주) 이동 키. 처리했으면 True (TODO 목록이 포커스 없이 받은 키도 여기로 넘긴다)
        ←→ 하루, ↑↓ 한 주, PgUp / PgDn 앞 / 뒤 달(주간 보기는 주), Home 오늘, Enter 그날 할 일 추가 입력칸"""
        if modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.ShiftModifier):
            return False
        moves = {Qt.Key_Left: -1, Qt.Key_Right: 1, Qt.Key_Up: -7, Qt.Key_Down: 7}
        if key in moves:
            self.select_day(self._selected + timedelta(days=moves[key]))
        elif key == Qt.Key_PageUp:
            self.step(-1)
        elif key == Qt.Key_PageDown:
            self.step(1)
        elif key == Qt.Key_Home:
            self.go_today()
        elif key in (Qt.Key_Return, Qt.Key_Enter):
            self.agenda.focus_input()
        else:
            return False
        return True

    def keyPressEvent(self, event):
        if self.handle_key(event.key(), event.modifiers()):
            event.accept()
        else:
            super().keyPressEvent(event)


class CalendarPane(CalendarHost):
    """TODO 고정 페이지 "캘린더"(b): 창과 같은 기능을 좁은 폭에 세로로 쌓는다.
    [‹ › 오늘 제목 … 월 주] / [페이지 필터 … 보이기 칩] / 월간(점) · 주간 (월간 최소 높이로 고정) / 고른 날 목록(적어도 3줄).
    목록의 할 일은 더블클릭 / 우클릭 "원래 페이지에서 보기"로 그 페이지로 간다.
    minimumSizeHint 가 위젯 최소 높이에 들어간다 (캘린더 페이지 표시가 켜져 있으면 - TodoPanel.minimumSizeHint)."""

    def __init__(
        self,
        provider,
        target_name,
        snippets_provider,
        tag_color,
        pages_provider,
        default_target,
        parent=None,
        reminders_provider=None,
    ):
        super().__init__(
            provider,
            target_name,
            snippets_provider,
            tag_color,
            compact=True,
            pages_provider=pages_provider,
            default_target=default_target,
            parent=parent,
            reminders_provider=reminders_provider,
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        header = self.header_row()
        header.addStretch(1)
        for button in self.view_buttons():
            header.addWidget(button)
        layout.addLayout(header)
        tools = QHBoxLayout()
        tools.setSpacing(6)
        tools.addWidget(self.page_filter)
        tools.addStretch(1)
        tools.addWidget(self.chips)
        layout.addLayout(tools)
        layout.addWidget(self.stack, 0)  # 월간 최소 높이로 고정 - 남는 높이는 고른 날 목록
        layout.addWidget(self.agenda, 1)
        self.apply_appearance()

    def apply_appearance(self):
        t = theme.current()
        self.setStyleSheet(calendar_style(t))
        painted.set_boxes(self, calendar_boxes(t))
        # 좁은 폭(세로 모드 280)에 머리줄이 들어가게 ‹ › 와 [월][주]는 높이만 한 정사각형
        side = self.btn_today.sizeHint().height()
        for button in (self.btn_prev, self.btn_next, *self.view_buttons()):
            button.setFixedSize(side, side)
        self.agenda.set_min_rows(AGENDA_MIN_ROWS)
        self.stack.setFixedHeight(self.month.minimumSizeHint().height())
        self.updateGeometry()
        self.update()
