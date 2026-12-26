# Mise en service locale reproductible, sans effacer les volumes ni les fichiers de session.
# Exemples : .\scripts\setup-medai.ps1
#            .\scripts\setup-medai.ps1 -SkipIFRC -SkipModels
param(
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_.:/-]{0,100}$')][string]$Model = "qwen2.5:3b",
    [switch]$SkipIFRC,
    [switch]$SkipModels
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Push-Location $Root

function Run-Compose([string[]]$Arguments) {
    & docker compose @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Docker Compose : commande en echec ($($Arguments -join ' ')). Relancez le script apres correction ; aucun volume ne sera efface." }
}
function Set-LocalOption([string]$Key, [string]$Value) {
    $path = Join-Path $Root ".env"
    $content = [IO.File]::ReadAllText($path)
    $pattern = "(?m)^\s*" + [regex]::Escape($Key) + "=.*$"
    if ([regex]::IsMatch($content, $pattern)) {
        $content = [regex]::Replace($content, $pattern, "$Key=$Value")
    } else {
        $content = $content.TrimEnd() + [Environment]::NewLine + "$Key=$Value" + [Environment]::NewLine
    }
    [IO.File]::WriteAllText($path, $content, (New-Object System.Text.UTF8Encoding($false)))
    # L'environnement du processus actuel a priorite sur .env pour Compose.
    [Environment]::SetEnvironmentVariable($Key, $Value, "Process")
}
function Wait-Http([string]$Url) {
    for ($i=0; $i -lt 60; $i++) {
        try { return Invoke-RestMethod -Uri $Url -TimeoutSec 5 }
        catch { Start-Sleep -Seconds 2 }
    }
    throw "Service inaccessible : $Url. Verifiez docker compose ps."
}
try {
    if (!(Test-Path -LiteralPath ".env")) {
        throw "Le fichier .env local est requis. Copiez .env.example et configurez PostgreSQL avant de continuer."
    }
    & docker info --format '{{.ServerVersion}}'
    if ($LASTEXITCODE -ne 0) { throw "Demarrez Docker Desktop avant de continuer." }
    Run-Compose @("config","--quiet")
    Write-Host "[1/5] Qdrant et catalogue documentaire (sans nouveaux embeddings)"
    Run-Compose @("up","-d","qdrant")
    Run-Compose @("--profile","rag","build","knowledge")
    # Le code Python reste dans l'image : compatible Windows PowerShell 5.1.
    Run-Compose @("--profile","rag","run","--rm","--no-deps","--entrypoint","python","knowledge","-m","app.diagnostics","wait-qdrant")
    Run-Compose @("--profile","rag","run","--rm","knowledge","init")
    Run-Compose @("--profile","rag","run","--rm","knowledge","enrich")
    Run-Compose @("--profile","rag","run","--rm","knowledge","audit")

    if (!$SkipModels) {
        Write-Host "[2/5] Ollama : installation locale de $Model"
        Set-LocalOption "OLLAMA_MODEL" $Model
        Set-LocalOption "OLLAMA_TIMEOUT_SECONDS" "45"
        Run-Compose @("--profile","llm","stop","ollama")
        Run-Compose @("--profile","models","run","--rm","--no-deps","ollama-model")
        Write-Host "[3/5] Whisper : installation locale et activation ASR"
        Run-Compose @("--profile","models","run","--rm","--no-deps","whisper-model")
        Set-LocalOption "WITH_ASR" "1"
        Set-LocalOption "ASR_ENABLED" "true"
    } else {
        Write-Host "[2/5, 3/5] Installation des modeles ignoree sur demande."
    }
    Write-Host "[4/5] Reconstruction API et frontend, connexion au reseau RAG"
    Run-Compose @("--profile","llm","up","-d","--build")
    $health = Wait-Http "http://127.0.0.1:5173/v1/health"
    # Le premier HTTP 200 ne signifie pas que tous les services ont demarre.
    $ready = $false
    for ($i=0; $i -lt 60; $i++) {
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:5173/v1/health" -TimeoutSec 12
            $ready = ($health.qdrant.status -eq "ok" -and $health.redis -eq $true)
            if (!$SkipModels) {
                $ready = ($ready -and $health.ollama_model_ready -eq $true -and $health.asr_model_ready -eq $true)
            }
            if ($ready) { break }
        } catch { $ready = $false }
        Start-Sleep -Seconds 2
    }
    $health | ConvertTo-Json -Depth 6
    if (!$ready) { throw "Demarrage incomplet. Consultez /v1/health et docker compose logs --tail=50 api ollama qdrant." }
    Wait-Http "http://127.0.0.1:6333/collections" | Out-Null
    Wait-Http "http://127.0.0.1:8000/health" | Out-Null
    Wait-Http "http://127.0.0.1:8000/health/postgres" | Out-Null

    Write-Host "[5/5] Verification de la source IFRC et indexation incrementale"
    if (!$SkipIFRC) {
        & docker compose --profile rag run --rm --no-deps knowledge verify-ifrc
        if ($LASTEXITCODE -ne 0) {
            & (Join-Path $PSScriptRoot "prepare-ifrc.ps1")
        }
        # Ne retelecharge pas BGE-M3 s'il est deja disponible.
        & docker compose --profile rag run --rm --no-deps --entrypoint python knowledge -m app.diagnostics check-bge
        if ($LASTEXITCODE -ne 0) {
            Run-Compose @("--profile","rag","run","--rm","--no-deps","knowledge-model","download-model")
        }
        Run-Compose @("--profile","rag","run","--rm","--no-deps","knowledge","extract")
        # IFRC est volumineux. Reutilise les points deja indexes, reprend apres interruption.
        Run-Compose @("--profile","rag","run","--rm","knowledge","index")
    } else {
        Write-Host "IFRC ignore sur demande ; le corpus peut rester incomplet."
    }
    Run-Compose @("--profile","rag","run","--rm","knowledge","review")
    if ($SkipModels) { & (Join-Path $PSScriptRoot "verify-medai.ps1") }
    else { & (Join-Path $PSScriptRoot "verify-medai.ps1") -AvecModeles }
    $audit = Get-Content -LiteralPath "data/knowledge/audit.json" -Raw | ConvertFrom-Json
    if ($audit.catalog_outdated_points -ne 0) { throw "Catalogue documentaire non actualise." }
    if (!$SkipIFRC -and (!$audit.manifest_complete -or $audit.index_state -ne "indexed")) {
        throw "Corpus documentaire incomplet : consultez data/knowledge/audit.json."
    }
    $health = Wait-Http "http://127.0.0.1:5173/v1/health"
    if ($health.qdrant.status -ne "ok") { throw "Qdrant non disponible pour l'API." }
    if (!$SkipModels -and (!$health.ollama_model_ready -or !$health.asr_model_ready)) {
        throw "Un modele local est indisponible. Consultez /v1/health et docker compose logs api ollama."
    }
    Write-Host "Interface : http://127.0.0.1:5173"
    Write-Host "Qdrant : http://127.0.0.1:6333/dashboard"
    Write-Host "Installation technique controlee. Les fiches cliniques doivent toujours etre validees par un professionnel habilite."
} finally { Pop-Location }
