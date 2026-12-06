---
title: 정보 · 라이선스
---

# 정보 · 라이선스

<p class="tp-lead">Task알림 {{ version }}의 라이선스와 함께 배포되는 오픈 소스 구성 요소입니다.</p>

## Task알림 {#app}

- 버전: {{ version }}
- 저작권: © 2026 k___kang
- 라이선스: MIT License

Task 영역을 우클릭해 **정보**를 누르면 앱에서도 버전을 확인할 수 있습니다.

??? note "MIT License 전문"

    ```text
    MIT License

    Copyright (c) 2026 k___kang

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.
    ```

## 개인정보 {#privacy}

Task알림은 사용자의 정보를 수집하거나 인터넷으로 보내지 않습니다. 할 일, Task 기록, 설정은 모두 이 PC의 [데이터 폴더](data.md#location)에만 저장됩니다. 도움말도 설치 폴더에 들어 있는 파일을 열어 보여 줍니다.

## 오픈 소스 구성 요소 {#third-party}

Task알림은 아래 오픈 소스 구성 요소와 함께 배포됩니다.

| 구성 요소 | 라이선스 | 용도 |
| --- | --- | --- |
| [Qt for Python (PySide6)](https://www.qt.io/qt-for-python) / [Qt](https://www.qt.io/) | LGPL v3 | 화면, 창, 트레이 |
| [Python](https://www.python.org/) | PSF License | 실행 환경 |
| [Nuitka](https://nuitka.net/) | Apache License 2.0 | 실행 파일 만들기 |
| [SQLite](https://www.sqlite.org/) | Public Domain | 할 일·Task 저장 |
| [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/) | MIT License | 이 도움말 |

- Qt 라이브러리는 설치 폴더 안에 별도 파일로 들어 있으며, LGPL v3에 따라 사용자가 다른 버전으로 바꿔 쓸 수 있습니다.
- 각 구성 요소의 라이선스 전문은 위 링크의 공식 사이트에서 볼 수 있습니다.
