@echo off
rem OCED - Olds College Extract Data: start the app (it opens in the browser at http://localhost:8502).
rem The private environment .venv of install_oced.bat is used when it exists, else the Python on the PATH;
rem a .venv that no longer runs (its Python removed or replaced, or its packages missing) stops here with what to do.
cd /d "%~dp0"
set "PY=python"
if not exist "%~dp0.venv" goto run
set "PY=%~dp0.venv\Scripts\python.exe"
rem .venv points to the Python it was made with: when that Python was removed or replaced it no longer runs, and
rem an install that was interrupted leaves it without its packages; both fail to import streamlit
"%PY%" -c "import streamlit" >nul 2>nul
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
"%PY%" -m streamlit run app\oced.py --server.port 8502
pause
