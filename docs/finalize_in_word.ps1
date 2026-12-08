# Refreshes the table of contents and page numbers in Word, applies compact TOC spacing, saves, and exports a PDF copy.
param([string]$Docx = "$PSScriptRoot\EcoTrace_Project_Synopsis.docx")
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  $d = $w.Documents.Open((Resolve-Path $Docx).Path, $false, $false)
  foreach ($n in 1, 2) { $s = $d.Styles.Item("TOC $n"); $s.ParagraphFormat.SpaceAfter = 2; $s.ParagraphFormat.SpaceBefore = 0; $s.ParagraphFormat.LineSpacingRule = 0 }
  $d.TablesOfContents | ForEach-Object { $_.Update() }
  $d.Fields.Update() | Out-Null
  $d.Save()
  "pages: " + $d.ComputeStatistics(2)
  $d.SaveAs2(([IO.Path]::ChangeExtension((Resolve-Path $Docx).Path, ".pdf")), 17)
  $d.Close($false)
} finally { $w.Quit() }
