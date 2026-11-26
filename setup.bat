@echo off
chcp 936 >nul 2>&1
title 每日待办 - 一键配置
setlocal EnableDelayedExpansion

echo ==================================================
echo   每日待办 一键配置（只需运行一次）
echo ==================================================
echo.
echo 请先确认：
echo   1. 已在 CNB 建好【私有】仓库 daily-todo
echo   2. 已创建访问令牌，并授权该仓库的读写
echo   3. PaperTodo 已解压到固定目录，并运行过一次
echo.
echo 令牌只写入 Windows 凭据管理器，不进仓库（临时文件写完即删）。
echo.
echo CNB 的 git 用户名固定为 cnb（不是你的账号名），
echo 每个人靠自己的令牌区分身份。
echo.
pause

:: ---------- 收集输入 ----------
set "REPO="
set /p "REPO=仓库完整地址（形如 https://cnb.cool/你的用户名/daily-todo）: "
if "%REPO%"=="" goto :fail

set "GITUSER=cnb"
set /p "GITUSER=git 用户名（CNB 固定为 cnb，直接回车）: "
if /i not "%GITUSER%"=="cnb" (
    echo [提示] CNB 的 git 用户名必须是 cnb，已自动改为 cnb。
    set "GITUSER=cnb"
)

set "TOKEN="
echo 访问令牌 = CNB 网页 - 设置 - 访问令牌 - 生成的那串字符
echo 它不是登录密码，也不是仓库地址。
set /p "TOKEN=访问令牌: "
if "%TOKEN%"=="" goto :fail

set "DIR="
set /p "DIR=PaperTodo 所在目录（如 D:\daily-todo）: "
if "%DIR%"=="" goto :fail

if not exist "%DIR%" mkdir "%DIR%" 2>nul
cd /d "%DIR%" || goto :fail

:: ---------- 检查依赖 ----------
where git >nul 2>&1
if errorlevel 1 (
    echo.
    echo [错误] 未找到 git，请先安装 Git for Windows：
    echo https://git-scm.com/download/win
    goto :fail
)

where python >nul 2>&1
if errorlevel 1 (
    echo.
    echo [错误] 未找到 Python，同步桥接需要 Python 3：
    echo https://www.python.org/downloads/windows/
    echo 安装时务必勾选 "Add python.exe to PATH"。
    goto :fail
)

:: ---------- 保存凭据 ----------
echo.
echo [1/7] 保存凭据...
set "CRED=%TEMP%\cnb_cred_%RANDOM%.txt"
(
    echo protocol=https
    echo host=cnb.cool
    echo username=!GITUSER!
    echo password=!TOKEN!
) > "%CRED%"
git credential approve < "%CRED%"
if errorlevel 1 (
    del "%CRED%" >nul 2>&1
    echo.
    echo [错误] 凭据保存失败，请检查 git 是否正常安装。
    goto :fail
)
del "%CRED%" >nul 2>&1

:: ---------- 初始化仓库 ----------
echo [2/7] 初始化 git 仓库...
if not exist ".git" git init -q
git config user.name "daily-todo"
git config user.email "todo@local"
git config credential.helper manager

:: ---------- 写入同步文件 ----------
echo [3/7] 写入同步文件...
copy /Y "%~dp0gitignore.template" "%DIR%\.gitignore" >nul 2>&1
copy /Y "%~dp0bridge.py" "%DIR%\bridge.py" >nul 2>&1

:: ---------- 设置远端 ----------
echo [4/7] 设置远程仓库...
git remote remove origin 2>nul
git remote add origin "%REPO%"

:: ---------- 首次上传 ----------
echo [5/7] 首次上传数据...
git add -A
git commit -q -m "init: local data" 2>nul
git branch -M main
git push -q -u origin main
if errorlevel 1 (
    echo.
    echo [错误] 推送失败，请检查：
    echo   - 令牌是否授权了这个仓库的读写
    echo   - 仓库地址是否填对
    echo 修正后重新运行 setup.bat。
    goto :fail
)

:: ---------- 生成同步脚本 ----------
echo [6/7] 创建定时任务...
(
echo @echo off
echo cd /d "%DIR%"
echo set "T=%%TEMP%%\todo-sync-tmp.log"
echo ^>"%%T%%" echo start
echo git add -A ^>^>"%%T%%" 2^>^&1
echo git commit -q -m "todo: local changes" ^>^>"%%T%%" 2^>^&1
echo git pull --rebase origin main ^>^>"%%T%%" 2^>^&1
echo if errorlevel 1 goto :fail_pull
echo python "%%~dp0bridge.py" ^>^>"%%~dp0bridge-log.txt" 2^>^&1
echo git add -A ^>^>"%%T%%" 2^>^&1
echo git commit -q -m "todo: auto sync" ^>^>"%%T%%" 2^>^&1
echo git push -q origin main ^>^>"%%T%%" 2^>^&1
echo if errorlevel 1 goto :fail_push
echo del "%%T%%" ^>nul 2^>^&1
echo exit /b 0
echo :fail_pull
echo python "%%~dp0bridge.py" --log-external pull "%%T%%" ^>^>"%%~dp0bridge-log.txt" 2^>^&1
echo git rebase --abort ^>^>"%%T%%" 2^>^&1
echo del "%%T%%" ^>nul 2^>^&1
echo exit /b 1
echo :fail_push
echo python "%%~dp0bridge.py" --log-external push "%%T%%" ^>^>"%%~dp0bridge-log.txt" 2^>^&1
echo del "%%T%%" ^>nul 2^>^&1
echo exit /b 1
) > "%DIR%\sync-todo.bat"

:: ---------- 注册任务计划 ----------
schtasks /Create /TN "每日待办同步" /TR "\"%DIR%\sync-todo.bat\"" /SC MINUTE /MO 15 /F >nul 2>&1
if errorlevel 1 (
    echo.
    echo [错误] 定时任务注册失败，需要管理员权限。
    echo 关闭窗口，右键 setup.bat - 以管理员身份运行，重试。
    goto :fail
)

echo [7/7] 复制检查脚本...
copy /Y "%~dp0verify.bat" "%DIR%\verify.bat" >nul 2>&1

echo.
echo ==================================================
echo   配置完成！
echo   目录: %DIR%
echo   同步: 每 15 分钟自动同步到你的 CNB 私有仓库
echo   检查: 双击 verify.bat
echo ==================================================
echo.
pause
exit /b 0

:fail
echo.
echo 配置未完成，请按上面的提示处理后重新运行。
pause
exit /b 1
