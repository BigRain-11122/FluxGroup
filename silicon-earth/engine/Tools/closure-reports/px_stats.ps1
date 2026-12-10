$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$path = "D:\FluxGroup\silicon-earth\engine\subsidiaries\cph4\tools\closure-reports\map-shots\map01_wide.png"
$bmp = [System.Drawing.Bitmap]::FromFile($path)
$W = $bmp.Width; $H = $bmp.Height
Write-Output "SIZE $W x $H"
$rs = New-Object 'System.Collections.Generic.List[int]'
$gs = New-Object 'System.Collections.Generic.List[int]'
$bs = New-Object 'System.Collections.Generic.List[int]'
$cnt = 0
for ($y = 0; $y -lt $H; $y += 2) {
  for ($x = 0; $x -lt $W; $x += 2) {
    $c = $bmp.GetPixel($x, $y)
    $r = [int]$c.R; $g = [int]$c.G; $b = [int]$c.B
    if ($b - $r -gt 30 -and $b -gt 90 -and $g -lt $b -and $r -lt 140) {
      $rs.Add($r); $gs.Add($g); $bs.Add($b); $cnt++
    }
  }
}
Write-Output "WATER_PIXELS $cnt"
if ($cnt -gt 0) {
  function Stat($arr, $name) {
    $n = $arr.Count
    $sum = 0.0; foreach ($v in $arr) { $sum += $v }
    $mean = $sum / $n
    $sq = 0.0; foreach ($v in $arr) { $d = $v - $mean; $sq += $d * $d }
    $sd = [Math]::Sqrt($sq / $n)
    $mn = ($arr | Measure-Object -Minimum).Minimum
    $mx = ($arr | Measure-Object -Maximum).Maximum
    Write-Output ("{0}: mean={1:N2} sd={2:N2} min={3} max={4} range={5}" -f $name, $mean, $sd, $mn, $mx, ($mx - $mn))
  }
  Stat $rs "R"
  Stat $gs "G"
  Stat $bs "B"
  $uniq = @{}
  for ($i = 0; $i -lt $rs.Count; $i++) { $k = "$($rs[$i]),$($gs[$i]),$($bs[$i])"; $uniq[$k] = 1 + ($uniq[$k]) }
  Write-Output ("UNIQUE_RGB {0}" -f $uniq.Count)
  $top = $uniq.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 6
  foreach ($t in $top) { Write-Output ("  TOP {0} x{1}" -f $t.Key, $t.Value) }
}
$bmp.Dispose()
