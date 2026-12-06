"""트레이 아이콘 + 단일 인스턴스

트레이 우클릭 메뉴에는 "위젯 보이기" / "항상 위에 보이기" 토글과 "종료"만 둔다.
(토글 연결과 종료 정리는 TaskPinApp 에서 수행)
이미 실행 중일 때 다시 실행하면 기존 앱의 on_second_instance() 가 불리고 새 실행은 끝난다.
연결에는 짧은 명령을 싣는다: 두 번째 실행은 "show", 설치본(installer/TaskPin.iss)은 "quit"
(설치 전에 앱을 정상 종료시키고 설치 뒤 다시 실행한다).
"""

import getpass
import sys

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction, QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon, QWidget

from manager import os_win, paths
from ui import menus

# 연결 뒤 명령 글자를 기다리는 시간 (ms) - 예전 실행 파일은 글자 없이 연결만 한다
COMMAND_WAIT_MS = 300


def notify_running_instance(app_id) -> bool:
    """이미 실행 중인 앱이 있으면 창을 띄우라고 알리고 True 를 반환한다."""
    socket = QLocalSocket()
    socket.connectToServer(app_id)
    if not socket.waitForConnected(100):  # 연결되지 않으면 실행 중인 앱이 없음
        socket.abort()
        return False
    os_win.allow_set_foreground()
    socket.write(os_win.CMD_SHOW.encode("ascii"))
    socket.flush()
    # 기존 앱이 창을 꺼내고 연결을 끊을 때까지 기다린다 (이 프로세스가 끝나면 전경 권한도 사라질 수 있음)
    socket.waitForDisconnected(1000)
    return True


def register_server(app_id):
    """로컬 서버를 등록하는 함수"""
    server = QLocalServer()
    server.removeServer(app_id)  # 이전에 남은 소켓 제거
    if not server.listen(app_id):
        raise RuntimeError(f"서버를 시작할 수 없습니다: {server.errorString()}")
    return server


def ensure_single_instance(app_id):
    """앱이 단일 인스턴스로 실행되도록 보장하는 함수 (이미 실행 중이면 그 앱을 활성화하고 종료)"""

    if notify_running_instance(app_id):
        sys.exit(0)
    return register_server(app_id)


class TrayApp(QWidget):
    APP_ID = f"{getpass.getuser()}_trayapp__"  # 싱글 인스턴스 실행
    # 트레이 / 창 아이콘 (resource_path 기준) - TaskPinApp 이 디버그 실행에서 바꾼다
    TRAY_ICON = "ico/01_original_navy-coral/icon.svg"

    def __init__(self):
        super().__init__()

        # 앱이 단일 인스턴스로 실행되도록 보장 (다시 실행하면 연결이 들어온다)
        self.server = ensure_single_instance(self.APP_ID)
        self.server.newConnection.connect(self._on_instance_connected)

        # 트레이 지원 확인
        if not QSystemTrayIcon.isSystemTrayAvailable():
            QMessageBox.critical(None, "오류", "시스템 트레이를 사용할 수 없습니다.")
            sys.exit(1)

        self.tray = QSystemTrayIcon(self)
        if not self.set_icon(self.TRAY_ICON):
            icon_path = paths.resource_path(self.TRAY_ICON)
            QMessageBox.critical(None, "오류", f"아이콘 파일이 없습니다: {icon_path}")
            sys.exit(1)

        # 바탕화면 위젯 표시 토글 (연결은 TaskPinApp 에서 수행)
        self.action_toggle_widget = QAction(menus.icon("show"), "위젯 보이기", self)
        self.action_toggle_widget.setCheckable(True)
        # 위젯 "항상 위에 보이기" (좌패널 우클릭 메뉴와 같은 설정 - 연결은 TaskPinApp)
        self.action_on_top = QAction(menus.icon("pin"), "항상 위에 보이기", self)
        self.action_on_top.setCheckable(True)

        self.action_quit = QAction(menus.icon("power"), "프로그램 종료", self)
        self.action_quit.triggered.connect(self.app_close)

        self.tray_menu = QMenu()
        self.tray_menu.addAction(self.action_toggle_widget)
        self.tray_menu.addAction(self.action_on_top)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction(self.action_quit)

        self.tray.setContextMenu(self.tray_menu)
        self.tray.show()

    def set_icon(self, rel_path: str) -> bool:
        """트레이 / 창 아이콘을 바꾼다 (resource_path 기준). 파일이 없으면 그대로 두고 False.
        자기 아이콘이 없는 열린 창도 QApplication.setWindowIcon 으로 바로 바뀐다."""
        icon = QIcon(paths.resource_path(rel_path))
        if icon.isNull():
            return False
        QApplication.setWindowIcon(icon)
        self.tray.setIcon(icon)
        return True

    def _on_instance_connected(self):
        sockets = []
        while self.server.hasPendingConnections():
            sockets.append(self.server.nextPendingConnection())
        commands = set()
        for socket in sockets:
            if not socket.bytesAvailable():
                socket.waitForReadyRead(COMMAND_WAIT_MS)
            commands.add(os_win.instance_command(bytes(socket.readAll())))
        if os_win.CMD_QUIT in commands:
            # 설치본: 저장·정리하고 끝낸다 (연결 처리 중에 바로 닫지 않게 미룸)
            QTimer.singleShot(0, self.app_close)
        else:
            # 창을 꺼낸 뒤에 끊는다 - 두 번째 실행은 끊길 때까지 전경 권한을 쥐고 기다린다
            self.on_second_instance()
        for socket in sockets:
            socket.disconnectFromServer()
            socket.deleteLater()

    def on_second_instance(self):
        """앱을 다시 실행했을 때 할 일. 하위 클래스에서 재정의한다."""

    def send_message_info(self, title: str, message: str):
        self.tray.showMessage(title, message, QSystemTrayIcon.Information)

    def app_close(self):
        """종료. 하위 클래스는 정리 작업 후 super().app_close() 를 호출한다."""
        self.tray.hide()
        self.close()
        QApplication.quit()
