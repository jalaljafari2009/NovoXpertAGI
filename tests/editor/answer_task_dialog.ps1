# SPDX-License-Identifier: MIT
# Windows only. Answers the native Forget modal for the E1 "forget" phase.
# Acts only on task dialogs inside Code.exe windows whose process command line contains
# $ProfileDir, the fresh --user-data-dir of the disposable test instance. Your other
# VS Code windows are never touched. It sends TDM_CLICK_BUTTON to that dialog's own window
# handle: no keystrokes and no focus change. $Plan lists "Button name=ID" pairs in order.
# Cancel is the standard ID 2; Electron numbers custom buttons from 100.
# Example: -Plan "Cancel=2;Forget checks=100"

param([string]$ProfileDir, [string]$Log, [string]$Plan, [int]$Seconds = 90)
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern System.IntPtr SendMessage(System.IntPtr h, int m, System.IntPtr w, System.IntPtr l);'
$A = [System.Windows.Automation.AutomationElement]; $S = [System.Windows.Automation.TreeScope]
$steps = @($Plan -split ';' | ForEach-Object { ,($_ -split '=') })
$end = (Get-Date).AddSeconds($Seconds); $i = 0
$dlgCond = New-Object System.Windows.Automation.PropertyCondition($A::ClassNameProperty, '#32770')
while ($i -lt $steps.Count -and (Get-Date) -lt $end) {
  $ids = @(Get-CimInstance Win32_Process -Filter "Name='Code.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($ProfileDir) } | ForEach-Object { [int]$_.ProcessId })
  foreach ($w in $A::RootElement.FindAll($S::Children, [System.Windows.Automation.Condition]::TrueCondition)) {
    if (-not ($ids -contains $w.Current.ProcessId)) { continue }
    foreach ($dlg in $w.FindAll($S::Children, $dlgCond)) {
      if (-not ($ids -contains $dlg.Current.ProcessId) -or $i -ge $steps.Count) { continue }
      $name = $steps[$i][0]; $id = [int]$steps[$i][1]
      $names = @($dlg.FindAll($S::Descendants, [System.Windows.Automation.Condition]::TrueCondition) | ForEach-Object { $_.Current.Name } | Where-Object { $_ })
      if (-not ($names -contains $name)) { continue }
      ("{0} dialog pid={1} contents='{2}' -> {3} (id {4})" -f (Get-Date -Format HH:mm:ss), $dlg.Current.ProcessId, ($names -join ' | '), $name, $id) | Out-File -Append -FilePath $Log -Encoding utf8
      [void][W.U]::SendMessage([IntPtr]$dlg.Current.NativeWindowHandle, 0x0400 + 102, [IntPtr]$id, [IntPtr]::Zero)
      $i++; Start-Sleep -Milliseconds 2500
    }
  }
  Start-Sleep -Milliseconds 400
}
"answered=$i of $($steps.Count)" | Out-File -Append -FilePath $Log -Encoding utf8
