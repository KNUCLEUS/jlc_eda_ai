Write-Host "== git 状态 =="
git status --short
Write-Host ""
Write-Host "== 运行测试 =="
python tests\run_tests.py