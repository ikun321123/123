$ErrorActionPreference = "Stop"
$script:RepoRoot = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $PSCommandPath }

function Read-DotEnvFile {
    param(
        [Parameter(Mandatory = $true)]
        [string]$EnvFilePath
    )

    if (-not (Test-Path -LiteralPath $EnvFilePath)) {
        throw "Required backend/.env file not found: $EnvFilePath"
    }

    $values = @{}
    foreach ($line in Get-Content -LiteralPath $EnvFilePath) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith("#")) {
            continue
        }

        $parts = $trimmed -split "=", 2
        if ($parts.Count -ne 2) {
            continue
        }

        $key = $parts[0].Trim()
        if (-not $key) {
            continue
        }

        $value = $parts[1].Trim()
        if (
            $value.Length -ge 2 -and
            (
                ($value.StartsWith('"') -and $value.EndsWith('"')) -or
                ($value.StartsWith("'") -and $value.EndsWith("'"))
            )
        ) {
            $value = $value.Substring(1, $value.Length - 2)
        }

        $values[$key] = $value
    }

    return $values
}

function Assert-RequiredLlmConfig {
    param(
        [Parameter(Mandatory = $true)]
        [hashtable]$Config
    )

    $requiredKeys = @(
        "LLM_ENABLED",
        "LLM_API_KEY",
        "LLM_BASE_URL",
        "LLM_MODEL"
    )

    $missing = @()
    foreach ($key in $requiredKeys) {
        $value = ""
        if ($Config.ContainsKey($key) -and $null -ne $Config[$key]) {
            $value = [string]$Config[$key]
        }

        if (-not $value.Trim()) {
            $missing += $key
        }
    }

    if ($missing.Count -gt 0) {
        throw "Missing required backend/.env keys: $($missing -join ', ')"
    }

    if ($Config["LLM_ENABLED"].Trim().ToLowerInvariant() -ne "true") {
        throw "LLM_ENABLED must be set to 'true' in backend/.env."
    }
}

function ConvertTo-CmdEnvPrefix {
    param(
        [Parameter(Mandatory = $true)]
        [hashtable]$Config
    )

    $segments = foreach ($key in $Config.Keys | Sort-Object) {
        $escapedValue = ([string]$Config[$key]).Replace('"', '\"')
        "set `"$key=$escapedValue`""
    }

    return ($segments -join " && ")
}

function Start-DevEnvironment {
    $repoRoot = $script:RepoRoot
    $backendDir = Join-Path $repoRoot "backend"
    $frontendDir = Join-Path $repoRoot "frontend"
    $backendPython = Join-Path $backendDir ".venv\Scripts\python.exe"
    $backendEnvPath = Join-Path $backendDir ".env"

    if (-not (Test-Path -LiteralPath $backendDir)) {
        throw "Backend directory not found: $backendDir"
    }

    if (-not (Test-Path -LiteralPath $frontendDir)) {
        throw "Frontend directory not found: $frontendDir"
    }

    if (-not (Test-Path -LiteralPath $backendPython)) {
        throw "Backend virtualenv Python not found: $backendPython"
    }

    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        throw "npm was not found in PATH."
    }

    $backendEnv = Read-DotEnvFile -EnvFilePath $backendEnvPath
    Assert-RequiredLlmConfig -Config $backendEnv
    $backendEnvPrefix = ConvertTo-CmdEnvPrefix -Config $backendEnv

    $backendCommand = @(
        "/k",
        "$backendEnvPrefix && cd /d `"$backendDir`" && `"$backendPython`" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
    )

    $frontendCommand = @(
        "/k",
        "cd /d `"$frontendDir`" && npm run dev -- -H 127.0.0.1 -p 3000"
    )

    Start-Process -FilePath "cmd.exe" -ArgumentList $backendCommand -WindowStyle Normal
    Start-Sleep -Seconds 1
    Start-Process -FilePath "cmd.exe" -ArgumentList $frontendCommand -WindowStyle Normal

    Write-Host ""
    Write-Host "Backend starting at:  http://127.0.0.1:8000"
    Write-Host "Frontend starting at: http://127.0.0.1:3000"
    Write-Host ""
    Write-Host "Two new terminal windows were opened for the backend and frontend."
}

if ($MyInvocation.InvocationName -ne ".") {
    Start-DevEnvironment
}
