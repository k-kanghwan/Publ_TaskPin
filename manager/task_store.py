"""Task 등록 기록 (SQLite tasks 테이블)

등록할 때마다 새 행을 추가해 기록을 남기고, 위젯에는 가장 최근 행 하나만 표시한다.
"수정"은 그 행을 고친다. "완료" / "해제"는 행을 지우지 않고 cleared_at 과 cleared_as(내린 방식)를 기록한다.
가장 최근 행이 내려졌으면 표시할 Task 가 없다.
"""

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from manager import db

DATETIME_FMT = "%Y-%m-%d %H:%M"
# cleared_as: Task 를 내린 방식
COMPLETED = "completed"  # "완료" 버튼
RELEASED = "released"  # "해제" 버튼 (진행 중에 그만둠)
# 업무 이력에서만 쓰는 결과: 완료 / 해제 없이 지나간 Task (다음 날까지 내리지 않은 행)
EXPIRED = "expired"
# 캘린더에서만 쓰는 결과: 위젯에 지금 보이는 (진행 중인) Task
RUNNING = "running"


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    start_at: datetime
    end_at: datetime
    detail: str = ""  # 상세업무 (여러 줄)


@dataclass(frozen=True)
class HistoryEntry:
    """좌패널 업무 이력 한 줄 (result: COMPLETED / RELEASED / EXPIRED)"""

    id: int
    title: str
    detail: str
    start_at: datetime
    end_at: datetime
    result: str


def register(title: str, detail: str, start_at: datetime, end_at: datetime):
    """새 Task 를 기록하고 돌려준다. 저장에 실패하면 None"""
    c = db.conn()
    try:
        with c:
            cur = c.execute(
                "INSERT INTO tasks (title, detail, start_at, end_at, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (
                    title,
                    detail,
                    start_at.strftime(DATETIME_FMT),
                    end_at.strftime(DATETIME_FMT),
                    datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )
    except sqlite3.Error as e:
        print(f"Task 저장 실패: {e}")
        return None
    return Task(cur.lastrowid, title, start_at, end_at, detail)


def update(task_id: int, title: str, detail: str, start_at: datetime, end_at: datetime):
    """ "수정": 그 Task 행을 고치고 고친 Task 를 돌려준다. 저장에 실패하면 None"""
    c = db.conn()
    try:
        with c:
            c.execute(
                "UPDATE tasks SET title = ?, detail = ?, start_at = ?, end_at = ?"
                " WHERE id = ?",
                (
                    title,
                    detail,
                    start_at.strftime(DATETIME_FMT),
                    end_at.strftime(DATETIME_FMT),
                    task_id,
                ),
            )
    except sqlite3.Error as e:
        print(f"Task 수정 실패: {e}")
        return None
    return Task(task_id, title, start_at, end_at, detail)


def clear(task_id: int, kind: str) -> bool:
    """ "완료" / "해제": 내린 시각과 방식(COMPLETED / RELEASED)을 기록한다. 성공 여부를 반환한다."""
    c = db.conn()
    try:
        with c:
            c.execute(
                "UPDATE tasks SET cleared_at = ?, cleared_as = ? WHERE id = ?",
                (
                    datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S"),
                    kind,
                    task_id,
                ),
            )
    except sqlite3.Error as e:
        print(f"Task 내리기 실패: {e}")
        return False
    return True


def latest():
    """가장 최근에 등록한 Task. 없거나, 완료/해제됐거나, 읽지 못하면 None"""
    try:
        row = (
            db.conn()
            .execute(
                "SELECT id, title, detail, start_at, end_at, cleared_at FROM tasks"
                " ORDER BY id DESC LIMIT 1"
            )
            .fetchone()
        )
    except sqlite3.Error as e:
        print(f"Task 불러오기 실패: {e}")
        return None
    if row is None or row["cleared_at"]:
        return None
    try:
        return Task(
            row["id"],
            row["title"],
            datetime.strptime(row["start_at"], DATETIME_FMT).astimezone(),
            datetime.strptime(row["end_at"], DATETIME_FMT).astimezone(),
            row["detail"],
        )
    except ValueError:
        return None


def is_current(task, now: datetime) -> bool:
    """위젯에 표시할 Task 인지.
    시작 날짜가 오늘이 아니고 종료도 지났으면 지난 Task 로 본다.
    (전날 끝난 Task 가 다음 날까지 계속 표시되는 것을 막는다 / 자정을 넘겨 진행 중이면 표시)"""
    if task is None:
        return False
    return task.start_at.date() == now.date() or task.end_at > now


def current_task(now: datetime):
    task = latest()
    return task if is_current(task, now) else None


def history(limit: int, exclude_id=None) -> list:
    """최근 Task 기록(최신 순 limit 개) - 좌패널 업무 이력.
    exclude_id: 위젯에 지금 보이는 Task (이력에는 넣지 않는다). 시각이 깨진 행은 건너뛰고, 읽지 못하면 []"""
    if limit <= 0:
        return []
    try:
        rows = (
            db.conn()
            .execute(
                "SELECT id, title, detail, start_at, end_at, cleared_as FROM tasks"
                " ORDER BY id DESC LIMIT ?",
                (limit + 1,),
            )
            .fetchall()
        )
    except sqlite3.Error as e:
        print(f"Task 이력 불러오기 실패: {e}")
        return []
    entries = [_entry(row) for row in rows if row["id"] != exclude_id]
    return [entry for entry in entries if entry is not None][:limit]


def between(start: datetime, end: datetime, current_id=None) -> list:
    """start <= 시작 < end 인 Task 기록(시작 순) - 캘린더. current_id: 위젯에 지금 보이는 Task (결과 RUNNING).
    시각이 깨진 행은 건너뛰고, 읽지 못하면 []"""
    try:
        rows = (
            db.conn()
            .execute(
                "SELECT id, title, detail, start_at, end_at, cleared_as FROM tasks"
                " WHERE start_at >= ? AND start_at < ? ORDER BY start_at, id",
                (start.strftime(DATETIME_FMT), end.strftime(DATETIME_FMT)),
            )
            .fetchall()
        )
    except sqlite3.Error as e:
        print(f"Task 기록 불러오기 실패: {e}")
        return []
    entries = []
    for row in rows:
        entry = _entry(row, running=row["id"] == current_id)
        if entry is not None:
            entries.append(entry)
    return entries


def _entry(row, running: bool = False):
    """tasks 행 -> HistoryEntry. 시각이 깨졌으면 None.
    결과: 완료 / 해제로 내렸으면 그것, running 이면 RUNNING, 아니면 EXPIRED(내리지 않고 지남)"""
    try:
        start = datetime.strptime(row["start_at"], DATETIME_FMT).astimezone()
        end = datetime.strptime(row["end_at"], DATETIME_FMT).astimezone()
    except (TypeError, ValueError):
        return None
    if row["cleared_as"] in (COMPLETED, RELEASED):
        result = row["cleared_as"]
    else:
        result = RUNNING if running else EXPIRED
    return HistoryEntry(row["id"], row["title"], row["detail"] or "", start, end, result)
