---
title: 처음 화면
---

<div class="tp-hero" markdown>

# Task알림 도움말

지금 하고 있는 업무의 남은시간과 할 일 목록을 바탕화면 위젯 하나에서 함께 관리합니다.

<span class="tp-badge">버전 {{ version }}</span>

</div>

Task알림은 Windows 바탕화면에 떠 있는 작은 위젯입니다. 한 번에 한 가지 업무(**Task**)의 시작·종료 시각과 남은시간을 보여 주고, 그 옆에서 할 일 목록을 페이지별로 관리합니다. 할 일에 날짜와 시각을 붙여 두면 그 시각에 알림이 뜹니다.

## 할 수 있는 일 {#features}

<div class="grid cards" markdown>

-   :material-timer-outline:{ .lg .middle } **Task 시간 관리**

    ---

    업무명과 소요 시간을 정하면 종료까지 남은시간을 보여 주고, 종료 시각에 알려 줍니다.

    [:octicons-arrow-right-24: Task](task.md)

-   :material-checkbox-marked-outline:{ .lg .middle } **할 일 목록**

    ---

    하위 할 일, 태그, 구분선, 드래그로 옮기기, 키보드만으로 다루기까지 지원합니다.

    [:octicons-arrow-right-24: 할 일](todo.md)

-   :material-bell-ring-outline:{ .lg .middle } **리마인더 알림**

    ---

    할 일에 `(@`를 입력하면 날짜와 시각을 고르는 창이 뜹니다. 그 시각에 알림 창이 뜹니다.

    [:octicons-arrow-right-24: 리마인더](todo.md#reminder)

-   :material-book-open-page-variant-outline:{ .lg .middle } **페이지**

    ---

    엑셀 시트처럼 할 일을 페이지로 나눕니다. 미완료 페이지에서 날짜가 있는 할 일을 한눈에 봅니다.

    [:octicons-arrow-right-24: 페이지](pages.md)

-   :material-calendar-month-outline:{ .lg .middle } **캘린더**

    ---

    날짜가 있는 할 일과 지난 Task 기록을 월간·주간 달력으로 봅니다.

    [:octicons-arrow-right-24: 캘린더](calendar.md)

-   :material-account-switch-outline:{ .lg .middle } **프로필**

    ---

    업무용·개인용처럼 할 일과 Task 기록을 따로 두고 바꿔 가며 씁니다.

    [:octicons-arrow-right-24: 프로필](profiles.md)

</div>

## 화면 구성 {#layout}

위젯은 두 영역으로 나뉩니다. 세로 모드에서는 위아래로, 가로 모드에서는 왼쪽·오른쪽으로 놓입니다.

| 영역 | 들어 있는 것 |
| --- | --- |
| **Task 영역** | 사용자 이름, 투명도 슬라이더, 현재시간, 남은시간, 시작·종료 시각, 상세 업무, 업무명, [등록] [수정] [완료] 버튼 |
| **할 일 영역** | 페이지 탭, 할 일 목록, 할 일 입력칸, 캘린더 버튼 |

- 세로 모드에서는 현재시간·남은시간 아래에 할 일 목록이 있고, 맨 아래에 Task 버튼이 있습니다.
- 가로 모드에서는 왼쪽이 Task 영역, 오른쪽이 할 일 영역입니다. 가로 모드에서는 Task 영역에 지난 업무 이력도 보입니다.
- 위젯에서 마우스 오른쪽 버튼을 누르면 메뉴가 뜹니다. **Task 영역**과 **할 일 영역**의 메뉴가 서로 다릅니다.

## 빠르게 시작하기 {#quick-start}

1. 작업 표시줄 오른쪽 트레이에 Task알림 아이콘이 있는지 확인합니다. 위젯이 보이지 않으면 아이콘을 누릅니다.
2. ++e++ 키나 **[등록]** 버튼을 눌러 지금 할 업무명과 소요 시간을 정합니다. → [Task 등록하기](task.md#register)
3. ++a++ 키를 누르거나 할 일 입력칸을 눌러 할 일을 적고 ++enter++를 누릅니다. → [할 일 추가하기](todo.md#add)
4. 알림을 받고 싶은 할 일에는 `(@`를 입력해 날짜와 시각을 고릅니다. → [리마인더](todo.md#reminder)
5. ++ctrl+comma++로 설정을 열어 색과 글자 크기를 바꿉니다. → [설정](settings.md)

!!! tip "도움말을 다시 열려면"
    위젯을 누른 상태에서 ++f1++을 누르거나, Task 영역을 우클릭해 **도움말**을 누릅니다. 설정창에서는 왼쪽 아래 **도움말**을 누르면 지금 보고 있는 탭의 설명이 열립니다.
