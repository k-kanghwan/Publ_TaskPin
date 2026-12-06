"""캘린더 데이터 (Qt 없음) - 별도 창(ui/calendar_window)과 TODO 고정 페이지 "캘린더"(TodoPanel)가 함께 쓴다.

- 할 일은 리마인더 시각(todo_store.due_at, 미룬 시각 우선 - 행에 보이는 시각)의 날짜에 놓는다.
  날짜가 없는 할 일과 구분선은 넣지 않는다. 하위 항목도 날짜가 있으면 넣는다.
- Task 는 시작 시각의 날짜에 놓는다 (task_store.between - 결과 완료 / 해제 / 지남 / 진행 중).
- 주는 WEEK_START(일요일)부터, 월간 보기는 늘 6주(42일)다.
- 창의 월간 보기는 주 줄을 끝없이 잇는다 (이전 달과 지금 달이 이어짐): 기준 주(origin)부터 맨 윗줄까지의 주 수
  pos(소수)로 자리를 나타내고, 보이는 달은 가운데 줄의 달이다 (week_index / week_of / month_at).
"""

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from manager import task_store, todo_store

WEEK_START = 6  # date.weekday() 기준 주의 첫날 (월 0 ... 일 6) - 한국 달력처럼 일요일
WEEKDAY_NAMES = "월화수목금토일"  # date.weekday() 순
MONTH_DAYS = 42  # 월간 보기 6주
VISIBLE_WEEKS = 6  # 월간 보기에 한 번에 보이는 주 줄

TODO = "todo"
TASK = "task"

# 보이기 토글 (설정 calendar_filters - 창과 페이지가 함께 씀)
FILTER_KEYS = ("task", "todo", "done", "archived")
DEFAULT_FILTERS = {"task": True, "todo": True, "done": True, "archived": False}

DAY_MINUTES = 24 * 60
WEEK_HOURS = (7, 22)  # 주간 보기 기본 시간 축 (밖의 항목이 있으면 넓힌다)
MIN_BLOCK_MINUTES = 15  # 주간 보기 Task 블록 최소 높이


@dataclass(frozen=True)
class Entry:
    """캘린더 한 칸에 놓이는 항목 (할 일 / Task)"""

    kind: str  # TODO / TASK
    id: object  # 할 일 id(str) / Task id(int)
    day: date
    start: datetime
    title: str  # 할 일: 토큰과 중요 표시(!)를 뺀 본문 / Task: 업무명
    end: datetime | None = None  # Task 만
    detail: str = ""  # Task 상세 업무
    done: bool = False  # 할 일 완료 / Task 완료
    archived: bool = False  # "완료 항목 정리"로 보관한 할 일
    result: str = ""  # Task 결과 (task_store.COMPLETED / RELEASED / EXPIRED / RUNNING)
    tag: str | None = None
    page_id: int | None = None
    page_name: str = ""
    overdue: bool = False  # 하지 않은 채 시각이 지난 할 일
    important: bool = False  # 중요 항목 (본문이 ! 로 시작)


# ==================================================
# 날짜
# ==================================================
def week_start(day: date) -> date:
    """day 가 들어 있는 주의 첫날 (WEEK_START)"""
    return day - timedelta(days=(day.weekday() - WEEK_START) % 7)


def month_days(year: int, month: int) -> list:
    """월간 보기 42일: 그달 1일이 든 주의 첫날부터 6주"""
    start = week_start(date(year, month, 1))
    return [start + timedelta(days=i) for i in range(MONTH_DAYS)]


def week_days(day: date) -> list:
    """day 가 든 주 7일"""
    start = week_start(day)
    return [start + timedelta(days=i) for i in range(7)]


def week_index(origin: date, day: date) -> int:
    """origin 이 든 주부터 day 가 든 주까지 몇 주인지 (앞이면 음수) - 이어지는 월간 보기의 줄 번호"""
    return (week_start(day) - week_start(origin)).days // 7


def week_of(origin: date, index: int) -> date:
    """origin 이 든 주에서 index 주 뒤 주의 첫날"""
    return week_start(origin) + timedelta(weeks=index)


def month_at(origin: date, pos: float) -> tuple:
    """맨 윗줄이 pos(주, 소수)일 때 보이는 달 (연, 월): 가운데 줄의 주 가운데 날(첫날 + 3일)이 든 달.
    pos 를 어느 달 1일이 든 주에 맞추면 늘 그 달이다 (그 주부터 세 번째 주는 모두 그 달 안)."""
    row = math.floor(pos + VISIBLE_WEEKS / 2 - 0.5)
    middle = week_of(origin, row) + timedelta(days=3)
    return middle.year, middle.month


def range_of(days: list) -> tuple:
    """days 를 덮는 [시작, 끝) 시각 (task_store.between 용, 로컬 시간대)"""
    return (
        datetime.combine(days[0], time()).astimezone(),
        datetime.combine(days[-1] + timedelta(days=1), time()).astimezone(),
    )


def shift_month(year: int, month: int, step: int) -> tuple:
    """(year, month) 에서 step 달 앞 / 뒤"""
    index = year * 12 + (month - 1) + step
    return index // 12, index % 12 + 1


def weekday_name(day: date) -> str:
    return WEEKDAY_NAMES[day.weekday()]


def header_names() -> list:
    """요일 머리줄 (WEEK_START 부터)"""
    return [WEEKDAY_NAMES[(WEEK_START + i) % 7] for i in range(7)]


# ==================================================
# 항목
# ==================================================
def todo_entries(items: list, page_names: dict, now: datetime, archived=False) -> list:
    """날짜가 있는 할 일 -> Entry (items 순서). 구분선 / 날짜 없는 할 일은 뺀다.
    archived: 보관한 할 일(todo_store.load_archived)이면 True"""
    entries = []
    for item in items:
        text = item.get("text", "")
        if todo_store.is_separator(text):
            continue
        due = todo_store.due_at(item)
        if due is None:
            continue
        done = bool(item.get("done"))
        page_id = item.get("page_id")
        entries.append(
            Entry(
                TODO,
                item["id"],
                due.date(),
                due,
                todo_store.display_body(text),
                done=done,
                archived=archived,
                tag=item.get("tag"),
                page_id=page_id,
                page_name=page_names.get(page_id, ""),
                overdue=not done and not archived and due < now,
                important=todo_store.is_important(text),
            )
        )
    return entries


def task_entries(history: list) -> list:
    """task_store.HistoryEntry -> Entry (결과는 그대로 - 진행 중이면 RUNNING)"""
    return [
        Entry(
            TASK,
            entry.id,
            entry.start_at.date(),
            entry.start_at,
            entry.title,
            end=entry.end_at,
            detail=entry.detail,
            done=entry.result == task_store.COMPLETED,
            result=entry.result,
        )
        for entry in history
    ]


def clean_filters(value) -> dict:
    """설정의 보이기 토글을 알려진 키 / bool 로 (깨진 값은 기본값)"""
    value = value if isinstance(value, dict) else {}
    return {
        key: value[key] if isinstance(value.get(key), bool) else default
        for key, default in DEFAULT_FILTERS.items()
    }


def visible(entries: list, filters: dict) -> list:
    """보이기 토글로 거른다: Task / 할 일 / 완료(완료한 할 일) / 보관(보관한 할 일)"""
    filters = clean_filters(filters)
    result = []
    for entry in entries:
        if entry.kind == TASK:
            if filters["task"]:
                result.append(entry)
            continue
        if not filters["todo"]:
            continue
        if entry.archived and not filters["archived"]:
            continue
        if entry.done and not entry.archived and not filters["done"]:
            continue
        result.append(entry)
    return result


def in_pages(entries: list, page_id) -> list:
    """페이지 필터: page_id 페이지의 할 일만 남긴다 (Task 는 페이지가 없어 늘 남김). None 이면 그대로"""
    if page_id is None:
        return list(entries)
    return [e for e in entries if e.kind == TASK or e.page_id == page_id]


def in_days(entries: list, days: list) -> list:
    first, last = days[0], days[-1]
    return [entry for entry in entries if first <= entry.day <= last]


def _order(entry: Entry):
    # 같은 시각이면 Task 먼저, 보관 / 완료한 할 일은 뒤로
    return (entry.start, entry.kind != TASK, entry.archived, entry.done)


def by_day(entries: list) -> dict:
    """{날짜: [Entry]} - 날짜마다 시각 순 (같은 시각이면 Task 먼저)"""
    days = {}
    for entry in sorted(entries, key=_order):
        days.setdefault(entry.day, []).append(entry)
    return days


def today_open(items: list, today: date) -> int:
    """오늘이 날짜인 하지 않은 할 일 수 (고정 페이지 "캘린더" 칩의 수)"""
    count = 0
    for item in items:
        if item.get("done") or todo_store.is_separator(item.get("text", "")):
            continue
        due = todo_store.due_at(item)
        if due is not None and due.date() == today:
            count += 1
    return count


# ==================================================
# 주간 보기 (Task 시간 블록)
# ==================================================
@dataclass(frozen=True)
class Block:
    entry: Entry
    day_index: int  # days 안의 열
    start_min: int  # 그날 0시부터 분
    end_min: int
    col: int  # 겹치는 블록끼리 나눈 칸
    cols: int


def _minutes(moment: datetime) -> int:
    return moment.hour * 60 + moment.minute


def week_blocks(entries: list, days: list, hours=WEEK_HOURS) -> tuple:
    """주간 보기 배치. (시간 축 (시작 시, 끝 시), [Block]) - Task 만 블록이 된다.
    자정을 넘긴 Task 는 그날 끝(24시)까지만 그린다. 겹치는 블록은 칸을 나눈다.
    시간 축은 hours 를 기본으로, 밖에 있는 Task / 할 일이 있으면 넓힌다."""
    index = {day: i for i, day in enumerate(days)}
    lo, hi = hours
    spans = {}  # day_index -> [(start, end, entry)]
    for entry in entries:
        if entry.day not in index:
            continue
        start = _minutes(entry.start)
        if entry.kind != TASK:
            lo = min(lo, start // 60)
            hi = max(hi, min(24, start // 60 + 1))
            continue
        end = (
            _minutes(entry.end)
            if entry.end and entry.end.date() == entry.day
            else DAY_MINUTES
        )
        end = min(DAY_MINUTES, max(end, start + MIN_BLOCK_MINUTES))
        lo = min(lo, start // 60)
        hi = max(hi, -(-end // 60))
        spans.setdefault(index[entry.day], []).append((start, end, entry))

    blocks = []
    for day_index, items in spans.items():
        items.sort(key=lambda s: (s[0], s[1]))
        cluster, cluster_end, col_ends = [], -1, []
        for start, end, entry in items:
            if cluster and start >= cluster_end:  # 앞 묶음과 겹치지 않음 - 칸 수 확정
                blocks += _close_cluster(cluster, len(col_ends), day_index)
                cluster, cluster_end, col_ends = [], -1, []
            col = next((i for i, last in enumerate(col_ends) if last <= start), None)
            if col is None:
                col = len(col_ends)
                col_ends.append(end)
            else:
                col_ends[col] = end
            cluster.append((start, end, entry, col))
            cluster_end = max(cluster_end, end)
        blocks += _close_cluster(cluster, len(col_ends), day_index)
    blocks.sort(key=lambda b: (b.day_index, b.start_min, b.col))
    return (max(0, lo), min(24, hi)), blocks


def _close_cluster(cluster, cols, day_index) -> list:
    return [
        Block(entry, day_index, start, end, col, cols)
        for start, end, entry, col in cluster
    ]


# ==================================================
# 캘린더에서 할 일 추가
# ==================================================
def dated_text(text: str, day: date, at: str | None = None) -> str:
    """본문에 리마인더 토큰이 없으면 day 의 at(HH:MM, 기본 09:00) 토큰을 붙인다. 있으면 그대로 (직접 적은 시각 우선)"""
    text = text.strip()
    if todo_store.REMINDER_RE.search(text):
        return text
    return f"{text} (@{day:%Y-%m-%d} {at or todo_store.DEFAULT_REMIND_TIME})"


def past_fired(item: dict, now: datetime) -> dict:
    """시각이 이미 지난 할 일은 알린 것으로 친다 (추가하자마자 알림 팝업이 뜨지 않게 - 지연 표시는 그대로)"""
    due = todo_store.due_at(item)
    if due is not None and due <= now:
        item["fired"] = todo_store.due_key(due)
    return item
