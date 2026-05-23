$ErrorActionPreference = "Stop"

. "$PSScriptRoot/../start-dev.ps1"

function Assert-True {
    param(
        [bool]$Condition,
        [string]$Message
    )

    if (-not $Condition) {
        throw $Message
    }
}

function Assert-Equal {
    param(
        $Actual,
        $Expected,
        [string]$Message
    )

    if ($Actual -ne $Expected) {
        throw "$Message Expected '$Expected' but got '$Actual'."
    }
}

function Assert-ThrowsLike {
    param(
        [scriptblock]$Action,
        [string]$ExpectedSubstring,
        [string]$Message
    )

    try {
        & $Action
    }
    catch {
        Assert-True ($_.Exception.Message -like "*$ExpectedSubstring*") $Message
        return
    }

    throw "$Message Expected an exception containing '$ExpectedSubstring'."
}

$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("start-dev-tests-" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tempRoot | Out-Null

try {
    $envFile = Join-Path $tempRoot ".env"
    @(
        "# Comment line"
        "LLM_ENABLED=true"
        "LLM_API_KEY=test-key"
        "LLM_BASE_URL=https://example.test/v1"
        "LLM_MODEL=test-model"
        "EMPTY_VALUE="
        "SPACED = spaced-value"
    ) | Set-Content -Path $envFile

    $parsed = Read-DotEnvFile -EnvFilePath $envFile
    Assert-Equal $parsed["LLM_ENABLED"] "true" "Read-DotEnvFile should parse simple values."
    Assert-Equal $parsed["LLM_API_KEY"] "test-key" "Read-DotEnvFile should read API key."
    Assert-Equal $parsed["LLM_BASE_URL"] "https://example.test/v1" "Read-DotEnvFile should read base URL."
    Assert-Equal $parsed["LLM_MODEL"] "test-model" "Read-DotEnvFile should read model."
    Assert-Equal $parsed["EMPTY_VALUE"] "" "Read-DotEnvFile should preserve empty values."
    Assert-Equal $parsed["SPACED"] "spaced-value" "Read-DotEnvFile should trim key/value whitespace."

    Assert-ThrowsLike { Read-DotEnvFile -EnvFilePath (Join-Path $tempRoot "missing.env") } "backend/.env file not found" "Read-DotEnvFile should fail when the env file is missing."
    Assert-ThrowsLike { Assert-RequiredLlmConfig -Config @{ LLM_ENABLED = "true"; LLM_API_KEY = ""; LLM_BASE_URL = "https://example.test/v1"; LLM_MODEL = "" } } "Missing required backend/.env keys" "Assert-RequiredLlmConfig should fail when required values are blank."
    Assert-ThrowsLike { Assert-RequiredLlmConfig -Config @{ LLM_ENABLED = "false"; LLM_API_KEY = "test-key"; LLM_BASE_URL = "https://example.test/v1"; LLM_MODEL = "test-model" } } "LLM_ENABLED must be set to 'true'" "Assert-RequiredLlmConfig should require LLM_ENABLED=true."

    Assert-RequiredLlmConfig -Config $parsed
    Write-Host "start-dev tests passed"
}
finally {
    if (Test-Path -LiteralPath $tempRoot) {
        Remove-Item -LiteralPath $tempRoot -Recurse -Force
    }
}
