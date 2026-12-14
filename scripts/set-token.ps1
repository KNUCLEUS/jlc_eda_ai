<#
.SYNOPSIS
  一次性保存 GitHub PAT 到 Windows 凭据管理器，之后 publish.ps1 不再要求登录。

.DESCRIPTION
  为什么会“一直重登”：Git Credential Manager 的 OAuth 令牌默认可能只在当前登录会话有效，
  且本工具的调用环境没有交互终端，设备码登录会被取消。用 PAT + DPAPI 持久化可以一次搞定。

  使用前先在 GitHub 创建 Token（二选一）：
  A. Fine-grained token：Repository access 选 KNUCLEUS/jlc_eda_ai，
     Permissions 勾选 Contents: Read and write、Workflows: Read and write、Metadata: Read。
  B. Classic token：勾选 repo、workflow。

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\set-token.ps1
#>
[CmdletBinding()]
param(
  [string]$User = 'KNUCLEUS',
  [string]$Repo = 'KNUCLEUS/jlc_eda_ai'
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

Write-Host '请粘贴 GitHub PAT（输入不回显，粘贴后回车）：'
$secure = Read-Host -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
  $token = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
} finally {
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}
if (-not $token) { throw '未输入 Token。' }

$H = @{ Authorization = "token $token"; 'User-Agent' = 'dsh-agent' }

Write-Host '校验 Token...'
try {
  $me = Invoke-RestMethod -Uri 'https://api.github.com/user' -Headers $H -TimeoutSec 30
  Write-Host "  用户：$($me.login)"
} catch {
  throw "Token 无效：$($_.Exception.Message)"
}

Write-Host '校验仓库权限...'
try {
  $repoInfo = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo" -Headers $H -TimeoutSec 30
  Write-Host "  仓库：$($repoInfo.full_name)（$($repoInfo.visibility)）"
} catch {
  throw "Token 无法访问 $Repo，请检查 Repository access / Contents 权限。"
}

Write-Host '写入 Windows 凭据管理器（DPAPI 持久化）...'
git config --global credential.credentialStore dpapi
$payload = "protocol=https`nhost=github.com`nusername=$User`npassword=$token`n`n"
$payload | git credential approve

Write-Host ''
Write-Host '完成：Token 已保存。之后直接运行 scripts\publish.ps1 即可，无需再次登录。' -ForegroundColor Green
Write-Host '注意：PAT 过期或被撤销后需要重新执行本脚本。'
