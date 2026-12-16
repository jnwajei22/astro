$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
try {
    Add-Type -AssemblyName System.Speech
    $en = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() |
        Where-Object { $_.Culture.TwoLetterISOLanguageName -eq 'en' } |
        Sort-Object { $_.Culture.Name -ne 'en-US' } | Select-Object -First 1
    if (!$en) { throw 'Install English speech recognition in Windows language settings.' }
    $engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new($en)
    $builder = [System.Speech.Recognition.GrammarBuilder]::new()
    $builder.Culture = $en.Culture
    $builder.Append([System.Speech.Recognition.Choices]::new([string[]]@('Astro','Hey Astro')))
    $wake = [System.Speech.Recognition.Grammar]::new($builder)
    $dictation = [System.Speech.Recognition.DictationGrammar]::new()
    $engine.LoadGrammar($wake)
    $engine.LoadGrammar($dictation)
    $voice = [System.Speech.Synthesis.SpeechSynthesizer]::new()
    [Console]::WriteLine('READY')
    while ($null -ne ($line = [Console]::ReadLine())) {
        $job = ConvertFrom-Json -InputObject $line
        if ($job.mode -eq 'say') {
            $voice.Speak([string]$job.text)
            [Console]::WriteLine('OK')
            continue
        }
        $idle = $job.mode -eq 'wake'
        $wake.Enabled = $idle
        $dictation.Enabled = !$idle
        if (!$idle) {
            $engine.EndSilenceTimeout = [TimeSpan]::FromMilliseconds(950)
            $engine.EndSilenceTimeoutAmbiguous = [TimeSpan]::FromMilliseconds(1400)
        }
        $engine.SetInputToDefaultAudioDevice()
        try {
            $result = $engine.Recognize([TimeSpan]::FromSeconds(8))
        } finally { $engine.SetInputToNull() }
        $heard = ''
        if ($result -and (!$idle -or $result.Confidence -ge 0.75)) {
            $heard = $result.Text
        }
        if (!$idle -and $heard) {
            $score = $result.Confidence.ToString([Globalization.CultureInfo]::InvariantCulture)
            [Console]::WriteLine('SCORE ' + $score + ' ' + $heard)
        } else {
            [Console]::WriteLine('TEXT ' + $heard)
        }
    }
} catch {
    [Console]::WriteLine('ERROR ' + ($_.Exception.Message -replace '[\r\n]', ' '))
    exit 1
}
