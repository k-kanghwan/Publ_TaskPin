"""단일 인스턴스 연결 명령 (os_win.instance_command) - 설치본의 "quit" / 두 번째 실행의 "show"."""

import pytest

from manager import os_win


@pytest.mark.parametrize(
    "data, expected",
    [
        (b"quit", os_win.CMD_QUIT),
        (b"QUIT\r\n", os_win.CMD_QUIT),
        (b"show", os_win.CMD_SHOW),
        (b"", os_win.CMD_SHOW),  # 예전 실행 파일은 글자 없이 연결만 한다
        (b"quitx", os_win.CMD_SHOW),
        (b"\xff\xfe", os_win.CMD_SHOW),
    ],
)
def test_instance_command(data, expected):
    assert os_win.instance_command(data) == expected
