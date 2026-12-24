$ErrorActionPreference = 'Stop'
$dir = Join-Path (Split-Path $PSScriptRoot) '.local'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$account = [Security.Principal.WindowsIdentity]::GetCurrent().Name
icacls.exe $dir /inheritance:r /grant:r "${account}:(OI)(CI)F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Could not restrict local permissions' }
foreach ($item in @('gmail','docker-token')) {
    $prompt = if ($item -eq 'gmail') {'Gmail app password (16 characters)'} else {'Docker Hub access token with Read and Write permissions'}
    $secret = Read-Host $prompt -AsSecureString
    $value = [Net.NetworkCredential]::new('', $secret).Password.Trim()
    if ($item -eq 'gmail') { $value = $value.Replace(' ', '') }
    if (!$value -or ($item -eq 'gmail' -and $value.Length -ne 16)) { throw "Invalid $item" }
    [IO.File]::WriteAllText((Join-Path $dir $item), $value)
    Remove-Variable value,secret
}
Write-Host 'Saved to the protected .local folder. Do not upload or share it.'
