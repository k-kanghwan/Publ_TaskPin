import sqlite3

from manager import db, todo_pages, todo_store


def test_first_page_comes_from_migration(temp_db):
    assert todo_pages.load() == [{"id": 1, "name": "페이지 1"}]


def test_add_rename_reorder_remove(temp_db):
    second = todo_pages.add("업무")
    third = todo_pages.add("개인")
    assert [page["name"] for page in todo_pages.load()] == ["페이지 1", "업무", "개인"]

    todo_pages.rename(second["id"], "회사")
    todo_pages.reorder([third["id"], 1, second["id"]])
    assert [page["name"] for page in todo_pages.load()] == ["개인", "페이지 1", "회사"]

    todo_pages.remove(third["id"])
    assert [page["id"] for page in todo_pages.load()] == [1, second["id"]]


def test_moved():
    ids = [1, 2, 3, 4]
    assert todo_pages.moved(ids, 1, 2) == [2, 3, 1, 4]  # 앞 -> 뒤
    assert todo_pages.moved(ids, 4, 0) == [4, 1, 2, 3]  # 뒤 -> 앞
    assert todo_pages.moved(ids, 3, 2) == ids  # 같은 자리
    assert todo_pages.moved(ids, 2, 99) == [1, 3, 4, 2]  # 범위 밖은 끝으로
    assert todo_pages.moved(ids, 3, -5) == [3, 1, 2, 4]
    assert todo_pages.moved(ids, 9, 0) == ids  # 없는 페이지는 그대로
    assert ids == [1, 2, 3, 4]  # 원래 목록은 그대로


def test_load_recreates_a_page_when_empty(temp_db):
    todo_pages.remove(1)
    pages = todo_pages.load()
    assert [page["name"] for page in pages] == ["페이지 1"]


def test_next_name_and_clean_name():
    pages = [{"name": "페이지 1"}, {"name": "업무"}, {"name": "페이지 7"}]
    assert todo_pages.next_name(pages) == "페이지 8"
    assert todo_pages.next_name([{"name": "업무"}]) == "페이지 1"
    assert todo_pages.clean_name("  회의   준비 ", "x") == "회의 준비"
    assert todo_pages.clean_name("   ", "x") == "x"
    assert len(todo_pages.clean_name("가" * 50, "x")) == todo_pages.NAME_MAX


def test_page_id_roundtrip(temp_db):
    page = todo_pages.add("업무")
    items = [todo_store.new_item("a"), todo_store.new_item("b", page["id"])]
    todo_store.save_todos(items)
    assert [item["page_id"] for item in todo_store.load_todos()] == [1, page["id"]]


def test_migrate_v8_puts_todos_on_first_page(tmp_path):
    path = tmp_path / "v8.db"
    with sqlite3.connect(path) as c:
        c.executescript(
            "".join(script for version, script in db._MIGRATIONS if version <= 8)
        )
        c.execute(
            "INSERT INTO todos (id, text, done, position) VALUES ('x', 'old', 0, 0)"
        )
    c.close()

    db.connect(str(path))
    try:
        assert db.conn().execute("PRAGMA user_version").fetchone()[0] >= 9
        assert [item["page_id"] for item in todo_store.load_todos()] == [1]
        assert todo_pages.load() == [{"id": 1, "name": "페이지 1"}]
    finally:
        db.close()


def test_pending_page_is_pinned_and_not_a_db_id(temp_db):
    page = todo_pages.pending_page()
    assert page["id"] == todo_pages.PENDING_ID
    assert page["name"] == todo_pages.PENDING_NAME
    assert page["pinned"] is True
    # DB 의 페이지 id 와 겹치지 않는다
    assert all(p["id"] != todo_pages.PENDING_ID for p in todo_pages.load())
    assert todo_pages.add("새 페이지")["id"] > 0


def test_last_page_is_kept_in_db(temp_db):
    assert todo_pages.last_page() is None
    todo_pages.set_last_page(todo_pages.PENDING_ID)  # 고정 페이지 "미완료"도 기억한다
    assert todo_pages.last_page() == todo_pages.PENDING_ID
    db.set_meta(todo_pages.LAST_PAGE_KEY, "깨진 값")
    assert todo_pages.last_page() is None


def test_restore_brings_back_ids_names_and_order(temp_db):
    second = todo_pages.add("업무")
    third = todo_pages.add("개인")
    before = todo_pages.load()
    todo_pages.remove(second["id"])
    todo_pages.rename(third["id"], "바뀜")
    extra = todo_pages.add("새 페이지")

    todo_pages.restore(before)
    assert todo_pages.load() == before  # 지운 페이지는 같은 id 로, 더한 페이지는 빠짐
    assert extra["id"] not in [page["id"] for page in todo_pages.load()]
    todo_pages.restore(before[::-1])
    assert [p["id"] for p in todo_pages.load()] == [p["id"] for p in before[::-1]]


def test_fixed_pages():
    pending = todo_pages.pending_page()
    calendar = todo_pages.calendar_page()
    assert pending["pinned"] and calendar["pinned"]
    assert (pending["icon"], calendar["icon"]) == ("alarm", "calendar")
    assert calendar["id"] == todo_pages.CALENDAR_ID != todo_pages.PENDING_ID
    assert todo_pages.is_fixed(todo_pages.PENDING_ID)
    assert todo_pages.is_fixed(todo_pages.CALENDAR_ID)
    assert not todo_pages.is_fixed(1)
    assert not todo_pages.is_fixed(None)


def test_calendar_filter_meta(temp_db):
    assert todo_pages.calendar_filter() is None
    todo_pages.set_calendar_filter(3)
    assert todo_pages.calendar_filter() == 3
    todo_pages.set_calendar_filter(None)
    assert todo_pages.calendar_filter() is None
    db.set_meta(todo_pages.CALENDAR_FILTER_KEY, "깨짐")
    assert todo_pages.calendar_filter() is None
