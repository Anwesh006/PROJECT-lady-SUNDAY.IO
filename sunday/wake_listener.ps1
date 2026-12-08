param(
    [string]$ServerUrl = "http://127.0.0.1:8765/api/command"
)

Add-Type -AssemblyName System.Speech

function Speak-Hinata {
    param([System.Speech.Synthesis.SpeechSynthesizer]$Synth, [string]$Text)
    $escaped = [System.Security.SecurityElement]::Escape($Text)
    $ssml = "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'><prosody pitch='+22%' rate='0.93' volume='90'>$escaped</prosody></speak>"
    $Synth.SpeakSsml($ssml)
}

$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $synth.SelectVoice("Microsoft Zira Desktop")
} catch {
    try { $synth.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Female) } catch {}
}

$installed = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()
if (-not $installed -or $installed.Count -eq 0) {
    Write-Host "[Error] No Windows Speech Recognizer is installed on this PC." -ForegroundColor Red
    Write-Host "Use the Browser Voice button in http://127.0.0.1:8765 instead!" -ForegroundColor Yellow
    Read-Host "Press Enter to close"
    exit 1
}

$recognizerInfo = $installed[0]
Write-Host "Using Speech Recognizer: $($recognizerInfo.Name) ($($recognizerInfo.Culture))" -ForegroundColor Cyan

try {
    $recognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine($recognizerInfo)
    $recognizer.SetInputToDefaultAudioDevice()
} catch {
    Write-Host "[Error] Could not open your microphone: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Check Windows Settings -> Privacy & security -> Microphone, and make sure your real mic (not AudioRelay Virtual Mic) is set as Default." -ForegroundColor Yellow
    Read-Host "Press Enter to close"
    exit 1
}

$wakeChoices = New-Object System.Speech.Recognition.Choices
$wakeChoices.Add("hey sunday")
$wakeChoices.Add("sunday")
$wakeChoices.Add("wake up sunday")
$wakeBuilder = New-Object System.Speech.Recognition.GrammarBuilder
$wakeBuilder.Culture = $recognizerInfo.Culture
$wakeBuilder.Append($wakeChoices)
$wakeGrammar = New-Object System.Speech.Recognition.Grammar($wakeBuilder)
$wakeGrammar.Name = "WakeWord"

$dictationGrammar = New-Object System.Speech.Recognition.DictationGrammar
$dictationGrammar.Name = "Dictation"
$dictationGrammar.Enabled = $false

$recognizer.LoadGrammar($wakeGrammar)
$recognizer.LoadGrammar($dictationGrammar)

Write-Host 'Lady Sunday (Hinata voice) is listening! Say "Hey Sunday" to wake her up. Press Ctrl+C to stop.' -ForegroundColor Green

$awaitingCommand = $false

while ($true) {
    $result = $recognizer.Recognize()
    if (-not $result) { continue }
    if ($result.Confidence -lt 0.35) { continue }

    $text = $result.Text.Trim()
    if (-not $text) { continue }

    if (-not $awaitingCommand) {
        if ($text.ToLower() -match "sunday") {
            Write-Host "[Sensei]: $text"
            Write-Host "[Sunday]: Wassap sensei"
            Speak-Hinata -Synth $synth -Text "Wassap sensei"
            $awaitingCommand = $true
            $wakeGrammar.Enabled = $false
            $dictationGrammar.Enabled = $true
        }
    } else {
        Write-Host "[Sensei]: $text"
        try {
            $body = @{ command = $text; speak = $false } | ConvertTo-Json
            $resp = Invoke-RestMethod -Uri $ServerUrl -Method Post -ContentType "application/json" -Body $body
            Write-Host "[Sunday]: $($resp.reply)"
            Speak-Hinata -Synth $synth -Text $resp.reply
        } catch {
            Write-Host "[Sunday]: U-um, I couldn't reach my server, sensei."
            Speak-Hinata -Synth $synth -Text "U-um, I couldn't reach my server, sensei."
        }
        $awaitingCommand = $false
        $dictationGrammar.Enabled = $false
        $wakeGrammar.Enabled = $true
    }
}
