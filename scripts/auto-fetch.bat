@echo off
chcp 65001 >nul
echo ========================================
echo [%date% %time%] Patreon 自动抓取任务开始
echo ========================================
echo.

:: 检查 Chrome 是否运行
tasklist /fi "imagename eq chrome.exe" | find /i "chrome.exe" >nul
if errorlevel 1 (
    echo [警告] Chrome 未运行，正在启动...
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" "https://www.patreon.com/home"
    echo [等待] 等待 Chrome 启动和登录...
    timeout /t 10 /nobreak >nul
)

cd /d "C:\Users\Administrator\.workbuddy\skills\us-stock-analyzer\scripts"

echo [%date% %time%] 开始抓取文章...
"C:\Program Files\Python312\python.exe" fetch-patreon.py >> "C:\Users\Administrator\.workbuddy\patreon-fetch.log" 2>&1

echo.
echo [%date% %time%] 抓取完成
echo ========================================
echo.

:: 可选：抓取完成后让电脑进入睡眠（取消注释下行启用）
:: powercfg /hibernate off && rundll32.exe powrprof.dll,SetSuspendState 0,1,0

echo 日志文件: C:\Users\Administrator\.workbuddy\patreon-fetch.log
