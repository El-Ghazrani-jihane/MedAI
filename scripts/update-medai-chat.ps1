# Mise a jour rapide de l'interface et du moteur de dialogue, sans toucher aux volumes.
param([switch]$NoRebuild)
$ErrorActionPreference = "Stop"
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    if (!$NoRebuild) {
        # Les services de stockage deja en cours ne sont ni reconstruits ni recrees.
        docker compose --profile llm up -d --no-deps ollama proxy
        if ($LASTEXITCODE -ne 0) { throw "Demarrage Ollama/proxy en echec." }
        docker compose --profile llm up -d --build --force-recreate --no-deps api frontend
        if ($LASTEXITCODE -ne 0) { throw "Reconstruction MedAI en echec." }
    }
    $Base = "http://127.0.0.1:5173"
    $Ready = $false
    for ($i=0; $i -lt 45; $i++) {
        try {
            $Page = Invoke-WebRequest -UseBasicParsing "$Base/?v=3.3.0" -Headers @{"Cache-Control"="no-cache"} -TimeoutSec 5
            $Health = Invoke-RestMethod "$Base/v1/health" -TimeoutSec 8
            if ($Page.Content -match 'name="medai-build" content="3\.3\.0"' -and $Health.version -eq "3.3.0" -and $Health.redis -and $Health.qdrant.status -eq "ok") {
                $Ready = $true
                break
            }
        } catch {}
        Start-Sleep -Seconds 2
    }
    if (!$Ready) { throw "Interface ou API 3.3.0 non disponible. Verifiez git branch, docker compose ps et logs api frontend." }
    Write-Host "Frontend et API 3.3.0 : OK."
    Write-Host "Qdrant : $($Health.qdrant.documentary_points) points documentaires ; Redis : OK."
    # Un appel anonyme ne peut pas recuperer un compte : verifie que la route de compte existe.
    try {
        Invoke-WebRequest -UseBasicParsing "$Base/v1/accounts/me" -TimeoutSec 5 | Out-Null
        throw "Le compte anonyme aurait du etre refuse."
    } catch {
        if (!$_.Exception.Response -or [int]$_.Exception.Response.StatusCode -ne 401) { throw }
    }
    Write-Host "Authentification accessible ; compte anonyme refuse comme prevu."
    docker compose exec -T api python -m app.diagnostics check-accounts-db
    if ($LASTEXITCODE -ne 0) { throw "Test comptes PostgreSQL en echec." }
    docker compose exec -T api python -m app.diagnostics check-accounts-http
    if ($LASTEXITCODE -ne 0) { throw "Test authentification HTTP et historique en echec." }

    # Mesure du dialogue sur le PC de l'utilisateur, uniquement avec des phrases fictives.
    $Session = Invoke-RestMethod "$Base/v1/sessions" -Method Post -ContentType "application/json" -Body '{"language":"fr"}'
    $Headers = @{Authorization = "Bearer " + $Session.token}
    $Clock = [Diagnostics.Stopwatch]::StartNew()
    try {
        $Body = @{kind="text";value="Il perd beaucoup de sang";revision=$Session.revision} | ConvertTo-Json
        $Result = Invoke-RestMethod "$Base/v1/sessions/$($Session.session_id)/messages" -Headers $Headers -Method Post -ContentType "application/json" -Body $Body
        $Clock.Stop()
        if ($Result.classification -ne "rule" -or $null -ne $Result.protocol -or $Result.scenario_confirmed) { throw "Chemin NLP rapide non conforme." }
        Write-Host "NLP local : $($Result.response_ms) ms cote API, $($Clock.ElapsedMilliseconds) ms depuis Windows."
        $Clock.Restart()
        $Body = @{kind="text";value="Simulation technique sans situation decrite";revision=$Result.revision} | ConvertTo-Json
        $Result = Invoke-RestMethod "$Base/v1/sessions/$($Session.session_id)/messages" -Headers $Headers -Method Post -ContentType "application/json" -Body $Body
        $Clock.Stop()
        if ($null -ne $Result.protocol -or $Result.scenario_confirmed) { throw "La classification ne doit pas activer la fiche." }
        Write-Host "Message non reconnu : $($Result.classification), $($Result.response_ms) ms cote API, $($Clock.ElapsedMilliseconds) ms depuis Windows."
        Write-Host "Budget inference IA : $($Health.chat_intent_budget_seconds) secondes."
    } finally {
        Invoke-RestMethod "$Base/v1/sessions/$($Session.session_id)" -Headers $Headers -Method Delete | Out-Null
    }
    # Regression : phrase paniquee sans symptome precis, puis dialogue naturel.
    $Session = Invoke-RestMethod "$Base/v1/sessions" -Method Post -ContentType "application/json" -Body '{"language":"fr"}'
    $Headers = @{Authorization = "Bearer " + $Session.token}
    try {
        $Body = @{kind="text";value="Une personne est en train de mourir";revision=$Session.revision} | ConvertTo-Json
        $Result = Invoke-RestMethod "$Base/v1/sessions/$($Session.session_id)/messages" -Method Post -Headers $Headers -ContentType "application/json" -Body $Body
        if ($Result.classification -ne "distress" -or $Result.observation_question -ne "consciousness" -or $Result.protocol) { throw "Triage de detresse non conforme." }
        Write-Host "Detresse : $($Result.response_ms) ms ; question conscience OK."
        $Body = @{kind="text";value="Il ne repond plus";revision=$Result.revision} | ConvertTo-Json
        $Result = Invoke-RestMethod "$Base/v1/sessions/$($Session.session_id)/messages" -Method Post -Headers $Headers -ContentType "application/json" -Body $Body
        if ($Result.observation_question -ne "breathing_normal" -or $Result.observations.consciousness -ne "non" -or $Result.protocol) { throw "Progression de dialogue non conforme." }
        Write-Host "Dialogue : question respiration OK ; aucun geste invente."
    } finally {
        Invoke-RestMethod "$Base/v1/sessions/$($Session.session_id)" -Headers $Headers -Method Delete | Out-Null
    }
    # Auto-secours et export PDF : donnees de simulation, aucun fichier conserve.
    $Session = Invoke-RestMethod "$Base/v1/sessions" -Method Post -ContentType "application/json" -Body '{"language":"fr"}'
    $Headers = @{Authorization = "Bearer " + $Session.token}
    $TempFile = [IO.Path]::GetTempFileName()
    try {
        $Body = @{kind="text";value="Je me suis brule la main";revision=$Session.revision} | ConvertTo-Json
        $Result = Invoke-RestMethod "$Base/v1/sessions/$($Session.session_id)/messages" -Method Post -Headers $Headers -ContentType "application/json" -Body $Body
        if ($Result.subject -ne "self" -or $Result.scenario -ne "brulure" -or $Result.protocol) { throw "Auto-secours non conforme." }
        Invoke-WebRequest -UseBasicParsing "$Base/v1/sessions/$($Session.session_id)/bilan/pdf?revision=$($Result.revision)" -Headers $Headers -OutFile $TempFile
        $Bytes = [IO.File]::ReadAllBytes($TempFile)
        if ($Bytes.Length -lt 5 -or [Text.Encoding]::ASCII.GetString($Bytes,0,5) -ne "%PDF-") { throw "Export PDF non conforme." }
        Write-Host "Auto-secours et telechargement PDF : OK."
    } finally {
        Remove-Item $TempFile -ErrorAction SilentlyContinue
        Invoke-RestMethod "$Base/v1/sessions/$($Session.session_id)" -Headers $Headers -Method Delete | Out-Null
    }
    Write-Host "Ouvrez http://127.0.0.1:5173/ et faites Ctrl+F5. Le pied de page doit indiquer MedAI 3.3.0."
    Write-Host "Ne pas relancer les embeddings ou supprimer les volumes."
} finally { Pop-Location }
