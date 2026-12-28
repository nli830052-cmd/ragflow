# Dify console API session helper. Usage: . .\dify_session.ps1 ; Dify GET /workspaces/current/plugin/list
$script:Base = "http://localhost:8080/console/api"
$script:S = New-Object Microsoft.PowerShell.Commands.WebRequestSession
function Dify-Login {
  param([string]$Email = $env:DIFY_EMAIL, [string]$Password = $env:DIFY_PASSWORD)
  $pw = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Password))
  Invoke-WebRequest -Method Post -Uri "$Base/login" -ContentType "application/json" -UseBasicParsing -WebSession $S `
    -Body (@{email=$Email;password=$pw;language="ko-KR";remember_me=$true} | ConvertTo-Json) | Out-Null
  $script:H = @{ "X-CSRF-Token" = ($S.Cookies.GetCookies("http://localhost:8080") | ? { $_.Name -like '*csrf*' } | select -First 1).Value }
}
function Dify {
  param([string]$Method, [string]$Path, $Body = $null)
  $a = @{ Method=$Method; Uri="$Base$Path"; WebSession=$S; Headers=$H; TimeoutSec=300 }
  if ($null -ne $Body) { $a.ContentType = "application/json"; $a.Body = ($Body | ConvertTo-Json -Depth 20) }
  try { Invoke-RestMethod @a } catch { throw ("$Method $Path -> " + $_.Exception.Message + " " + $_.ErrorDetails.Message) }
}
Dify-Login
