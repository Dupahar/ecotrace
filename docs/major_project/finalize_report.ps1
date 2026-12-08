# Opens the report in Word, updates the TOC, list of figures, list of tables and all fields, saves,
# and exports a PDF next to the .docx. Uses its own Word instance and quits it afterwards.
param([string]$Docx = "$PSScriptRoot\EcoTrace_Major_Project_Report.docx")
$path = (Resolve-Path $Docx).Path
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  $d = $w.Documents.Open($path, $false, $false)
  foreach ($id in -20, -21, -22) {
    $st = $d.Styles.Item($id)
    $st.Font.Name = "Times New Roman"; $st.Font.Size = 12
    $pf = $st.ParagraphFormat
    $pf.SpaceBefore = 0; $pf.SpaceAfter = 3; $pf.LineSpacingRule = 0; $pf.Alignment = 0
  }
  $d.Styles.Item(-20).Font.Bold = $true
  $d.Repaginate()
  foreach ($i in 1..2) {
    $d.TablesOfContents | ForEach-Object { $_.Update() }
    $d.Fields.Update() | Out-Null
    foreach ($s in $d.Sections) { foreach ($k in 1..3) { $s.Footers.Item($k).Range.Fields.Update() | Out-Null; $s.Headers.Item($k).Range.Fields.Update() | Out-Null } }
    $d.Repaginate()
  }
  $d.Save()
  "pages: " + $d.ComputeStatistics(2)
  "words: " + $d.ComputeStatistics(0)
  $d.SaveAs2([IO.Path]::ChangeExtension($path, ".pdf"), 17)
  $d.Close($false)
} finally { $w.Quit(); [System.Runtime.InteropServices.Marshal]::ReleaseComObject($w) | Out-Null }
