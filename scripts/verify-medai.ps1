param([switch]$AvecEmbeddings)
$ErrorActionPreference = "Stop"
Push-Location (Split-Path -Parent $PSScriptRoot)
function Check-Exit {
    if ($LASTEXITCODE -ne 0) { throw "Commande Docker en echec." }
}
try {
    docker compose config --quiet
    Check-Exit
    docker compose --profile rag run --rm --no-deps --entrypoint python knowledge -m unittest discover -s tests -v
    Check-Exit
    docker compose run --rm --no-deps api python -m unittest discover -s tests_agent -v
    Check-Exit
    docker compose --profile rag run --rm knowledge audit
    Check-Exit
    if ($AvecEmbeddings) {
        docker compose --profile rag run --rm knowledge search "Reconnaissance de l'arret cardiaque chez un adulte" --issuer ERC --scenario arret_cardiaque --focus reconnaissance --limit 3
        Check-Exit
    }
    $Base = "http://localhost:5173/v1"
    Invoke-RestMethod "$Base/health" | ConvertTo-Json -Depth 6
    $Session = Invoke-RestMethod "$Base/sessions" -Method Post -ContentType "application/json" -Body '{"language":"fr"}'
    $Headers = @{Authorization = "Bearer " + $Session.token}
    try {
        $Body = @{kind="text";value="Simulation : arret cardiaque";revision=$Session.revision} | ConvertTo-Json
        $Result = Invoke-RestMethod "$Base/sessions/$($Session.session_id)/messages" -Headers $Headers -Method Post -ContentType "application/json" -Body $Body
        if ($Result.scenario_confirmed -or $null -ne $Result.protocol -or $Result.mode -ne "clarify") { throw "Le classifieur ne doit jamais ouvrir de fiche automatiquement." }
        Write-Host "Test API reel : suggestion sans guidage automatique OK."
    } finally {
        Invoke-RestMethod "$Base/sessions/$($Session.session_id)" -Headers $Headers -Method Delete | Out-Null
    }
    Write-Host "Verification technique terminee. Ne constitue pas une validation clinique."
} finally { Pop-Location }
