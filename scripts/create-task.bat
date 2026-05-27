@echo off
chcp 65001 >nul
echo 正在创建 Patreon 自动抓取定时任务...

:: 删除已存在的任务
schtasks /delete /tn "PatreonAutoFetch" /f >nul 2>&1

:: 创建新任务 - 每天凌晨3:00运行
schtasks /create /tn "PatreonAutoFetch" ^
  /tr "C:\Users\Administrator\.workbuddy\skills\us-stock-analyzer\scripts\auto-fetch.bat" ^
  /sc daily ^
  /st 03:00 ^
  /ru SYSTEM ^
  /rl HIGHEST ^
  /f

if %errorlevel% == 0 (
    echo.
    echo ========================================
    echo  定时任务创建成功！
    echo ========================================
    echo  任务名称: PatreonAutoFetch
    echo  执行时间: 每天凌晨 3:00
    echo  执行脚本: auto-fetch.bat
    echo  日志文件: C:\Users\Administrator\.workbuddy\patreon-fetch.log
    echo ========================================
    echo.
    echo  查看任务: schtasks /query /tn PatreonAutoFetch
    echo  删除任务: schtasks /delete /tn PatreonAutoFetch /f
    echo  手动运行: schtasks /run /tn PatreonAutoFetch
) else (
    echo 创建失败，请检查权限
)

pause
