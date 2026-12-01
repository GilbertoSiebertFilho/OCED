@echo off
rem OCED - Olds College Extract Data: install on a new computer.
rem Creates a private Python environment (.venv) in this folder and installs the packages of requirements.txt.
rem Needs Python 3.12 or newer and internet access (about 600 MB of packages); the versions are the tested ones of
rem constraints.txt. Run it once; then start the app with run_oced.bat. Running it again repairs or updates the
rem packages.
rem A .venv whose Python was removed or replaced (for example Python 3.14 uninstalled) is made again.
cd /d "%~dp0"
echo.
echo  OCED - installing in %CD%
echo.

set "PYL="
py -3 --version >nul 2>nul && set "PYL=py -3"
if not defined PYL python --version >nul 2>nul && set "PYL=python"
if not defined PYL goto nopython

for /f "tokens=2" %%v in ('%PYL% --version 2^>^&1') do set "PYV=%%v"
echo  Python %PYV% found (%PYL%)
%PYL% -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)"
if errorlevel 1 goto oldpython

rem every path of .venv is absolute and quoted: the folder of this file, whatever the current folder
if not exist "%~dp0.venv" goto makevenv
rem a kept .venv must still run: it points to the Python it was made with, which may have been removed or replaced
if not exist "%~dp0.venv\Scripts\python.exe" goto badvenv
"%~dp0.venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul
if not errorlevel 1 goto venvok
:badvenv
echo  the environment .venv no longer works - the Python it was made with was removed or replaced.
echo  making it again ...
rmdir /s /q "%~dp0.venv"
if exist "%~dp0.venv" goto novenv
:makevenv
echo  creating the environment .venv ...
%PYL% -m venv "%~dp0.venv"
if errorlevel 1 goto novenv
:venvok
echo  installing the packages (a few minutes) ...
"%~dp0.venv\Scripts\python.exe" -m pip install --upgrade pip
"%~dp0.venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt" -c "%~dp0constraints.txt"
if errorlevel 1 goto pipfailed
"%~dp0.venv\Scripts\python.exe" -c "import streamlit, geopandas, pyogrio, pyproj, scipy, skimage, reportlab, pymupdf; print(' packages OK: streamlit', streamlit.__version__)"
if errorlevel 1 goto pipfailed
echo.
echo  Done. Start the app with run_oced.bat (it opens http://localhost:8502 in the browser).
echo.
pause
exit /b 0

:nopython
echo  Python was not found. Install Python 3.12 or newer from https://www.python.org/downloads/
echo  (tick "Add python.exe to PATH" in the installer), or run:  winget install Python.Python.3.14
echo  then run install_oced.bat again.
pause
exit /b 1

:oldpython
echo  OCED needs Python 3.12 or newer; this computer has %PYV%. Install a newer Python and run this again.
pause
exit /b 1

:novenv
echo  Could not make the environment .venv in %CD% (no write permission, or the app is open: close its black
echo  window and run install_oced.bat again). Otherwise copy the OCED folder to a local folder
echo  of your own (for example C:\Olds College Projects\OCED) and run install_oced.bat there.
pause
exit /b 1

:pipfailed
echo  The package installation failed (see the messages above). Check the internet connection (or the proxy) and
echo  run install_oced.bat again.
pause
exit /b 1
