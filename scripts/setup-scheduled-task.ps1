# 创建定时任务 - 每天凌晨3点自动抓取Patreon文章

$TaskName = "PatreonAutoFetch"
$ScriptPath = "$env:USERPROFILE\.workbuddy\skills\us-stock-analyzer\scripts\auto-fetch.bat"
$LogPath = "$env:USERPROFILE\.workbuddy\patreon-fetch.log"

# 检查管理员权限
if (-NOT ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "需要管理员权限运行此脚本" -ForegroundColor Red
    exit 1
}

# 删除已存在的任务
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue

# 创建触发器 - 每天凌晨3:00
$Trigger = New-ScheduledTaskTrigger -Daily -At "03:00"

# 创建操作
$Action = New-ScheduledTaskAction -Execute $ScriptPath

# 创建设置 - 唤醒计算机运行任务
$Settings = New-ScheduledTaskSettingsSet -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# 创建任务
Register-ScheduledTask -TaskName $TaskName -Trigger $Trigger -Action $Action -Settings $Settings -RunLevel Highest -Force

Write-Host "定时任务已创建！" -ForegroundColor Green
Write-Host "任务名称: $TaskName" -ForegroundColor Cyan
Write-Host "执行时间: 每天凌晨 3:00" -ForegroundColor Cyan
Write-Host "执行脚本: $ScriptPath" -ForegroundColor Cyan
Write-Host "日志文件: $LogPath" -ForegroundColor Cyan
Write-Host ""
Write-Host "查看任务: schtasks /query /tn $TaskName /v"
Write-Host "删除任务: schtasks /delete /tn $TaskName /f"
