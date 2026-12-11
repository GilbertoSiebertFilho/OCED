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
