$python = "python"
$pythonArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
  $python = "py"
  $pythonArgs = @("-3")
}
& $python @pythonArgs tests\run_tests.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python @pythonArgs tests\test_eprj3.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python @pythonArgs tests\test_explain.py
exit $LASTEXITCODE