param([string[]]$LogFiles)
if (-not $LogFiles) {
    $LogFiles = Get-ChildItem "$env:LOCALAPPDATA\victory\logs\*.log" | Select-Object -ExpandProperty FullName
}

$results = foreach ($file in $LogFiles) {
    if (-not (Test-Path $file)) { continue }
    $content = Get-Content $file -Encoding UTF8 -ErrorAction SilentlyContinue

    $fpsList = @()
    $prepList = @()
    $cpyMsList = @()
    $cpyMbList = @()
    $texMsList = @()
    $texMbList = @()
    $noRoomCount = 0
    $pressureCount = 0
    $droppedCount = 0
    $minFreeMib = [double]::MaxValue

    foreach ($line in $content) {
        if ($line -match 'no room') { $noRoomCount++ }
        if ($line -match 'host memory pressure') { $pressureCount++ }
        if ($line -match 'dropped\s+\d+\s+without a host pipeline') { $droppedCount++ }
        if ($line -match 'physical_free_mib=(\d+)') {
            $mib = [int]$Matches[1]
            if ($mib -lt $minFreeMib) { $minFreeMib = $mib }
        }
        if ($line -match '([\d\.]+)\s+fps,\s+([\d\.]+)\s+ms/frame\s+\(([\d\.]+)\s+preparing:\s+copies\s+([\d\.]+)\s+ms\s+([\d\.]+)\s+MB,\s+textures\s+([\d\.]+)\s+ms\s+([\d\.]+)\s+MB') {
            $fpsList += [double]$Matches[1]
            $prepList += [double]$Matches[3]
            $cpyMsList += [double]$Matches[4]
            $cpyMbList += [double]$Matches[5]
            $texMsList += [double]$Matches[6]
            $texMbList += [double]$Matches[7]
        }
    }

    if ($fpsList.Count -eq 0) {
        [PSCustomObject]@{
            File = Split-Path $file -Leaf
            MedianFPS = 0
            P5FPS = 0
            MeanPrep = 0
            CpyMs = 0
            CpyMB = 0
            CpyMsPerMB = 0
            TexMsPerMB = 0
            NoRoom = $noRoomCount
            MinFreeMB = if ($minFreeMib -ne [double]::MaxValue) { $minFreeMib } else { 'N/A' }
            Pressure = $pressureCount
            Dropped = $droppedCount
        }
    } else {
        $sorted = $fpsList | Sort-Object
        $median = $sorted[[Math]::Floor($sorted.Count / 2)]
        $p5 = $sorted[[Math]::Floor($sorted.Count * 0.05)]
        $meanPrep = ($prepList | Measure-Object -Average).Average
        $meanCpyMs = ($cpyMsList | Measure-Object -Average).Average
        $meanCpyMb = ($cpyMbList | Measure-Object -Average).Average
        $totCpyMs = ($cpyMsList | Measure-Object -Sum).Sum
        $totCpyMb = ($cpyMbList | Measure-Object -Sum).Sum
        $cpyRatio = if ($totCpyMb -gt 0) { $totCpyMs / $totCpyMb } else { 0 }

        $totTexMs = ($texMsList | Measure-Object -Sum).Sum
        $totTexMb = ($texMbList | Measure-Object -Sum).Sum
        $texRatio = if ($totTexMb -gt 0) { $totTexMs / $totTexMb } else { 0 }

        [PSCustomObject]@{
            File = Split-Path $file -Leaf
            MedianFPS = [Math]::Round($median, 2)
            P5FPS = [Math]::Round($p5, 2)
            MeanPrep = [Math]::Round($meanPrep, 2)
            CpyMs = [Math]::Round($meanCpyMs, 2)
            CpyMB = [Math]::Round($meanCpyMb, 2)
            CpyMsPerMB = [Math]::Round($cpyRatio, 4)
            TexMsPerMB = [Math]::Round($texRatio, 4)
            NoRoom = $noRoomCount
            MinFreeMB = if ($minFreeMib -ne [double]::MaxValue) { $minFreeMib } else { 'N/A' }
            Pressure = $pressureCount
            Dropped = $droppedCount
        }
    }
}

$results | Format-Table File, MedianFPS, P5FPS, MeanPrep, CpyMs, CpyMB, CpyMsPerMB, TexMsPerMB, NoRoom, MinFreeMB, Pressure, Dropped -AutoSize | Out-String -Width 200
