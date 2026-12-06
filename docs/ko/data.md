---
title: 데이터 위치 · 백업
---

# 데이터 위치 · 백업

<p class="tp-lead">Task알림의 할 일과 설정은 모두 이 PC 안에만 저장됩니다. 인터넷으로 어디에도 보내지 않습니다.</p>

## 저장 위치 {#location}

모든 데이터는 아래 폴더에 있습니다. 파일 탐색기 주소 표시줄에 그대로 붙여넣으면 열립니다.

```text
%APPDATA%\TaskPin
```

| 파일 | 들어 있는 것 |
| --- | --- |
| `config.json` | 모든 설정 (테마, 색, 단축키, 상용구, 태그, 위젯 위치·크기, 사용자 이름 등) |
| `profiles\<프로필 이름>.db` | 프로필마다 하나: 할 일, 페이지, 삭제 이력, 보관 항목, Task 기록 |

- 프로필 폴더는 설정 **Application → 데이터 → 프로필 폴더**의 **폴더 열기**로도 열 수 있습니다.
- 프로그램이 설치되는 폴더(`%LOCALAPPDATA%\Programs\TaskPin`)와는 다른 곳이라, 업데이트하거나 제거해도 데이터는 남습니다.

## 백업하기 {#backup}

1. 트레이 아이콘을 우클릭해 **프로그램 종료**를 누릅니다.
2. `%APPDATA%\TaskPin` 폴더를 통째로 다른 곳에 복사합니다.

일부만 백업하려면 아래 방법도 있습니다.

- 할 일만: [할 일 내보내기](import-export.md#export)로 Markdown 파일 저장
- 설정만: [설정 내보내기](import-export.md#settings-file)
- 프로필 하나만: `profiles` 폴더의 프로필 파일 복사

## 다른 PC로 옮기기 {#move}

1. 옮길 PC에 Task알림을 설치하고 한 번 실행한 뒤 종료합니다.
2. 원래 PC의 `%APPDATA%\TaskPin` 폴더 내용을 새 PC의 같은 폴더에 덮어씁니다.
3. Task알림을 실행합니다.

## 완전히 지우기 {#remove-all}

앱을 [제거](start.md#uninstall)한 뒤 `%APPDATA%\TaskPin` 폴더를 지웁니다. 지운 데이터는 되돌릴 수 없습니다.
