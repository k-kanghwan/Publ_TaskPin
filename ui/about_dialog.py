"""정보 창 (좌패널 우클릭 "정보")

확인 창(ui/confirm_dialog)과 같은 모양의 프레임 없는 창에 앱 아이콘 · 이름 · 버전 · 라이선스와
도움말 링크(도움말 / 업데이트 기록 / 라이선스)를 보여준다. 링크를 누르면 help_requested(주제)로
TaskPinApp 에 맡긴다 (주제는 manager/help.TOPICS 의 키).

키보드
  - Enter / Esc : 닫기
"""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from ui import painted, theme
from ui.confirm_dialog import BORDER_ALPHA, fit_height
from ui.theme import CORNER_RADIUS

DIALOG_WIDTH = 300
ICON_SIZE = 48
DESCRIPTION = "업무 시간과 할 일을 바탕화면에서 함께 관리하는 위젯입니다."
COPYRIGHT = "© 2026 k___kang · MIT 라이선스"
# (글자, 도움말 주제)
LINKS = (
    ("도움말", "home"),
    ("업데이트 기록", "changelog"),
    ("라이선스", "about"),
)


class AboutDialog(QDialog):
    help_requested = Signal(str)  # 주제 (manager/help.TOPICS)

    def __init__(self, app_name: str, version: str, parent=None):
        super().__init__(parent, Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setFixedWidth(DIALOG_WIDTH)

        t = self._theme = theme.current()
        self.setStyleSheet(
            theme.button_style(t)
            + f"""
            QLabel {{
                background: transparent;
                color: {t.text_main};
                font-family: {t.font_family};
            }}
            QLabel#sub {{ color: {t.text_sub}; font-size: 11px; }}
            QPushButton {{ padding: 6px 0px; }}
            QPushButton#link {{ padding: 4px 10px; }}
            """
        )
        painted.set_boxes(self, [(QPushButton, None, painted.button_box(t))])

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 14)
        root.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(12)
        icon = QLabel()
        icon.setFixedSize(ICON_SIZE, ICON_SIZE)
        icon.setPixmap(QApplication.windowIcon().pixmap(ICON_SIZE, ICON_SIZE))
        head.addWidget(icon)
        names = QVBoxLayout()
        names.setSpacing(2)
        title = QLabel(app_name)
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        version_label = QLabel(f"버전 {version}")
        version_label.setObjectName("sub")
        version_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        names.addWidget(title)
        names.addWidget(version_label)
        head.addLayout(names, 1)
        root.addLayout(head)

        description = QLabel(DESCRIPTION)
        description.setWordWrap(True)
        description.setStyleSheet("font-size: 12px;")
        root.addWidget(description)

        links = QHBoxLayout()
        links.setSpacing(6)
        for text, topic in LINKS:
            btn = QPushButton(text)
            btn.setObjectName("link")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setAutoDefault(False)
            btn.clicked.connect(lambda _=False, tp=topic: self.help_requested.emit(tp))
            links.addWidget(btn)
        links.addStretch(1)
        root.addLayout(links)

        copyright_label = QLabel(COPYRIGHT)
        copyright_label.setObjectName("sub")
        root.addWidget(copyright_label)

        btn_close = QPushButton("닫기")
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setDefault(True)  # Enter
        btn_close.clicked.connect(self.accept)
        root.addSpacing(2)
        root.addWidget(btn_close)

    def paintEvent(self, event):
        # 반투명 최상위 창은 스타일시트 배경이 그려지지 않으므로 직접 그린다 (ConfirmDialog 와 같은 모양)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(
            QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
            CORNER_RADIUS,
            CORNER_RADIUS,
        )
        painter.fillPath(path, QColor(self._theme.dialog_bg))
        border = QColor(self._theme.accent)
        border.setAlpha(BORDER_ALPHA)
        painter.setPen(border)
        painter.drawPath(path)

    def show_over(self, anchor):
        """anchor(위젯) 가운데에 화면 안쪽으로 맞춰 띄운다 (모달 아님 - 링크로 브라우저를 열어도 그대로)"""
        fit_height(self)
        center = anchor.mapToGlobal(anchor.rect().center())
        screen = QApplication.screenAt(center) or QApplication.primaryScreen()
        area = screen.availableGeometry()
        x = min(
            max(center.x() - self.width() // 2, area.left()),
            area.right() + 1 - self.width(),
        )
        y = min(
            max(center.y() - self.height() // 2, area.top()),
            area.bottom() + 1 - self.height(),
        )
        self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()
