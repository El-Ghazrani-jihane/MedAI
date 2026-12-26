param([switch]$AvecEmbeddings,[switch]$AvecModeles)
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
    # Les trois chemins doivent etre accessibles depuis Windows.
    Invoke-RestMethod "http://127.0.0.1:8000/health" | Out-Null
    $Postgres = Invoke-RestMethod "http://127.0.0.1:8000/health/postgres"
    if ($Postgres.status -ne "OK") { throw "PostgreSQL inaccessible depuis FastAPI." }
    Write-Host "Connexion interne FastAPI - PostgreSQL : OK."
    docker compose exec -T api python -m app.diagnostics check-accounts-db
    Check-Exit
    Write-Host "Comptes, historique SQL, isolation et suppression des donnees de test : OK."
    $collections = Invoke-RestMethod "http://127.0.0.1:6333/collections"
    if ($collections.status -ne "ok") { throw "Qdrant inaccessible via le proxy local." }
    $Base = "http://127.0.0.1:5173/v1"
    $Health = Invoke-RestMethod "$Base/health"
    $Health | ConvertTo-Json -Depth 6
    if ($Health.qdrant.status -ne "ok") { throw "Qdrant non disponible depuis FastAPI." }
    $Session = Invoke-RestMethod "$Base/sessions" -Method Post -ContentType "application/json" -Body '{"language":"fr"}'
    $Headers = @{Authorization = "Bearer " + $Session.token}
    try {
        $Body = @{kind="text";value="Simulation : arret cardiaque";revision=$Session.revision} | ConvertTo-Json
        $Result = Invoke-RestMethod "$Base/sessions/$($Session.session_id)/messages" -Headers $Headers -Method Post -ContentType "application/json" -Body $Body
        if ($Result.scenario_confirmed -or $null -ne $Result.protocol -or $Result.mode -ne "clarify") { throw "Le classifieur ne doit jamais ouvrir de fiche automatiquement." }
        if ($Result.scenario -ne "arret_cardiaque") { throw "Scenario attendu non reconnu." }
        $Body = @{kind="text";value="oui";revision=$Result.revision} | ConvertTo-Json
        $Result = Invoke-RestMethod "$Base/sessions/$($Session.session_id)/messages" -Headers $Headers -Method Post -ContentType "application/json" -Body $Body
        if ($null -ne $Result.protocol) { throw "La confirmation textuelle ne doit jamais ouvrir de fiche." }
        foreach ($value in @("C est un adulte","Il me repond","Il respire normalement")) {
            $Body = @{kind="text";value=$value;revision=$Result.revision} | ConvertTo-Json
            $Result = Invoke-RestMethod "$Base/sessions/$($Session.session_id)/messages" -Headers $Headers -Method Post -ContentType "application/json" -Body $Body
            if ($null -ne $Result.protocol) { throw "Le texte ne doit jamais ouvrir de fiche." }
        }
        $Bilan = Invoke-RestMethod "$Base/sessions/$($Session.session_id)/bilan" -Headers $Headers
        if ($Bilan.victim -ne "adulte" -or $Bilan.consciousness_reported -ne "oui" -or $Bilan.breathing_normal_reported -ne "oui") { throw "Bilan conversationnel non mis a jour." }
        if ($AvecModeles) {
            # Aucun mot declencheur de regle : verifie le chemin zero-shot.
            $Body = @{kind="text";value="Simulation technique sans situation decrite";revision=$Result.revision} | ConvertTo-Json
            $Result = Invoke-RestMethod "$Base/sessions/$($Session.session_id)/messages" -Headers $Headers -Method Post -ContentType "application/json" -Body $Body
            if ($Result.classification -ne "ollama" -or $null -ne $Result.protocol) {
                throw "Le moteur Ollama n'a pas fourni de classification structuree."
            }
            Write-Host "Inference Ollama locale : OK."
        }
        Write-Host "Test API reel : classification, 3 reponses successives et bilan sans guidage automatique OK."
    } finally {
        Invoke-RestMethod "$Base/sessions/$($Session.session_id)" -Headers $Headers -Method Delete | Out-Null
    }
    if ($AvecModeles) {
        if (!$Health.ollama_model_ready -or !$Health.asr_model_ready) { throw "Modeles locaux non prets." }
        # Fichier WAV synthetique (silence) : charge Whisper et teste le chemin audio,
        # sans microphone ni donnee de personne. Ce n'est pas une mesure de precision ASR.
        docker compose exec -T api python -m app.diagnostics check-asr
        Check-Exit
        Write-Host "Chargement et chemin audio Whisper local : OK."
    }
    Write-Host "Verification technique terminee. Ne constitue pas une validation clinique."
} finally { Pop-Location }
