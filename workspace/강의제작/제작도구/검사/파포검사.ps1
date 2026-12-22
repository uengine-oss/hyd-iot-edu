# 덱을 진짜 파워포인트로 열어 ① 한글 낱말이 가운데서 잘린 줄 ② 뜻하지 않게 늘어난 줄을 세고, 장마다 그림을 뽑는다. LibreOffice 렌더에서는 둘 다 보이지 않는다.
# 쓰는 법: powershell -ExecutionPolicy Bypass -File 파포검사.ps1 <덱.pptx> <그림을 둘 폴더>    읽기 전용으로 열고, 이 파일이 켠 파워포인트만 끈다. 걸린 곳이 있으면 종료 1
param([Parameter(Mandatory=$true)][string]$pptx, [Parameter(Mandatory=$true)][string]$out)
$pptx = (Resolve-Path $pptx).Path; New-Item -ItemType Directory -Force $out | Out-Null; $out = (Resolve-Path $out).Path
$before = @(Get-Process POWERPNT -ErrorAction SilentlyContinue).Count
$app = New-Object -ComObject PowerPoint.Application
try {
  $p = $app.Presentations.Open($pptx, -1, 0, 0); $cut = @(); $more = @()
  foreach ($s in $p.Slides) {
    $s.Export((Join-Path $out ('w{0:d2}.png' -f $s.SlideIndex)), 'PNG', 1467, 825)
    foreach ($sh in $s.Shapes) {
      if (-not ($sh.HasTextFrame -and $sh.TextFrame.HasText)) { continue }
      $t = $sh.TextFrame.TextRange; $c = $t.Lines().Count; $w = 1 + ([regex]::Matches($t.Text, "[\r\v]")).Count
      if ($c -gt $w) { $more += "$($s.SlideIndex)장 $c 줄(뜻한 것 $w): $($t.Text -replace '[\r\v]', ' / ')" }
      for ($i = 1; $i -lt $c; $i++) { $a = $t.Lines($i).Text; $b = $t.Lines($i + 1).Text; if ($a -match '[가-힣0-9A-Za-z]$' -and $b -match '^[가-힣]') { $cut += "$($s.SlideIndex)장: $a|$b" } }
    }
  }
  $n = $p.Slides.Count; $p.Close()
  "장 $n · 낱말이 잘린 줄 $($cut.Count) · 늘어난 줄 $($more.Count)"; $cut; $more
} finally { if ($before -eq 0 -and $app.Presentations.Count -eq 0) { $app.Quit() }; [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app); [GC]::Collect(); [GC]::WaitForPendingFinalizers() }
if ($cut.Count + $more.Count) { exit 1 }
