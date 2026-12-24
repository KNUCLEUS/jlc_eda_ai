<#
.SYNOPSIS
  一键把当前目录上传到 GitHub 仓库（走 Git Data API，绕开 git push 被墙/断连）。

.DESCRIPTION
  适用场景：github.com:443 的 git 协议连不上，但 api.github.com 可用。
  凭据来源：Windows 凭据管理器（git credential fill），无需在脚本里写 Token。
  上传内容：当前目录下除 .git / 虚拟环境 / 构建产物 / 大视频外的所有文件。
  同时更新仓库 description（含比赛话题）与 topics。

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\publish.ps1
  powershell -ExecutionPolicy Bypass -File scripts\publish.ps1 -Message "feat: 解析器支持网表"
#>
[CmdletBinding()]
param(
  [string]$Repo = 'KNUCLEUS/jlc_eda_ai',
  [string]$Message = "chore: 自动上传 $(Get-Date -Format 'yyyy-MM-dd HH:mm')",
  [string]$Root,
  [string]$Description = '从仿真到实物的硬件全流程 Agent（嘉立创EDA 原理图/PCB + 仿真后端 + .eprj3 解析） #嘉立创EDA AI生态热身赛',
  [string[]]$Topics = @('easyeda','jlcpcb','eda','ai','schematic','circuit','oshw','education','ai-agent','hardware'),
  [switch]$SkipMeta
)

if (-not $Root) {
  $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
  $Root = (Resolve-Path (Join-Path $scriptDir '..')).Path
}

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

function Get-GitHubToken {
  if ($env:GITHUB_TOKEN) { return $env:GITHUB_TOKEN.Trim() }
  if ($env:GH_TOKEN) { return $env:GH_TOKEN.Trim() }
  $cred = ("protocol=https`nhost=github.com`n`n" | git credential fill) 2>&1 | Out-String
  $token = ($cred -split "`n" | Where-Object { $_ -match '^password=' }) -replace '^password=',''
  if (-not $token) {
    throw '未取到 GitHub Token。请先运行 scripts\set-token.ps1 保存 PAT（一次即可），或设置环境变量 GITHUB_TOKEN 后重试。'
  }
  return $token.Trim()
}

$token = Get-GitHubToken
$Headers = @{
  Authorization = "token $token"
  'User-Agent'  = 'dsh-agent'
  Accept        = 'application/vnd.github+json'
}

function Invoke-GitHubApi {
  param([string]$Method, [string]$Path, $Body)
  $params = @{
    Method     = $Method
    Uri        = "https://api.github.com$Path"
    Headers    = $Headers
    TimeoutSec = 60
  }
  if ($null -ne $Body) {
    $json = $Body | ConvertTo-Json -Depth 20 -Compress
    $params.Body = [Text.Encoding]::UTF8.GetBytes($json)
    $params.ContentType = 'application/json; charset=utf-8'
  }
  Invoke-RestMethod @params
}

$exclude = @(
  '\\\.git\\', '\\\.venv\\', '\\venv\\', '\\node_modules\\', '\\__pycache__\\',
  '\\\.pytest_cache\\', '\\build\\', '\\dist\\', '\\\.idea\\', '\\\.vscode\\', '\\data\\_archive\\'
)
$excludeExt = @('\.mp4$', '\.mov$', '\.zip$', '\.7z$', '\.exe$')

$files = Get-ChildItem -LiteralPath $Root -Recurse -File -Force | Where-Object {
  $p = $_.FullName
  if ($exclude | Where-Object { $p -match $_ }) { return $false }
  if ($excludeExt | Where-Object { $p -match $_ }) { return $false }
  return $true
}

if (-not $files) { throw "目录中没有可上传文件：$Root" }

Write-Host "[1/5] 读取远端分支..."
$ref = Invoke-GitHubApi GET "/repos/$Repo/git/ref/heads/main"
$baseCommit = $ref.object.sha
$commit = Invoke-GitHubApi GET "/repos/$Repo/git/commits/$baseCommit"
$baseTree = $commit.tree.sha

Write-Host "[2/5] 上传 $($files.Count) 个文件为 blob..."
$entries = @()
$i = 0
foreach ($f in $files) {
  $i++
  $rel = $f.FullName.Substring($Root.Length + 1).Replace('\', '/')
  $b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($f.FullName))
  $blob = Invoke-GitHubApi POST "/repos/$Repo/git/blobs" @{ content = $b64; encoding = 'base64' }
  $entries += @{ path = $rel; mode = '100644'; type = 'blob'; sha = $blob.sha }
  if ($i % 10 -eq 0) { Write-Host "      $i/$($files.Count)" }
}

Write-Host '[3/5] 创建 tree...'
$tree = Invoke-GitHubApi POST "/repos/$Repo/git/trees" @{ base_tree = $baseTree; tree = $entries }

Write-Host '[4/5] 创建 commit 并更新 main...'
$newCommit = Invoke-GitHubApi POST "/repos/$Repo/git/commits" @{
  message = $Message
  tree    = $tree.sha
  parents = @($baseCommit)
}
$null = Invoke-GitHubApi PATCH "/repos/$Repo/git/refs/heads/main" @{ sha = $newCommit.sha; force = $false }

if (-not $SkipMeta) {
  Write-Host '[5/5] 更新 description 与 topics...'
  try {
    $null = Invoke-GitHubApi PATCH "/repos/$Repo" @{ description = $Description }
    $null = Invoke-GitHubApi PUT "/repos/$Repo/topics" @{ names = $Topics }
  } catch {
    Write-Warning "元信息更新被跳过（Token 可能缺少 Administration 权限）：$($_.Exception.Message)"
  }
}

Write-Host ''
Write-Host "完成：$($files.Count) 个文件已上传" -ForegroundColor Green
Write-Host "提交：https://github.com/$Repo/commit/$($newCommit.sha)"
Write-Host "仓库：https://github.com/$Repo"
