[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ev = Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddHours(-4)} -ErrorAction SilentlyContinue |
  Where-Object { $_.Id -in 1,42,107,506,507,12,13,566,1074 -and $_.ProviderName -match 'Power|Kernel' } | Sort-Object TimeCreated
foreach ($e in $ev) {
  $msg = (($e.Message -split "`n") | Select-Object -First 6) -join ' | '
  '{0:HH:mm:ss} {1} {2} {3}' -f $e.TimeCreated, $e.Id, $e.ProviderName, $msg
}
'--- lastwake'
powercfg /lastwake | Select-Object -First 8
'--- now'
Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
'--- net'
try { (Invoke-WebRequest -Uri 'https://www.baidu.com' -UseBasicParsing -TimeoutSec 10).StatusCode } catch { 'net fail: ' + $_.Exception.Message }
