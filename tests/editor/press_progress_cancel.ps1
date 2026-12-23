# SPDX-License-Identifier: MIT
# Windows only. Presses Cancel on the real "NovoXpert V3 rehearsal" progress notification,
# once, for the E1 "cancel" phase. It reads only top-level windows owned by Code.exe
# processes whose command line contains $ProfileDir, the fresh --user-data-dir of the
# disposable test instance. Other windows are never queried. The press is the UI Automation
# Invoke pattern of that button: no keystrokes and no mouse input.
# The test profile needs "editor.accessibilitySupport": "on". Start the test instance with
# --disable-features=CalculateNativeWinOcclusion --disable-backgrounding-occluded-windows
# --disable-renderer-backgrounding. Otherwise a window covered by another one stops updating
# its accessibility tree and the button never appears there.
# $WorkerLog is workers.log beside the slowable Python: the press waits for the worker's first
# line there, because the notification can show before the worker process has started.
# $Log receives one JSON line per event.

param([string]$ProfileDir, [string]$Log, [string]$WorkerLog, [int]$Seconds = 90)
if (-not $ProfileDir -or -not $Log -or -not $WorkerLog) { throw 'ProfileDir, Log and WorkerLog are required.' }
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type -TypeDefinition @'
using System; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class NovoWin {
  delegate bool Cb(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(Cb cb, IntPtr l);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  public static IntPtr[] Of(int[] pids) {
    var found = new List<IntPtr>();
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p);
      if (IsWindowVisible(h) && Array.IndexOf(pids, (int)p) >= 0) found.Add(h); return true; }, IntPtr.Zero);
    return found.ToArray();
  }
}
'@
$A = [System.Windows.Automation.AutomationElement]; $S = [System.Windows.Automation.TreeScope]
$walker = [System.Windows.Automation.TreeWalker]::RawViewWalker
$button = New-Object System.Windows.Automation.AndCondition(
  (New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)),
  (New-Object System.Windows.Automation.PropertyCondition($A::NameProperty, 'Cancel')))
function Now { [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() }
function Write-Event($data) {
  [IO.File]::AppendAllText($Log, (($data | ConvertTo-Json -Compress) + "`n"), (New-Object Text.UTF8Encoding($false)))
}
$end = (Get-Date).AddSeconds($Seconds); $handles = @()
Write-Event @{event='waiting'; ms=(Now)}
while ((Get-Date) -lt $end) {
  if (-not $handles.Count) {
    $ids = @(Get-CimInstance Win32_Process -Filter "Name='Code.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($ProfileDir) } | ForEach-Object { [int]$_.ProcessId })
    if ($ids.Count) { $handles = @([NovoWin]::Of($ids)) }
  }
  foreach ($h in $handles) {
    try {
      foreach ($b in $A::FromHandle($h).FindAll($S::Descendants, $button)) {
        # Accept only a Cancel button that sits inside this command's notification.
        $chain = @(); $p = $walker.GetParent($b); $match = $null
        while ($p -and $chain.Count -lt 25) {
          $chain += ('{0}:{1}' -f $p.Current.ControlType.ProgrammaticName.Replace('ControlType.', ''), $p.Current.Name)
          if ($p.Current.ClassName -like '*monaco-list-row*' -and
              $p.Current.Name -like '*NovoXpert V3 rehearsal*, notification*') { $match = $p.Current.Name; break }
          $p = $walker.GetParent($p)
        }
        if (-not $match) { continue }
        $info = @{event='press'; window=[int64]$h; pid=$b.Current.ProcessId; button=$b.Current.Name
          class=$b.Current.ClassName; notification=$match; ancestors=$chain}
        while (-not (Test-Path -LiteralPath $WorkerLog) -and (Get-Date) -lt $end) { Start-Sleep -Milliseconds 50 }
        $pattern = $b.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
        $info.ms = (Now)
        $pattern.Invoke()
        Write-Event $info
        exit 0
      }
    } catch { Write-Event @{event='retry'; ms=(Now); error=[string]$_.Exception.Message}; $handles = @() }
  }
  Start-Sleep -Milliseconds 200
}
Write-Event @{event='not-found'; ms=(Now); windows=$handles.Count}
exit 1
