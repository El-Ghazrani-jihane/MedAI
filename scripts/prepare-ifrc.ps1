# Telechargement explicite sur le poste local, verification hors ligne dans Docker.
# Aucun PDF, fichier .env ou journal n'est envoye a un service externe.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Name = "IFRC International First Aid, Resuscitation and Education Guidelines 2025.pdf"
$Url = "https://www.ifrc.org/sites/default/files/2026-03/IFRC%20International%20First%20Aid,%20Resuscitation%20and%20Education%20Guidelines%202025.pdf"
$Knowledge = Join-Path $Root "data/knowledge"
$Stage = Join-Path $Knowledge "ifrc-download.pdf"
$Target = Join-Path (Join-Path $Root "docs") $Name
Push-Location $Root
try {
    New-Item -ItemType Directory -Force -Path $Knowledge, (Join-Path $Root "docs") | Out-Null
    try {
        Write-Host "Telechargement du PDF depuis IFRC..."
        Invoke-WebRequest -Uri $Url -OutFile $Stage -UseBasicParsing
        Write-Host "Verification du PDF avant remplacement..."
        docker compose --profile rag run --rm --no-deps knowledge verify-ifrc --file /data/knowledge/ifrc-download.pdf
        if ($LASTEXITCODE -ne 0) { throw "Verification IFRC echouee. Fichier d'origine conserve." }
        if (Test-Path -LiteralPath $Target) {
            $Backup = Join-Path $Knowledge ("ifrc-backup-" + [guid]::NewGuid().ToString() + ".pdf")
            Copy-Item -LiteralPath $Target -Destination $Backup
            Write-Host "Ancien fichier sauvegarde dans $Backup"
        }
        Move-Item -LiteralPath $Stage -Destination $Target -Force
        Write-Host "PDF IFRC remplace localement. SHA-256:"
        (Get-FileHash -Algorithm SHA256 -LiteralPath $Target).Hash
    } finally {
        if (Test-Path -LiteralPath $Stage) { Remove-Item -LiteralPath $Stage }
    }
} finally {
    Pop-Location
}
