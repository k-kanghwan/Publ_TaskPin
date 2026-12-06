from datetime import date, datetime

from manager import calendar_data as cal
from manager import task_store, todo_store


def dt(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%d %H:%M").astimezone()


def todo(text, **extra) -> dict:
    item = todo_store.new_item(text, extra.pop("page_id", 1))
    item.update(extra)
    return item


def history(id_, start, end, result, title="t", detail=""):
    return task_store.HistoryEntry(id_, title, detail, dt(start), dt(end), result)


# ==================================================
# 날짜
# ==================================================
def test_month_days_start_on_sunday_and_cover_six_weeks():
    days = cal.month_days(2026, 12)  # 2026-12-01 은 화요일
    assert len(days) == 42
    assert days[0] == date(2026, 11, 29)  # 일요일
    assert days[0].weekday() == cal.WEEK_START
    assert date(2026, 12, 31) in days
    assert days[-1] == date(2027, 1, 9)


def test_week_days_and_header():
    days = cal.week_days(date(2026, 12, 5))  # 토요일
    assert days[0] == date(2026, 11, 29) and days[-1] == date(2026, 12, 5)
    assert cal.header_names() == list("일월화수목금토")


def test_shift_month_crosses_year():
    assert cal.shift_month(2026, 12, 1) == (2027, 1)
    assert cal.shift_month(2026, 1, -1) == (2025, 12)
    assert cal.shift_month(2026, 5, -17) == (2024, 12)


def test_range_of():
    start, end = cal.range_of([date(2026, 12, 1), date(2026, 12, 7)])
    assert start == dt("2026-12-01 00:00") and end == dt("2026-12-08 00:00")


# ==================================================
# 항목
# ==================================================
def test_todo_entries_skip_undated_and_separator():
    items = [
        todo("날짜 없음"),
        todo("---"),
        todo("회의 (@2026-12-05 10:00)", tag="red", page_id=2),
        todo("!중요 보고 (@2026-12-06)"),
    ]
    entries = cal.todo_entries(items, {2: "업무"}, dt("2026-12-05 12:00"))
    assert [e.title for e in entries] == ["회의", "중요 보고"]
    meeting, report = entries
    assert meeting.day == date(2026, 12, 5) and meeting.tag == "red"
    assert meeting.page_name == "업무" and meeting.overdue
    assert report.start == dt("2026-12-06 09:00")  # 날짜만이면 09:00
    assert report.important and not report.overdue


def test_todo_entries_use_snooze_and_done():
    snoozed = todo("미룸 (@2026-12-05 10:00)", snooze_until="2026-12-07 08:30")
    done = todo("끝 (@2026-12-01 10:00)", done=True)
    entries = cal.todo_entries([snoozed, done], {}, dt("2026-12-05 12:00"))
    assert entries[0].day == date(2026, 12, 7)
    assert entries[1].done and not entries[1].overdue


def test_task_entries_keep_result():
    entries = cal.task_entries(
        [history(1, "2026-12-05 09:00", "2026-12-05 10:00", task_store.RUNNING, "업무")]
    )
    assert entries[0].kind == cal.TASK and entries[0].result == task_store.RUNNING
    assert entries[0].end == dt("2026-12-05 10:00")


def test_visible_filters():
    now = dt("2026-12-05 12:00")
    entries = cal.todo_entries(
        [todo("a (@2026-12-05)"), todo("b (@2026-12-05)", done=True)], {}, now
    )
    entries += cal.todo_entries(
        [todo("c (@2026-12-05)", done=True)], {}, now, archived=True
    )
    entries += cal.task_entries(
        [history(1, "2026-12-05 09:00", "2026-12-05 10:00", task_store.COMPLETED)]
    )

    def titles(filters):
        return [e.title for e in cal.visible(entries, filters)]

    assert titles(cal.DEFAULT_FILTERS) == ["a", "b", "t"]
    assert titles({**cal.DEFAULT_FILTERS, "archived": True}) == ["a", "b", "c", "t"]
    assert titles({**cal.DEFAULT_FILTERS, "done": False}) == ["a", "t"]
    assert titles({**cal.DEFAULT_FILTERS, "todo": False, "archived": True}) == ["t"]
    assert titles({**cal.DEFAULT_FILTERS, "task": False}) == ["a", "b"]


def test_clean_filters():
    assert cal.clean_filters(None) == cal.DEFAULT_FILTERS
    assert cal.clean_filters({"task": False, "todo": "x", "zzz": 1}) == {
        **cal.DEFAULT_FILTERS,
        "task": False,
    }


def test_by_day_orders_by_time_task_first():
    now = dt("2026-12-05 00:00")
    entries = cal.todo_entries(
        [todo("늦게 (@2026-12-05 15:00)"), todo("같은 시각 (@2026-12-05 09:00)")],
        {},
        now,
    )
    entries += cal.task_entries(
        [
            history(
                1, "2026-12-05 09:00", "2026-12-05 10:00", task_store.COMPLETED, "업무"
            )
        ]
    )
    days = cal.by_day(entries)
    assert [e.title for e in days[date(2026, 12, 5)]] == ["업무", "같은 시각", "늦게"]


def test_today_open():
    items = [
        todo("a (@2026-12-05 10:00)"),
        todo("b (@2026-12-05 11:00)", done=True),
        todo("c (@2026-12-06 10:00)"),
        todo("d"),
    ]
    assert cal.today_open(items, date(2026, 12, 5)) == 1


# ==================================================
# 주간 보기
# ==================================================
def test_week_blocks_split_overlaps():
    days = cal.week_days(date(2026, 12, 2))
    entries = cal.task_entries(
        [
            history(1, "2026-12-02 09:00", "2026-12-02 11:00", task_store.COMPLETED),
            history(2, "2026-12-02 10:00", "2026-12-02 10:30", task_store.RELEASED),
            history(3, "2026-12-02 13:00", "2026-12-02 14:00", task_store.EXPIRED),
        ]
    )
    hours, blocks = cal.week_blocks(entries, days)
    assert hours == cal.WEEK_HOURS
    assert [(b.entry.id, b.col, b.cols) for b in blocks] == [
        (1, 0, 2),
        (2, 1, 2),
        (3, 0, 1),
    ]
    assert blocks[0].day_index == 3  # 수요일 (일요일부터 4번째)
    assert (blocks[0].start_min, blocks[0].end_min) == (540, 660)


def test_week_blocks_widen_hours_and_clip_midnight():
    days = cal.week_days(date(2026, 12, 2))
    entries = cal.task_entries(
        [history(1, "2026-12-02 23:30", "2026-12-03 01:00", task_store.COMPLETED)]
    )
    entries += cal.todo_entries(
        [todo("새벽 (@2026-12-03 05:10)")], {}, dt("2026-12-01 00:00")
    )
    hours, blocks = cal.week_blocks(entries, days)
    assert hours == (5, 24)
    assert (blocks[0].start_min, blocks[0].end_min) == (23 * 60 + 30, 24 * 60)


# ==================================================
# 할 일 추가
# ==================================================
def test_dated_text():
    assert cal.dated_text(" 보고서 ", date(2026, 12, 9)) == "보고서 (@2026-12-09 09:00)"
    assert (
        cal.dated_text("보고서", date(2026, 12, 9), "14:30")
        == "보고서 (@2026-12-09 14:30)"
    )
    # 직접 적은 토큰이 있으면 그대로
    assert cal.dated_text("보고서 (@2026-12-10 08:00)", date(2026, 12, 9)) == (
        "보고서 (@2026-12-10 08:00)"
    )


def test_past_fired():
    now = dt("2026-12-05 12:00")
    past = cal.past_fired(todo("지난 (@2026-12-04 09:00)"), now)
    future = cal.past_fired(todo("다음 (@2026-12-06 09:00)"), now)
    assert past["fired"] == "2026-12-04 09:00"
    assert future["fired"] is None
    assert not todo_store.is_due(past, now)


# ==================================================
# 이어지는 월간 보기 / 페이지 필터
# ==================================================
def test_week_index_and_week_of():
    origin = date(2026, 12, 5)  # 토요일 - 그 주 첫날은 11/29
    assert cal.week_index(origin, date(2026, 11, 29)) == 0
    assert cal.week_index(origin, date(2026, 12, 6)) == 1  # 다음 일요일
    assert cal.week_index(origin, date(2026, 11, 28)) == -1
    assert cal.week_of(origin, 0) == date(2026, 11, 29)
    assert cal.week_of(origin, -5) == date(2026, 10, 25)


def test_month_at_middle_row_and_aligned_months():
    origin = date(2026, 12, 5)
    # 어느 달이든 1일이 든 주에 맞추면 그 달 (1일이 토요일인 달 / 연도 넘김 포함)
    for year, month in [(2026, 12), (2027, 1), (2026, 8), (2025, 11), (2027, 5)]:
        pos = cal.week_index(origin, date(year, month, 1))
        assert cal.month_at(origin, pos) == (year, month)
        assert cal.month_at(origin, pos + 0.4) == (year, month)
    # 반쯤 넘기면 가운데 줄이 다음 달로
    dec = cal.week_index(origin, date(2026, 12, 1))
    assert cal.month_at(origin, dec + 3) == (2027, 1)


def test_in_pages_keeps_tasks():
    now = dt("2026-12-05 12:00")
    entries = cal.todo_entries(
        [todo("a (@2026-12-05)", page_id=1), todo("b (@2026-12-05)", page_id=2)],
        {},
        now,
    )
    entries += cal.todo_entries(
        [todo("c (@2026-12-05)", page_id=2, done=True)], {}, now, archived=True
    )
    entries += cal.task_entries(
        [history(1, "2026-12-05 09:00", "2026-12-05 10:00", task_store.COMPLETED)]
    )
    assert [e.title for e in cal.in_pages(entries, None)] == ["a", "b", "c", "t"]
    assert [e.title for e in cal.in_pages(entries, 2)] == ["b", "c", "t"]
    assert [e.title for e in cal.in_pages(entries, 99)] == ["t"]
