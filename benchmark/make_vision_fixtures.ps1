# Generate deliberate-defect screenshots for the M10.6 vision-critique test (+ a clean control).
Add-Type -AssemblyName System.Drawing
$dir = "D:\Local_Frontend_Inference\benchmark\fixtures\vision"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$W = 480; $H = 300

function New-Canvas { $b = New-Object System.Drawing.Bitmap $W, $H; $g = [System.Drawing.Graphics]::FromImage($b); $g.Clear([System.Drawing.Color]::White); @($b, $g) }
function Save($b, $name) { $b.Save((Join-Path $dir $name), [System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose() }
$black = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(15,23,42))
$lightgray = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(208,208,208))
$pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(100,116,139)), 2
$fBody = New-Object System.Drawing.Font "Arial", 16
$fBig = New-Object System.Drawing.Font "Arial", 30, ([System.Drawing.FontStyle]::Bold)

# 1) poor contrast: light gray text on white
$r = New-Canvas; $b=$r[0]; $g=$r[1]
$g.DrawString("Low contrast body text that is hard to read", $fBody, $lightgray, 20, 130)
$g.Dispose(); Save $b "poor_contrast.png"

# 2) good control: clear dark text, aligned
$r = New-Canvas; $b=$r[0]; $g=$r[1]
$g.DrawString("Clear heading", $fBig, $black, 20, 40)
$g.DrawString("Readable supporting text with good contrast.", $fBody, $black, 20, 110)
$g.Dispose(); Save $b "good_control.png"

# 3) text overflow: text runs past a bordered box (clipped at edge)
$r = New-Canvas; $b=$r[0]; $g=$r[1]
$g.DrawRectangle($pen, 20, 90, 180, 70)
$g.DrawString("This sentence is far too long for its container box and overflows", $fBody, $black, 30, 110)
$g.Dispose(); Save $b "text_overflow.png"

# 4) misalignment: three labels that should left-align but don't
$r = New-Canvas; $b=$r[0]; $g=$r[1]
$g.DrawString("Item one", $fBody, $black, 20, 60)
$g.DrawString("Item two", $fBody, $black, 90, 130)
$g.DrawString("Item three", $fBody, $black, 55, 200)
$g.Dispose(); Save $b "misaligned.png"

# 5) weak hierarchy: 'title' and body identical size/weight
$r = New-Canvas; $b=$r[0]; $g=$r[1]
$g.DrawString("Product Title", $fBody, $black, 20, 70)
$g.DrawString("Product description text here.", $fBody, $black, 20, 110)
$g.Dispose(); Save $b "weak_hierarchy.png"

# 6) inconsistent spacing: uneven vertical gaps
$r = New-Canvas; $b=$r[0]; $g=$r[1]
$g.DrawString("Row A", $fBody, $black, 20, 30)
$g.DrawString("Row B", $fBody, $black, 20, 48)
$g.DrawString("Row C", $fBody, $black, 20, 150)
$g.DrawString("Row D", $fBody, $black, 20, 170)
$g.Dispose(); Save $b "inconsistent_spacing.png"

# manifest of KNOWN defects + detection keywords
$manifest = @{
  "poor_contrast.png"        = @{ defect = "poor contrast (light gray text on white)"; keywords = @("contrast","hard to read","low contrast","legib","faint","washed") }
  "good_control.png"         = @{ defect = "NONE (clean control)";                      keywords = @() }
  "text_overflow.png"        = @{ defect = "text overflow past its container";          keywords = @("overflow","cut off","clipped","truncat","beyond","too long","spill") }
  "misaligned.png"           = @{ defect = "horizontal misalignment of items";          keywords = @("align","misalign","uneven","not aligned","inconsistent position") }
  "weak_hierarchy.png"       = @{ defect = "weak visual hierarchy (title = body)";      keywords = @("hierarchy","emphasis","same size","stand out","distinction","no heading") }
  "inconsistent_spacing.png" = @{ defect = "inconsistent vertical spacing";             keywords = @("spacing","uneven","inconsistent","gaps","rhythm") }
}
$manifest | ConvertTo-Json -Depth 5 | Out-File -Encoding utf8 (Join-Path $dir "manifest.json")
"generated $(Get-ChildItem $dir -Filter *.png | Measure-Object | Select-Object -ExpandProperty Count) images + manifest in $dir"
