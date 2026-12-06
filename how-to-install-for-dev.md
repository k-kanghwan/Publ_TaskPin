# 배포 파일 만들기 (개발자용)

배포 파일은 **설치본(`dist/TaskPin-<버전>-setup.exe`) 하나**다. 사용자 도움말(`docs/` → `build/help`)을 만들고, Nuitka로 exe 폴더를 빌드한 뒤(도움말 폴더가 함께 들어감), 그 폴더를 Inno Setup으로 묶는다. 이 과정은 `python tools/build_installer.py` 한 줄로 끝난다(2단계).

## 0. 준비 (처음 한 번만)

```powershell
pip install -r requirements-dev.txt     # PySide6, pytest, nuitka, watchfiles, mkdocs-material
```

- **Inno Setup 6**: 사용자 단위로 설치하면 `%LOCALAPPDATA%\Programs\Inno Setup 6`에, 관리자 권한으로 설치하면 `C:\Program Files (x86)\Inno Setup 6`에 들어간다. `ISCC.exe`는 PATH에 등록되지 않으므로 아래에서는 전체 경로로 실행한다.
- **C 컴파일러**: Nuitka가 처음 빌드할 때 MinGW 등을 내려받는다. `--assume-yes-for-downloads` 옵션이 있어서 묻지 않고 진행한다.

## 1. 버전 올리기 (새 버전을 낼 때)

루트의 `version.py` 한 곳만 고친다. 앱 안의 `VERSION`과 Nuitka `--product-version`이 모두 이 값을 쓴다.

```python
VERSION = "0.1.0"
```

설치본 버전은 빌드된 exe에서 자동으로 읽어 오므로 `installer/TaskPin.iss`는 고치지 않는다. 빌드 스크립트도 이 값으로 결과 파일 이름을 확인한다.

## 2. 한 번에 만들기 (빌드 스크립트)

```powershell
pytest
python tools/build_installer.py
```

- 도움말 빌드(`tools/build_docs.py --strict`) → Nuitka 빌드 → ISCC 컴파일 → `dist\TaskPin-<버전>-setup.exe` 생성 확인을 차례로 실행하고, 마지막에 설치본 경로·크기·걸린 시간을 출력한다.
- `ISCC.exe`는 PATH → `%LOCALAPPDATA%\Programs\Inno Setup 6` → `C:\Program Files (x86)\Inno Setup 6` → `C:\Program Files\Inno Setup 6` 순서로 찾는다.
- nuitka 패키지나 `ISCC.exe`가 없으면 빌드를 시작하기 전에 설치 방법을 안내하고 멈춘다. 중간 단계가 실패하면 그 자리에서 멈춘다.
- 테스트(`pytest`)는 스크립트에 들어 있지 않으므로 먼저 따로 실행한다.

단계별로 확인하고 싶을 때는 아래 3·4단계처럼 손으로 실행한다.

## 3. 수동으로 만들기: 테스트 → 도움말 → exe 빌드

```powershell
pytest
python tools/build_docs.py --strict
python -m nuitka TaskPin.py
```

- 도움말을 먼저 만들어야 한다. Nuitka가 `build\help` 폴더를 설치 폴더의 `help\`로 넣는다(없으면 빌드가 실패한다).
- 도움말만 미리 보려면 `python tools/build_docs.py --serve`를 실행하고 브라우저에서 안내된 주소를 연다.

- 빌드 옵션(standalone, pyside6 플러그인, 콘솔 숨김, 아이콘, exe 이름)은 `TaskPin.py`의 `# nuitka-project:` 주석에 모두 들어 있어서 추가 인자가 필요 없다.
- 결과: `build\TaskPin.dist\Task알림.exe`. exe 하나가 아니라 폴더 전체가 실행 단위다.
- 이 단계에서 `build\TaskPin.dist\Task알림.exe`를 직접 실행해 트레이 아이콘과 위젯이 뜨는지 확인한다.

## 4. 수동으로 만들기: 설치본

```powershell
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" installer\TaskPin.iss
```

- Inno Setup을 관리자 권한으로 설치했다면 `& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\TaskPin.iss`로 실행한다.
- 성공하면 마지막에 `Successful compile`이 출력된다.
- 결과: `dist\TaskPin-<버전>-setup.exe`. 배포할 파일은 이것이다.

## 설치본 동작

- 관리자 권한 없이 사용자 단위로 `%LOCALAPPDATA%\Programs\TaskPin`에 설치된다.
- 앱이 실행 중이면 설치 프로그램이 앱에 종료를 요청하고(단일 인스턴스 파이프에 `quit`), 끝날 때까지 최대 10초 기다린 뒤 설치하고, 설치가 끝나면 앱을 다시 실행한다. 0.1.40 이하 앱은 이 요청을 모르므로 트레이에서 직접 종료하라고 안내한다. 제거도 같은 방법으로 앱을 종료한다.
- 제거하면 자동 실행 레지스트리 값(`HKCU\...\Run\TaskPin`)만 지우고, 사용자 데이터(`%APPDATA%\TaskPin`)는 남긴다.

## 참고

- 앱 아이콘 SVG(`ico/01_original_navy-coral/icon.svg`)를 고쳤다면 빌드 전에 `python tools/make_ico.py`로 같은 폴더의 `icon.ico`를 다시 만든다.
- 같은 버전으로 다시 빌드하면 `build/`와 `dist/`의 결과물을 덮어쓴다.
- Inno Setup 6.7 이상은 컴파일러가 "Non-commercial use only"로 표시된다. 상업적으로 배포하려면 라이선스를 확인해야 한다.
