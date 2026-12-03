# Windows PowerShell 5.1+; synthetic local database only.
[CmdletBinding()]
param([string]$Python = "")
$ErrorActionPreference = 'Stop'
function Run-Native {
    param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe failed with exit code $LASTEXITCODE" }
}
Push-Location (Split-Path -Parent $PSScriptRoot)
$oldUrl = $env:DATABASE_URL
try {
    if (Get-Command git -ErrorAction SilentlyContinue) {
        Run-Native git @('--version')
        Run-Native git @('rev-parse','HEAD')
        Run-Native git @('status','--short')
    } else {
        Write-Warning 'Git unavailable. Install Git for Windows and reopen PowerShell; source SHA cannot be verified.'
    }
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker CLI unavailable.' }
    Run-Native docker @('compose','version')
    if (-not $Python) {
        $venv = Join-Path (Get-Location).Path '.venv-db\Scripts\python.exe'
        if (-not (Test-Path $venv)) {
            Run-Native python @('-m','venv','.venv-db')
        }
        $Python = $venv
    }
    Run-Native $Python @('--version')
    Run-Native $Python @('-m','pip','install','-r','database/requirements.txt')
    Run-Native docker @('compose','-f','database/compose.yaml','up','-d','--wait')
    $env:DATABASE_URL = 'postgresql://enterprise_dev:local_schema_only@127.0.0.1:5434/alfardan_enterprise'
    Run-Native $Python @('-m','database.migrate')
    Run-Native $Python @('-m','database.migrate')
    Run-Native $Python @('-m','pytest','database/test_schema.py','database/test_integrity.py','database/test_temporal_integrity.py','database/test_inventory_security.py','database/test_ai_ready.py','database/test_transaction_controls.py','-v')
    Write-Host 'Database validation commands completed successfully. This is not a production-readiness certification.'
} finally {
    $env:DATABASE_URL = $oldUrl
    Pop-Location
}
