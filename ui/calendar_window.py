"""캘린더 창 (a) - Task 기록과 날짜가 있는 할 일을 한 달 / 한 주로 모아 보는 일반 창

- 좌패널 우클릭 "캘린더" / 창 단축키(기본 Ctrl+D)로 연다 (TaskPinApp.open_calendar, 한 번에 하나).
- 머리줄 [‹][›][오늘] 제목 [월][주] + 보이기 칩(Task / 할 일 / 완료 / 보관), 본문은 [월간 | 주간] + 고른 날 목록.
- 할 일을 누르면 위젯이 그 할 일의 페이지로 가서 깜빡인다. 진행 중 Task 를 누르면 [수정] 창, 지난 Task 는 목록에서
  상세 업무를 펼친다. 목록 아래 입력칸 / 빈 날 더블클릭 / 주간 보기 빈 칸 더블클릭(그 시각)으로 그날 할 일을 추가한다.
- 데이터는 읽지 않는다 - TaskPinApp 의 provider 로 받고, 바뀔 때마다 TaskPinApp 이 refresh 를 부른다.
- 색은 위젯 테마(theme.current() - 배경색 / 강조색 / 글자색)를 따르되 투명도는 쓰지 않는다. 항상 위 힌트는 없다.
- 창 자리 / 크기 / 목록 폭 / 보기는 닫을 때 cfg 에 남긴다 (calendar_geometry / calendar_agenda_width / calendar_view).
"""

from PySide6.QtCore import QRect, Qt
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
)

from manager import calendar_data as cal
from manager import os_win, widget_config
from ui import painted, theme
from ui.calendar_view import (
    MONTH,
    WEEK,
    CalendarHost,
    WeekView,
    calendar_boxes,
    calendar_style,
)

WINDOW_TITLE = "캘린더 - Task알림"
DEFAULT_SIZE = (960, 640)
DEFAULT_AGENDA_WIDTH = 300
VIEW_LABELS = {MONTH: ("월", "월간 보기"), WEEK: ("주", "주간 보기 - Task 시간 블록")}


class CalendarWindow(CalendarHost):
    def __init__(self, cfg: dict, provider, target_name, snippets_provider, tag_color):
        super().__init__(
            provider,
            target_name,
            snippets_provider,
            tag_color,
            compact=False,
            flags=Qt.Window,
        )
        self._cfg = cfg
        self.setObjectName("calendar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setWindowTitle(WINDOW_TITLE)
        self.setMinimumSize(*widget_config.CALENDAR_MIN_SIZE)

        self.week = WeekView(tag_color)
        self.week.day_clicked.connect(self.select_day)
        self.week.entry_clicked.connect(self._on_entry_clicked)
        self.week.slot_double_clicked.connect(self._on_slot_double)

        self._view_group = QButtonGroup(self)
        self._view_buttons = {}
        for view in (MONTH, WEEK):
            text, tip = VIEW_LABELS[view]
            button = QPushButton(text)
            button.setObjectName("calView")
            button.setCheckable(True)
            button.setToolTip(tip)
            button.setFocusPolicy(Qt.NoFocus)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda _=False, v=view: self.set_view(v))
            self._view_group.addButton(button)
            self._view_buttons[view] = button

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(8)
        header = self.header_row()
        header.addStretch(1)
        header.addWidget(self.chips, 0)
        header.addSpacing(8)
        for button in self._view_buttons.values():
            header.addWidget(button)
        root.addLayout(header)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.month)
        self.stack.addWidget(self.week)
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(12)
        self.splitter.addWidget(self.stack)
        self.splitter.addWidget(self.agenda)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.agenda.setMinimumWidth(220)
        root.addWidget(self.splitter, 1)

        self.set_filters(cfg.get("calendar_filters"))
        self.filters_changed.connect(self._save_filters)
        self._view = widget_config.calendar_view(cfg)
        self._sync_view_widgets()
        self._restore_geometry()
        self.apply_appearance()

    # ==================================================
    # 모양
    # ==================================================
    def apply_appearance(self):
        t = theme.current()
        self.setStyleSheet(
            calendar_style(t)
            + f"""
            QWidget#calendar {{ background: {t.bg}; }}
            QSplitter::handle {{ background: transparent; }}
            """
        )
        painted.set_boxes(self, calendar_boxes(t))
        if self.isVisible():
            os_win.set_dark_title_bar(int(self.winId()), t.dark)
        self.update()

    def show_front(self):
        """띄우고(이미 떠 있으면 그대로) 앞으로 올린다."""
        self.refresh()
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        os_win.set_dark_title_bar(int(self.winId()), theme.current().dark)
        self.raise_()
        self.activateWindow()
        self.setFocus(Qt.OtherFocusReason)

    # ==================================================
    # 보기
    # ==================================================
    def set_view(self, view: str):
        if view == self._view:
            return
        super().set_view(view)
        self._sync_view_widgets()
        self._cfg["calendar_view"] = view
        widget_config.save_config(self._cfg)

    def _sync_view_widgets(self):
        self._view_buttons[self._view].setChecked(True)
        self.stack.setCurrentWidget(self.week if self._view == WEEK else self.month)

    def _on_slot_double(self, moment):
        """주간 보기 빈 칸 더블클릭: 그날 그 시각으로 할 일을 추가한다."""
        self.select_day(moment.date())
        self.agenda.set_add_time(f"{moment:%H:%M}")
        self.agenda.focus_input()

    def _save_filters(self, filters: dict):
        self._cfg["calendar_filters"] = cal.clean_filters(filters)
        widget_config.save_config(self._cfg)

    # ==================================================
    # 자리 / 크기
    # ==================================================
    def _restore_geometry(self):
        saved = widget_config.calendar_geometry(self._cfg)
        screen = QApplication.primaryScreen().availableGeometry()
        if saved is not None:
            rect = QRect(*saved)
            # 모니터를 떼어 화면 밖이면 기본 자리로
            if any(
                s.availableGeometry().intersects(rect) for s in QApplication.screens()
            ):
                self.setGeometry(rect)
            else:
                saved = None
        if saved is None:
            w = min(DEFAULT_SIZE[0], screen.width() - 40)
            h = min(DEFAULT_SIZE[1], screen.height() - 40)
            self.setGeometry(
                screen.left() + (screen.width() - w) // 2,
                screen.top() + (screen.height() - h) // 2,
                w,
                h,
            )
        agenda = widget_config.calendar_agenda_width(self._cfg) or DEFAULT_AGENDA_WIDTH
        self.splitter.setSizes([max(1, self.width() - agenda), agenda])

    def _save_geometry(self):
        rect = self.normalGeometry() if self.isMaximized() else self.geometry()
        self._cfg["calendar_geometry"] = [
            rect.x(),
            rect.y(),
            rect.width(),
            rect.height(),
        ]
        sizes = self.splitter.sizes()
        if len(sizes) == 2 and sizes[1] > 0:
            self._cfg["calendar_agenda_width"] = sizes[1]
        widget_config.save_config(self._cfg)

    def closeEvent(self, event):
        self._save_geometry()
        super().closeEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and not event.modifiers():
            self.close()
            return
        super().keyPressEvent(event)
