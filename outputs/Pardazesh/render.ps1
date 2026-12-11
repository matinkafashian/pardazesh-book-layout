param([string]$Source,[string]$Docx,[string]$Pdf)
$ErrorActionPreference='Stop'
$w=New-Object -ComObject Word.Application
try {
 $w.AutomationSecurity=3
 $w.DisplayAlerts=0
 $d=$w.Documents.Open($Source,$false,$true)
 if($Docx){$d.SaveAs2($Docx,16)}
 $d.ExportAsFixedFormat($Pdf,17)
 $d.Close(0)
} finally {$w.Quit()}
