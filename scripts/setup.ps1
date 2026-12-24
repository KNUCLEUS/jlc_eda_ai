Write-Host "== 环境检查 =="
$python = "python"
$pythonArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
  $python = "py"
  $pythonArgs = @("-3")
}
& $python @pythonArgs --version
git --version
Write-Host ""
Write-Host "下一步：powershell -ExecutionPolicy Bypass -File scripts\run.ps1"