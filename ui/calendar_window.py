"""캘린더 창 (a) - Task 기록과 날짜가 있는 할 일을 한 달 / 한 주로 모아 보는 일반 창

- 좌패널 우클릭 "캘린더" / 창 단축키(기본 Ctrl+D)로 연다 (TaskPinApp.open_calendar, 한 번에 하나).
- 머리줄 [‹][›][오늘] 제목 [▾ 페이지 필터] ... 보이기 칩(Task / 할 일 / 완료 / 보관) [월][주],
  본문은 [월간 | 주간] + 고른 날 목록. 월간 보기는 주 단위로 이어서 미끄러진다 (calendar_view.MonthGrid).
- 페이지 필터(전체 / 페이지): 그 페이지의 할 일만 보인다 (Task 는 그대로). 프로필마다 기억한다 -
  TaskPinApp 이 page_filter_changed 를 todo_pages.set_calendar_filter 로 저장하고 다시 읽을 때 set_page_filter 로 맞춘다.
- 목록 날짜 줄 오른쪽 "추가 → 페이지" 드롭다운: 기본은 위젯에서 마지막으로 본 실제 페이지(default_target), 창이 열려 있는 동안
  고른 값을 지킨다. 필터에서 페이지를 고르면 추가할 페이지도 그 페이지로.
- 할 일을 누르면 위젯이 그 할 일의 페이지로 가서 깜빡인다. 진행 중 Task 를 누르면 [수정] 창, 지난 Task 는 목록에서
  상세 업무를 펼친다. 목록 아래 입력칸 / 빈 날 더블클릭 / 주간 보기 빈 칸 더블클릭(그 시각)으로 그날 할 일을 추가한다.
- 기능(월/주, 이어지는 스크롤, 페이지 필터, 추가할 페이지, 주간 빈 칸 더블클릭)은 calendar_view.CalendarHost 에 있어
  TODO 고정 페이지 "캘린더"(CalendarPane)와 함께 쓴다 - 여기는 창 배치 / 자리·크기 / 보기 저장만.
- 데이터는 읽지 않는다 - TaskPinApp 의 provider 로 받고, 바뀔 때마다 TaskPinApp 이 refresh 를 부른다.
- 색은 위젯 테마(theme.current() - 배경색 / 강조색 / 글자색)를 따르되 투명도는 쓰지 않는다. 항상 위 힌트는 없다.
- 창 자리 / 크기 / 목록 폭 / 보기는 닫을 때 cfg 에 남긴다 (calendar_geometry / calendar_agenda_width / calendar_view).
"""

from PySide6.QtCore import QRect, Qt
from PySide6.QtWidgets import QApplication, QSplitter, QVBoxLayout

from manager import calendar_data as cal
from manager import os_win, widget_config
from ui import painted, theme
from ui.calendar_view import CalendarHost, calendar_boxes, calendar_style

WINDOW_TITLE = "캘린더 - Task알림"
DEFAULT_SIZE = (960, 640)
DEFAULT_AGENDA_WIDTH = 300


class CalendarWindow(CalendarHost):
    """기능은 CalendarHost(페이지와 함께 씀)에 있고, 여기는 창 배치 / 자리·크기 / 보기 저장만 한다."""

    def __init__(
        self,
        cfg: dict,
        provider,
        target_name,
        snippets_provider,
        tag_color,
        pages_provider,
        default_target,
        reminders_provider=None,
    ):
        """pages_provider: () -> 실제 페이지 [{"id", "name"}] (TodoPanel.pages)
        default_target: () -> 할 일을 넣을 기본 페이지 id (TodoPanel.real_page_id - 마지막으로 본 실제 페이지)
        reminders_provider: () -> [(datetime, 본문)] (입력칸 `(@` 피커, TodoPanel.reminders)"""
        super().__init__(
            provider,
            target_name,
            snippets_provider,
            tag_color,
            compact=False,
            pages_provider=pages_provider,
            default_target=default_target,
            flags=Qt.Window,
            reminders_provider=reminders_provider,
        )
        self._cfg = cfg
        self.setObjectName("calendar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setWindowTitle(WINDOW_TITLE)
        self.setMinimumSize(*widget_config.CALENDAR_MIN_SIZE)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(8)
        header = self.header_row()
        header.addSpacing(4)
        header.addWidget(self.page_filter)
        header.addStretch(1)
        header.addWidget(self.chips, 0)
        header.addSpacing(8)
        for button in self.view_buttons():
            header.addWidget(button)
        root.addLayout(header)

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
        self.set_view(widget_config.calendar_view(cfg), notify=False)
        self.view_changed.connect(self._save_view)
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

    def _save_view(self, view: str):
        self._cfg["calendar_view"] = view
        widget_config.save_config(self._cfg)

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
