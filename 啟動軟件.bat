@echo off
rem 明武宗實錄 歷史事件數字化研究系統 —— 一鍵啟動
rem The batch file itself is pure ASCII (cmd.exe reads batch files in the OEM code page);
rem all Chinese text lives in the Python program it launches.
cd /d "%~dp0"
start "MingWuzongShilu" cmd /k python -I "%~dp0pipeline\serve_app.py"
