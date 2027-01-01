param([string]$Base = "http://127.0.0.1:5173/v1")
$ErrorActionPreference = "Stop"
# Six sessions fictives et independantes. Aucun appel aux secours.
# Aucun modele a telecharger, aucun changement de volume ou de Qdrant.
$Cases = @(
    @{Scenario="arret_cardiaque"; Prompt="Mon pere vient de s'effondrer devant moi et ne respire plus. Que dois-je faire ?"; Question="consciousness"},
    @{Scenario="etouffement"; Prompt="Mon frere s'etouffe en mangeant et n'arrive plus a parler. Comment puis-je l'aider ?"; Question="can_cough"},
    @{Scenario="hemorragie"; Prompt="Mon ami s'est profondement coupe le bras et saigne enormement. Que dois-je faire ?"; Question="visible_wound"},
    @{Scenario="brulure"; Prompt="Je me suis brulee la main avec de l'eau bouillante. Comment dois-je reagir ?"; Question="burn_blisters"},
    @{Scenario="inconscience"; Prompt="Une personne vient de s'evanouir devant moi, mais elle respire normalement. Que dois-je faire ?"; Question="breathing_normal"},
    @{Scenario="avc"; Prompt="Ma mere a soudainement le visage affaisse d'un cote et des difficultes a parler. Que dois-je faire ?"; Question="arm_weakness"}
)
function Send-Turn($Url, $Headers, $Revision, $Value) {
    $Body = @{kind="text"; value=$Value; revision=$Revision} | ConvertTo-Json -Compress
    Invoke-RestMethod $Url -Headers $Headers -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($Body))
}
foreach ($Case in $Cases) {
    $Headers = @{"X-MedAI-Action"="1"}
    $Session = Invoke-RestMethod "$Base/sessions" -Method Post -Headers $Headers -ContentType "application/json" -Body '{"language":"fr","save_history":false}'
    $Headers["Authorization"] = "Bearer " + $Session.token
    $Url = "$Base/sessions/$($Session.session_id)"
    try {
        $R = Send-Turn "$Url/messages" $Headers $Session.revision $Case.Prompt
        if ($R.scenario -ne $Case.Scenario -or $R.scenario_confirmed -or $R.protocol) {
            throw "Classification initiale inattendue pour $($Case.Scenario): $($R.scenario)"
        }
        $R = Send-Turn "$Url/messages" $Headers $R.revision "oui"
        if ($R.observation_question -ne $Case.Question -or -not $R.scenario_confirmed) {
            throw "Question attendue $($Case.Question), obtenue $($R.observation_question)."
        }
        if ($Case.Scenario -eq "etouffement") {
            $R = Send-Turn "$Url/messages" $Headers $R.revision "Quel medicament lui donner ?"
            if ($R.scenario -ne "etouffement" -or $R.observation_question -ne "can_cough" -or $R.protocol) {throw "Question medicament a modifie le scenario."}
        }
        $Count = 0
        while ($R.observation_question -and $Count -lt 8) {
            $Answer = if ($R.observation_question -eq "victim") {"adulte"} else {"oui"}
            $R = Send-Turn "$Url/messages" $Headers $R.revision $Answer
            if ($R.scenario -ne $Case.Scenario -or $R.protocol) {throw "Derive du scenario ou lancement clinique inattendu."}
            $Count++
        }
        if ($R.observation_question) {throw "Questionnaire non termine."}
        $B = Invoke-RestMethod "$Url/bilan" -Headers $Headers
        if ($B.scenario_reported -ne $Case.Scenario) {throw "Bilan incompatible."}
        Write-Host ("OK {0} | premiere question {1} | {2} reponses | bilan" -f $Case.Scenario,$Case.Question,$Count) -ForegroundColor Green
    } finally {
        Invoke-RestMethod $Url -Method Delete -Headers $Headers | Out-Null
    }
}
Write-Host "6/6 parcours techniques valides. Ce test ne constitue pas une validation clinique."
