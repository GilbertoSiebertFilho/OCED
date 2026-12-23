@echo off
rem OCED - Olds College Extract Data: start the app (it opens in the browser at http://localhost:8502).
rem It listens on this computer only (--server.address localhost): the app has no login, so no other computer of
rem the network may open it. Streamlit's first-start question for an e-mail address is off
rem (--server.showEmailPrompt false): on a new computer the window would wait for an answer and the app not open.
rem The private environment .venv of install_oced.bat is used when it exists; a .venv that no longer runs (its
rem Python removed or replaced, or its packages missing) stops here with what to do.
rem Without .venv: the first of python (the PATH), py -3.14, py -3.13 and py -3.12 that is Python 3.12 or newer and
rem holds OCED's packages; with none, it says why (no Python, only a Python too new for OCED's packages, or no
rem packages) and what to do. OCED_DRY_RUN=1 (the tests): say which Python would start the app, and stop.
rem 0.4.10: while the server starts, the browser shows the OCED globe at once: app\logo\starting.html with the port
rem and the two images of app\static put in, written to %TEMP%\oced_starting.html and opened; it asks the server until it answers, then opens the app
rem (http://localhost:8502 with the query oced=start: the splash carries the globe on until the page is drawn). Streamlit
rem then starts headless (--server.headless true), so it does not open a second tab. If that page cannot be written,
rem the app starts as before (Streamlit opens the browser itself).
setlocal
cd /d "%~dp0"
if exist "%~dp0.venv" goto venv
set "PY="
for %%c in ("python" "py -3.14" "py -3.13" "py -3.12") do if not defined PY call :tryrun %%~c
if defined PY goto run
goto nopackages

:venv
set PY="%~dp0.venv\Scripts\python.exe"
rem .venv points to the Python it was made with: when that Python was removed or replaced it no longer runs, and
rem an install that was interrupted leaves it without its packages; both fail to import streamlit
%PY% -c "import streamlit" >nul 2>nul
if not errorlevel 1 goto run
echo.
echo  OCED cannot start: its Python environment, .venv in this folder, no longer works. Either the Python it
echo  was made with was removed or replaced, or its packages are missing - an install that was interrupted.
echo  Run install_oced.bat in this folder once, or INSTALL_OCED.bat from the USB drive: it makes the
echo  environment again or installs its packages again. The work folder, workspace, is not touched.
echo.
pause
exit /b 1

:run
if not "%OCED_DRY_RUN%"=="1" goto start
echo  OCED would start with: %PY%
exit /b 0
:start
set "OCED_APP=%~dp0app"
set "OCED_START=%TEMP%\oced_starting.html"
set "OCED_PAGE="
if exist "%OCED_APP%\logo\starting.html" for /f %%r in ('powershell -NoProfile -Command "try { $b = { param($f) [Convert]::ToBase64String([IO.File]::ReadAllBytes($env:OCED_APP + '\static\' + $f)) }; $h = [IO.File]::ReadAllText($env:OCED_APP + '\logo\starting.html'); $h = $h.Replace('__PORT__', '8502').Replace('__TURN__', 'data:image/webp;base64,' + (& $b 'globe_turn.webp')).Replace('__STILL__', 'data:image/svg+xml;base64,' + (& $b 'globe_still.svg')); [IO.File]::WriteAllText($env:OCED_START, $h); 'ok' } catch {}" 2^>nul') do set "OCED_PAGE=%%r"
if not "%OCED_PAGE%"=="ok" goto plain
start "" "%OCED_START%"
%PY% -m streamlit run app\oced.py --server.port 8502 --server.address localhost --server.showEmailPrompt false --server.headless true
pause
exit /b 0
:plain
%PY% -m streamlit run app\oced.py --server.port 8502 --server.address localhost --server.showEmailPrompt false
pause
exit /b 0

:nopackages
rem no Python with OCED's packages: say why
set "ANY="
for %%c in ("python" "py -3.14" "py -3.13" "py -3.12") do if not defined ANY call :trytested %%~c
if defined ANY goto nopip
for %%c in ("python" "py -3") do if not defined ANY call :tryany %%~c
if not defined ANY goto nopython
%ANY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 15) else 1)" >nul 2>nul
if not errorlevel 1 goto toonew
echo.
echo  OCED cannot start: it needs Python 3.12, 3.13 or 3.14, and this computer has Python %ANYV% (%ANY%).
echo  Install Python 3.14 from https://www.python.org/downloads/ (tick "Add python.exe to PATH"), or run:
echo  winget install Python.Python.3.14   then run install_oced.bat once, and run_oced.bat again.
echo.
pause
exit /b 1

:toonew
echo.
echo  OCED cannot start: this computer has Python %ANYV% only (%ANY%), and the packages OCED needs (numpy,
echo  pandas, shapely and others, in the tested versions of constraints.txt) are not yet published for that
echo  version. Install Python 3.14 beside it - the two can stay side by side - from
echo  https://www.python.org/downloads/ (choose 3.14 there), or run:  winget install Python.Python.3.14
echo  then run install_oced.bat once (it picks 3.14), and run_oced.bat again.
echo.
pause
exit /b 1

:nopip
echo.
echo  OCED cannot start: Python %ANYV% is here (%ANY%) but OCED's packages are not installed. Run
echo  install_oced.bat in this folder once (it makes the environment .venv and installs them), then run_oced.bat.
echo.
pause
exit /b 1

:nopython
echo.
echo  OCED cannot start: Python was not found on this computer. Install Python 3.14 from
echo  https://www.python.org/downloads/ (choose 3.14, tick "Add python.exe to PATH"), or run:
echo  winget install Python.Python.3.14   then run install_oced.bat once, and run_oced.bat again.
echo.
pause
exit /b 1

rem ---- subroutines: %* is the Python command to try (python, or the launcher with a version: py -3.14)
:tryrun
%* -c "import sys, streamlit; sys.exit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul && set "PY=%*"
exit /b 0

:trytested
%* -c "import sys; sys.exit(0 if (3, 12) <= sys.version_info[:2] <= (3, 14) else 1)" >nul 2>nul || exit /b 0
set "ANY=%*"
for /f "tokens=2" %%v in ('%* --version 2^>^&1') do set "ANYV=%%v"
exit /b 0

:tryany
%* --version >nul 2>nul || exit /b 0
set "ANY=%*"
for /f "tokens=2" %%v in ('%* --version 2^>^&1') do set "ANYV=%%v"
exit /b 0
