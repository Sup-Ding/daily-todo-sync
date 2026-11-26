@echo off
cd /d "E:\gm\daily-todo"
set "T=%TEMP%\todo-sync-tmp.log"
>"%T%" echo start
git add -A >>"%T%" 2>&1
git commit -q -m "todo: local changes" >>"%T%" 2>&1
git pull --rebase origin main >>"%T%" 2>&1
if errorlevel 1 goto :fail_pull
python "%~dp0bridge.py" >>"%~dp0bridge-log.txt" 2>&1
git add -A >>"%T%" 2>&1
git commit -q -m "todo: auto sync" >>"%T%" 2>&1
git push -q origin main >>"%T%" 2>&1
if errorlevel 1 goto :fail_push
del "%T%" >nul 2>&1
exit /b 0
:fail_pull
python "%~dp0bridge.py" --log-external pull "%T%" >>"%~dp0bridge-log.txt" 2>&1
git rebase --abort >>"%T%" 2>&1
del "%T%" >nul 2>&1
exit /b 1
:fail_push
python "%~dp0bridge.py" --log-external push "%T%" >>"%~dp0bridge-log.txt" 2>&1
del "%T%" >nul 2>&1
exit /b 1
