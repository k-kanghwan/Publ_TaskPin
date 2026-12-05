"""TODO 페이지 (SQLite todo_pages 테이블, Qt 없음)

엑셀 시트처럼 페이지마다 독립된 할 일 목록을 둔다. 할 일은 todos.page_id 로 페이지에 속한다.
페이지는 적어도 한 장 있다 (load 가 없으면 만든다 / 마지막 한 장은 지우지 않는다 - TodoPanel).
순서는 position, 이름은 사용자가 바꾼다 (새 페이지는 "페이지 N").
마지막으로 본 페이지는 DB(프로필)마다 기억한다 (db meta - last_page / set_last_page).

맨 앞에는 DB 에 없는 고정 페이지 "미완료"(PENDING_ID)를 보여준다 - 모든 페이지에서 날짜(리마인더)가 있고
아직 하지 않은 할 일을 시각 순으로 모은다 (todo_filter.pending, TodoPanel). 이름 바꾸기 / 옮기기 / 삭제는 없다.
그 다음 고정 페이지 "캘린더"(CALENDAR_ID)는 목록 대신 달력을 보여준다 (manager/calendar_data, TodoPanel).
두 고정 페이지(is_fixed)에는 할 일을 넣을 자리가 없다.
"""

import re
import sqlite3

from manager import db

NAME_PREFIX = "페이지"
NAME_MAX = 20
# 맨 앞 고정 페이지 "미완료" (DB 의 페이지 id 는 1 부터라 겹치지 않는다)
PENDING_ID = -1
PENDING_NAME = "미완료"
PENDING_TIP = "모든 페이지에서 날짜가 있고 아직 하지 않은 할 일"
# 고정 페이지 "캘린더" (미완료 다음) - 날짜가 있는 할 일과 Task 기록을 달력으로 (TodoPanel 의 CalendarPane)
CALENDAR_ID = -2
CALENDAR_NAME = "캘린더"
CALENDAR_TIP = "날짜가 있는 할 일과 Task 기록을 달력으로"
LAST_PAGE_KEY = "todo_page"  # db meta: 마지막으로 본 페이지 id (미완료 페이지 포함)
CALENDAR_FILTER_KEY = "calendar_page"  # db meta: 캘린더 창의 페이지 필터 (없으면 전체)
_NUMBERED_RE = re.compile(rf"{NAME_PREFIX} (\d+)")


def load() -> list:
    """페이지 목록 [{"id", "name"}] (순서대로). 하나도 없으면 첫 페이지를 만든다."""
    c = db.conn()
    try:
        rows = c.execute(
            "SELECT id, name FROM todo_pages ORDER BY position, id"
        ).fetchall()
        if not rows:
            add(f"{NAME_PREFIX} 1")
            rows = c.execute(
                "SELECT id, name FROM todo_pages ORDER BY position, id"
            ).fetchall()
    except sqlite3.Error as e:
        print(f"TODO 페이지 불러오기 실패: {e}")
        return [{"id": 1, "name": f"{NAME_PREFIX} 1"}]
    return [{"id": row["id"], "name": row["name"]} for row in rows]


def last_page():
    """이 DB(프로필)에서 마지막으로 본 페이지 id. 없거나 깨졌으면 None (TodoPanel 이 첫 페이지로)"""
    value = db.get_meta(LAST_PAGE_KEY)
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


def set_last_page(page_id: int) -> None:
    db.set_meta(LAST_PAGE_KEY, str(page_id))


def calendar_filter():
    """이 DB(프로필)에서 캘린더 창의 페이지 필터 페이지 id. 전체 / 없음 / 깨졌으면 None"""
    value = db.get_meta(CALENDAR_FILTER_KEY)
    try:
        return int(value) if value else None
    except ValueError:
        return None


def set_calendar_filter(page_id) -> None:
    """캘린더 창의 페이지 필터를 기억한다 (None = 전체). 페이지 id 는 DB 마다 다르므로 프로필 DB 에 둔다"""
    db.set_meta(CALENDAR_FILTER_KEY, None if page_id is None else str(page_id))


def pending_page() -> dict:
    """페이지 표시 / 넘기기 목록 맨 앞에 붙이는 고정 페이지 (pinned: 끌기 / 이름 바꾸기 / 삭제 없음)"""
    return {
        "id": PENDING_ID,
        "name": PENDING_NAME,
        "pinned": True,
        "icon": "alarm",
        "tip": PENDING_TIP,
    }


def calendar_page() -> dict:
    """미완료 다음에 붙이는 고정 페이지 "캘린더" (목록 대신 달력 - 끌기 / 이름 바꾸기 / 삭제 없음)"""
    return {
        "id": CALENDAR_ID,
        "name": CALENDAR_NAME,
        "pinned": True,
        "icon": "calendar",
        "tip": CALENDAR_TIP,
    }


def is_fixed(page_id) -> bool:
    """DB 에 없는 고정 페이지(미완료 / 캘린더)인지 - 할 일을 넣을 자리가 없다"""
    return isinstance(page_id, int) and page_id < 0


def clean_name(name: str, fallback: str) -> str:
    """앞뒤 공백을 빼고 NAME_MAX 자로 자른다. 비면 fallback"""
    name = " ".join(name.split())[:NAME_MAX]
    return name or fallback


def next_name(pages: list) -> str:
    """새 페이지 이름: "페이지 N" (지금 있는 "페이지 숫자" 중 가장 큰 수 + 1)"""
    numbers = [
        int(match.group(1))
        for match in (_NUMBERED_RE.fullmatch(page["name"]) for page in pages)
        if match
    ]
    return f"{NAME_PREFIX} {max(numbers, default=0) + 1}"


def add(name: str):
    """맨 뒤에 페이지를 만들고 {"id", "name"} 을 돌려준다. 실패하면 None"""
    c = db.conn()
    try:
        with c:
            position = c.execute(
                "SELECT COALESCE(MAX(position), -1) + 1 FROM todo_pages"
            ).fetchone()[0]
            cursor = c.execute(
                "INSERT INTO todo_pages (name, position) VALUES (?, ?)",
                (name, position),
            )
    except sqlite3.Error as e:
        print(f"TODO 페이지 추가 실패: {e}")
        return None
    return {"id": cursor.lastrowid, "name": name}


def rename(page_id: int, name: str) -> None:
    c = db.conn()
    try:
        with c:
            c.execute("UPDATE todo_pages SET name = ? WHERE id = ?", (name, page_id))
    except sqlite3.Error as e:
        print(f"TODO 페이지 이름 변경 실패: {e}")


def moved(ids: list, page_id: int, index: int) -> list:
    """page_id 를 빼서 index 자리(0 ~ 마지막으로 자름)에 넣은 새 순서 (칩 드래그 / 앞·뒤로 옮기기)"""
    order = [other for other in ids if other != page_id]
    if len(order) == len(ids):
        return list(ids)
    order.insert(min(max(0, index), len(order)), page_id)
    return order


def reorder(ids: list) -> None:
    """ids 순서대로 position 을 다시 매긴다."""
    c = db.conn()
    try:
        with c:
            c.executemany(
                "UPDATE todo_pages SET position = ? WHERE id = ?",
                [(position, page_id) for position, page_id in enumerate(ids)],
            )
    except sqlite3.Error as e:
        print(f"TODO 페이지 순서 저장 실패: {e}")


def remove(page_id: int) -> None:
    """페이지만 지운다. 그 페이지의 할 일은 부르는 쪽(TodoPanel)이 먼저 삭제 이력으로 옮긴다.
    (보관한 할 일은 page_id 를 그대로 둔다 - 보관 항목 내보내기는 페이지를 보지 않는다)"""
    c = db.conn()
    try:
        with c:
            c.execute("DELETE FROM todo_pages WHERE id = ?", (page_id,))
    except sqlite3.Error as e:
        print(f"TODO 페이지 삭제 실패: {e}")


def restore(pages: list) -> None:
    """페이지를 pages([{"id", "name"}] 순서대로)와 똑같이 맞춘다 - 되돌리기 / 다시 실행 (manager/todo_undo).
    지운 페이지는 같은 id 로 다시 넣고, pages 에 없는 페이지는 지우고, 이름 / 순서를 맞춘다.
    (AUTOINCREMENT 는 지운 id 를 다시 매기지 않으므로 같은 id 로 넣어도 겹치지 않는다)"""
    wanted = [page["id"] for page in pages]
    c = db.conn()
    try:
        with c:
            existing = [row[0] for row in c.execute("SELECT id FROM todo_pages")]
            c.executemany(
                "DELETE FROM todo_pages WHERE id = ?",
                [(page_id,) for page_id in existing if page_id not in wanted],
            )
            c.executemany(
                "INSERT INTO todo_pages (id, name, position) VALUES (?, ?, ?)"
                " ON CONFLICT(id) DO UPDATE SET"
                " name = excluded.name, position = excluded.position",
                [
                    (page["id"], page["name"], position)
                    for position, page in enumerate(pages)
                ],
            )
    except sqlite3.Error as e:
        print(f"TODO 페이지 되돌리기 실패: {e}")
