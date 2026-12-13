$names = @(
    'TwitterBookmarkWeeklyScan',
    'hiring-twitter-weekly',
    'hiring-weekly',
    'opportunities-twitter-weekly',
    'opportunities-weekly',
    'TaskDigest Weekly'
)
$rows = @()
foreach ($n in $names) {
    $t = Get-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue
    if (-not $t) { continue }
    $info = Get-ScheduledTaskInfo -TaskName $n
    $trig = ($t.Triggers | ForEach-Object {
        $cls = $_.CimClass.CimClassName
        if ($cls -match 'Weekly') { "weekly on " + (($_.DaysOfWeek -join ',') + " at " + $_.StartBoundary) }
        elseif ($cls -match 'Daily') { "daily at " + $_.StartBoundary }
        elseif ($cls -match 'Time') { "once at " + $_.StartBoundary }
        else { $cls + " " + $_.StartBoundary }
    }) -join '; '
    $act = ($t.Actions | ForEach-Object { $_.Execute + " " + $_.Arguments }) -join ' | '
    $rows += [pscustomobject]@{
        Task      = $n
        State     = $t.State
        Trigger   = $trig
        LastRun   = $info.LastRunTime
        LastResult = $info.LastTaskResult
        NextRun   = $info.NextRunTime
        Action    = $act
    }
}
$rows | Format-List