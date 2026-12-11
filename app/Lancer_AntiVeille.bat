@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul && (start "" pythonw antiveille_app.py) || (where pyw >nul 2>nul && (start "" pyw antiveille_app.py) || (echo Python 3 est requis : https://www.python.org & pause))
