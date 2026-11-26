@echo off
title 每日待办 - 同步检查
cd /d "%~dp0"
echo ==================================================
echo   每日待办 同步检查
echo ==================================================
echo.
echo [1/3] 本地待提交改动（空白表示没有新改动）：
git status --short
echo.
echo [2/3] 最近一次提交：
git log -1 --oneline 2>nul
echo.
echo [3/3] 远程仓库地址：
git remote -v
echo.
echo 正在连接 CNB 验证令牌...
git ls-remote --exit-code origin refs/heads/main >nul 2>&1
if errorlevel 1 goto :bad
echo [结果] 连接正常，凭据有效，可以同步。
goto :next
:bad
echo [结果] 连接失败：检查网络、令牌是否过期、令牌是否授权该仓库。
:next
echo.
echo 如何判断同步是否成功：
echo   1. 上面显示「连接正常」= 电脑能连上你的 CNB 仓库
echo   2. 打开你的仓库网页（上面显示的地址），能看到 data.json = 已上传
echo   3. 在 PaperTodo 改一条待办，等 15 分钟或双击 sync-todo.bat 立即同步，
echo      再刷新仓库页面，data.json 的更新时间会变化
echo.
pause
exit /b 0
