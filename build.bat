@echo off
rem Сборка приложения в один exe-файл (результат: dist\MyBudget.exe)
pip install -r requirements.txt
pyinstaller --noconfirm --onefile --windowed --name MyBudget ^
    --icon resources\logo.ico --add-data "resources;resources" main.py
pause
