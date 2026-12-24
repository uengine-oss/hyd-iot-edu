# Opens one Explorer window per line of -List (folder<TAB>output png), behind other windows and without focus,
# captures only that window, then closes only that window. ASCII only: PowerShell 5.1 reads a BOM-less file as cp949.
param([Parameter(Mandatory = $true)][string]$List, [int]$Wide = 820, [int]$Tall = 430)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public class ExWin {
  [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Rt, B; }
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int t, uint f);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
[ComImport, Guid("6d5140c1-7436-11ce-8034-00aa006009fa"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IExProvider { [PreserveSig] int QueryService(ref Guid service, ref Guid iid, [MarshalAs(UnmanagedType.IUnknown)] out object o); }
[ComImport, Guid("000214E2-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IExBrowser { void m0(); void m1(); void m2(); void m3(); void m4(); void m5(); void m6(); void m7(); void m8(); void m9(); void m10(); void m11();
  [PreserveSig] int QueryActiveShellView([MarshalAs(UnmanagedType.IUnknown)] out object view); }
[StructLayout(LayoutKind.Sequential, Pack = 4)] public struct ExKey { public Guid Id; public uint Pid; }
[StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] public struct ExColumn { public uint Size, Mask, State, Width, Default, Ideal; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 80)] public string Name; }
[ComImport, Guid("d8ec27bb-3f3b-4042-b10a-4acfd924d453"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IExColumns { [PreserveSig] int SetColumnInfo(ref ExKey key, ref ExColumn info); }
public class ExFit {   // the Name column as wide as its longest name
  public static int Fit(object window) {
    Guid top = new Guid("4C96BE40-915C-11CF-99D3-00AA004AE837"), iid = new Guid("000214E2-0000-0000-C000-000000000046"); object b, v;
    int r = ((IExProvider)window).QueryService(ref top, ref iid, out b); if (r != 0) return r;
    r = ((IExBrowser)b).QueryActiveShellView(out v); if (r != 0) return r;
    ExKey k = new ExKey(); k.Id = new Guid("B725F130-47EF-101A-A5F1-02608C9EEBAC"); k.Pid = 10;
    ExColumn c = new ExColumn(); c.Size = (uint)Marshal.SizeOf(typeof(ExColumn)); c.Mask = 1; c.Width = 0xFFFFFFFE; return ((IExColumns)v).SetColumnInfo(ref k, ref c); }
}
'@
[void][ExWin]::SetProcessDPIAware()
$sh = New-Object -ComObject Shell.Application
foreach ($line in [IO.File]::ReadAllLines($List, [Text.Encoding]::UTF8)) {
  if (-not $line.Trim()) { continue }
  $folder, $out = $line -split "`t"
  $folder = $folder.Replace('/', '\')
  if (-not (Test-Path -LiteralPath $folder)) { throw "no folder: $folder" }
  $before = @($sh.Windows() | ForEach-Object { $_.HWND })
  Start-Process explorer.exe -ArgumentList "`"$folder`"" -WindowStyle Minimized
  $w = $null
  for ($i = 0; $i -lt 40 -and -not $w; $i++) { Start-Sleep -Milliseconds 300; $w = $sh.Windows() | Where-Object { $before -notcontains $_.HWND -and $_.Document -and $_.Document.Folder.Self.Path -eq $folder } | Select-Object -First 1 }
  if (-not $w) { throw "no new Explorer window: $folder" }
  try {
    $h = [IntPtr]$w.HWND
    [void][ExWin]::ShowWindow($h, 4); [void][ExWin]::SetWindowPos($h, [IntPtr]1, 60, 60, $Wide, $Tall, 0x0010)
    Start-Sleep -Milliseconds 1500
    for ($i = 0; $i -lt 12; $i++) { try { $fit = [ExFit]::Fit($w) } catch { $fit = $_.Exception.Message }; if ($fit -eq 0) { break }; Start-Sleep -Milliseconds 400 }
    if ($fit -ne 0) { throw "column width: $fit" }
    Start-Sleep -Milliseconds 900
    $r = New-Object ExWin+R; [void][ExWin]::GetWindowRect($h, [ref]$r)
    $b = New-Object System.Drawing.Bitmap ($r.Rt - $r.L), ($r.B - $r.T); $g = [System.Drawing.Graphics]::FromImage($b); $dc = $g.GetHdc()
    [void][ExWin]::PrintWindow($h, $dc, 2); $g.ReleaseHdc($dc); $g.Dispose(); $b.Save($out); "$($b.Width)x$($b.Height) $(Split-Path $out -Leaf)"; $b.Dispose()
  } finally { $w.Quit() }
}
