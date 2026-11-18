$ws = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktop 'BLISTER AI SYSTEM.lnk'
$shortcut = $ws.CreateShortcut($shortcutPath)
$shortcut.TargetPath = 'D:\Blister_AI_System\CHAY_HE_THONG.bat'
$shortcut.WorkingDirectory = 'D:\Blister_AI_System'
$shortcut.IconLocation = 'D:\Blister_AI_System\app_icon.ico,0'
$shortcut.Save()
Write-Host 'Desktop shortcut icon updated successfully!'
