@echo off
rem OCED - Olds College Extract Data: install on a new computer.
rem Creates a private Python environment (.venv) in this folder and installs the packages of requirements.txt.
rem Needs Python 3.12, 3.13 or 3.14 and internet access (about 600 MB of packages); the versions are the tested ones
rem of constraints.txt. Run it once; then start the app with run_oced.bat. Running it again repairs or updates the
rem packages.
rem The Python: the first of py -3.14, py -3.13, py -3.12 and python (the PATH) that is 3.12 to 3.14, so that a
rem computer with Python 3.15 beside 3.14 uses 3.14; else py -3, else python. With only Python 3.15 or newer the
rem install is tried, and when the packages cannot be installed the message says that they are not yet published
rem for that Python (not the internet).
rem A .venv whose Python was removed or replaced (for example Python 3.14 uninstalled) is made again, and so is one
rem made with Python 3.15 or newer when a tested Python (3.12 to 3.14) is found now.
rem OCED_DRY_RUN=1 (the tests): say which Python would be used, and stop before .venv is touched.
setlocal
cd /d "%~dp0"
echo.
echo  OCED - installing in %CD%
echo.

set "PYL="
for %%c in ("py -3.14" "py -3.13" "py -3.12" "python") do if not defined PYL call :trytested %%~c
for %%c in ("py -3" "python") do if not defined PYL call :tryany %%~c
if not defined PYL goto nopython

for /f "tokens=2" %%v in ('%PYL% --version 2^>^&1') do set "PYV=%%v"
echo  Python %PYV% found (%PYL%)
%PYL% -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)"
if errorlevel 1 goto oldpython
set "NEWPY=0"
%PYL% -c "import sys; sys.exit(0 if sys.version_info >= (3, 15) else 1)" >nul 2>nul
if not errorlevel 1 set "NEWPY=1"
if "%NEWPY%"=="1" echo  Python %PYV% is newer than the versions OCED is tested with (3.12 to 3.14): its packages may not
if "%NEWPY%"=="1" echo  be published for it yet. Trying; if it fails, install Python 3.14 beside it and run this again.
if not "%OCED_DRY_RUN%"=="1" goto install
echo  OCED would install with: %PYL%
exit /b 0

:install
rem every path of .venv is absolute and quoted: the folder of this file, whatever the current folder
if not exist "%~dp0.venv" goto makevenv
rem a kept .venv must still run: it points to the Python it was made with, which may have been removed or replaced
if not exist "%~dp0.venv\Scripts\python.exe" goto badvenv
"%~dp0.venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>nul
if errorlevel 1 goto badvenv
rem a .venv made with Python 3.15 or newer (whose packages are not yet published) is made again with the tested
rem Python found now
if "%NEWPY%"=="1" goto venvok
"%~dp0.venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3, 15) else 1)" >nul 2>nul
if errorlevel 1 goto venvok
echo  the environment .venv was made with a Python newer than 3.14, whose packages are not yet published.
echo  making it again with Python %PYV% ...
goto remake
:badvenv
echo  the environment .venv no longer works - the Python it was made with was removed or replaced.
echo  making it again ...
:remake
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
echo  Python was not found. Install Python 3.14 from https://www.python.org/downloads/ (choose 3.14 there: 3.12 and
echo  3.13 work too; tick "Add python.exe to PATH" in the installer), or run:  winget install Python.Python.3.14
echo  then run install_oced.bat again.
pause
exit /b 1

:oldpython
echo  OCED needs Python 3.12, 3.13 or 3.14; this computer has %PYV%. Install Python 3.14 (winget install
echo  Python.Python.3.14, or https://www.python.org/downloads/) and run this again.
pause
exit /b 1

:novenv
echo  Could not make the environment .venv in %CD% (no write permission, or the app is open: close its black
echo  window and run install_oced.bat again). Otherwise copy the OCED folder to a local folder
echo  of your own (for example C:\Olds College Projects\OCED) and run install_oced.bat there.
pause
exit /b 1

:pipfailed
"%~dp0.venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3, 15) else 1)" >nul 2>nul
if not errorlevel 1 goto toonew
echo  The package installation failed (see the messages above). Check the internet connection (or the proxy) and
echo  run install_oced.bat again.
pause
exit /b 1

:toonew
echo.
echo  The packages could not be installed: the environment uses Python %PYV%, and the packages OCED needs (numpy,
echo  pandas, shapely and others, in the tested versions of constraints.txt) are not yet published for it. This is
echo  not the internet. Install Python 3.14 beside it - the two can stay side by side - from
echo  https://www.python.org/downloads/ (choose 3.14 there), or run:  winget install Python.Python.3.14
echo  then run install_oced.bat again: it picks 3.14 and makes the environment .venv again.
pause
exit /b 1

rem ---- subroutines: %* is the Python command to try (the launcher with a version: py -3.14, or python)
:trytested
%* -c "import sys; sys.exit(0 if (3, 12) <= sys.version_info[:2] <= (3, 14) else 1)" >nul 2>nul && set "PYL=%*"
exit /b 0

:tryany
%* --version >nul 2>nul && set "PYL=%*"
exit /b 0
