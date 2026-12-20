@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py %*
    exit /b %ERRORLEVEL%
)
set PY310=%LocalAppData%\Programs\Python\Python310\python.exe
if exist "%PY310%" (
    "%PY310%" main.py %*
    exit /b %ERRORLEVEL%
)
py -3.10 main.py %*
if %ERRORLEVEL%==0 exit /b 0
echo dimension needs Python 3.10-3.13. Create .venv or install 3.10.
echo   py -3.10 -m venv .venv
echo   .venv\Scripts\pip install -r requirements.txt
exit /b 1
