# Génère et ouvre l'atelier de rédaction clinique local. N'indexe aucun protocole.
$ErrorActionPreference = "Stop"
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    docker info --format '{{.ServerVersion}}'
    if ($LASTEXITCODE -ne 0) { throw "Demarrez Docker Desktop, puis relancez cette commande." }
    docker compose --profile rag build knowledge
    if ($LASTEXITCODE -ne 0) { throw "Construction de knowledge en echec." }
    docker compose --profile rag run --rm knowledge review-workspace
    if ($LASTEXITCODE -ne 0) { throw "Export de l'atelier en echec." }
    $editor = Join-Path (Get-Location) "data\knowledge\review-workspace\atelier.html"
    if (-not (Test-Path -LiteralPath $editor -PathType Leaf)) { throw "Atelier introuvable." }
    Write-Host "Atelier local : $editor"
    Write-Host "Brouillons uniquement. Aucune fiche approuvee ni publiee."
    Start-Process -FilePath $editor
}
finally {
    Pop-Location
}
