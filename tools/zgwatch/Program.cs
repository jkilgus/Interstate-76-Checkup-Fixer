// zgwatch: read-only watcher for Interstate '76 Nitro's Glide renderer (zglide.dll).
// It reads the texture cache of a running nitro.exe from outside (ReadProcessMemory only,
// nothing is written to the game) and logs what it sees, so texture mix-ups can be tied
// to a cause. Addresses are for nitro.exe 1,071,104 bytes (2019 pack) and zglide.dll
// 132,608 bytes (original or patched).
//
// usage: zgwatch [logdir] [--once] [--interval ms]
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;

string logDir = ".";
bool once = false;
int interval = 250;
for (int i = 0; i < args.Length; i++)
{
    if (args[i] == "--once") once = true;
    else if (args[i] == "--interval") interval = int.Parse(args[++i]);
    else logDir = args[i];
}
Directory.CreateDirectory(logDir);
string logPath = Path.Combine(logDir, $"zgwatch-{DateTime.Now:yyyyMMdd-HHmmss}.log");
using var log = new StreamWriter(logPath) { AutoFlush = true };
void Log(string s) { var line = $"{DateTime.Now:HH:mm:ss.fff} {s}"; log.WriteLine(line); Console.WriteLine(line); }

Process? proc = null;
var waitStart = DateTime.Now;
while (proc == null)
{
    proc = Process.GetProcessesByName("nitro").FirstOrDefault();
    if (proc == null)
    {
        if (once || (DateTime.Now - waitStart).TotalSeconds > 120) { Log("nitro.exe not running"); return 1; }
        Thread.Sleep(500);
    }
}
Log($"nitro.exe pid {proc.Id}");
IntPtr h = Native.OpenProcess(0x0410 /*QUERY_INFORMATION|VM_READ*/, false, proc.Id);
if (h == IntPtr.Zero) { Log($"OpenProcess failed {Marshal.GetLastWin32Error()}"); return 1; }

uint zbase = 0, nbase = 0;
for (int tries = 0; tries < 240 && (zbase == 0 || nbase == 0); tries++)
{
    foreach (var (name, b, size) in Native.Modules(proc.Id))
    {
        if (name.Equals("zglide.dll", StringComparison.OrdinalIgnoreCase)) zbase = b;
        if (name.Equals("nitro.exe", StringComparison.OrdinalIgnoreCase)) nbase = b;
    }
    if (zbase == 0 || nbase == 0) { if (once) break; Thread.Sleep(500); if (proc.HasExited) { Log("game exited"); return 0; } }
}
Log($"nitro.exe base {nbase:X8}, zglide.dll base {zbase:X8}");
if (zbase == 0 || nbase == 0) { Log("modules not found"); return 1; }

byte[] Rd(uint addr, int n) { var b = new byte[n]; Native.ReadProcessMemory(h, (IntPtr)addr, b, n, out _); return b; }
uint U(uint addr) => BitConverter.ToUInt32(Rd(addr, 4), 0);
uint Z(uint va) => U(va - 0x10000000 + zbase);   // zglide global by its preferred VA
uint N(uint va) => U(va - 0x00400000 + nbase);   // nitro global by its preferred VA

static int TexBytes(int small, int large, int aspect, int fmt)
{
    if (large < 0 || large > 8 || small < large || small > 8 || aspect < 0 || aspect > 6) return 0;
    int bpp = fmt >= 8 ? 2 : 1, total = 0;
    for (int lod = large; lod <= small; lod++)
    {
        int L = 256 >> lod, w, hh;
        if (aspect <= 3) { w = L; hh = Math.Max(1, L >> (3 - aspect)); } else { w = Math.Max(1, L >> (aspect - 3)); hh = L; }
        total += w * hh * bpp;
    }
    return (total + 7) & ~7;
}

// what the game called each texture key the first time we saw it in zglide's cache
var firstName = new Dictionary<uint, (string name, uint data, uint entry)>();
var reported = new HashSet<string>();
DateTime lastSummary = DateTime.MinValue;
uint lastFrame = 0;
int staleEvents = 0;

Log("columns: frame | cache count/cap | nextfree | tmu cur/used/total | flushflag/cooldown | gameheap free | game textures live/purgeable | cache: ghost wrongsize renamed dup zero overlap");
while (!proc.HasExited)
{
    try
    {
        uint list = Z(0x1001fd4c);
        if (list == 0) { if (once) { Log($"texture cache not created yet. mode: dllrenderer={N(0x526a38)} hw3d={N(0x653f28)} tmus={Z(0x1001fd40)}"); break; } Thread.Sleep(interval); continue; }
        var lh = Rd(list, 12);
        int cap = BitConverter.ToInt32(lh, 0), count = BitConverter.ToInt32(lh, 4);
        uint arr = BitConverter.ToUInt32(lh, 8);
        uint frame = Z(0x1001f738), nextFree = Z(0x1001fd20), tmuCur = Z(0x1001f750), tmuUsed = Z(0x1001f894), tmuCount = Z(0x1001fd40);
        uint flag = Z(0x10178ea0), cool = Z(0x10178e9c);

        // game side: hash table of loaded textures (109 buckets at 0x52fc70), node: +0 name, +0x10 obj, +0x14 refs(u16), +0x16 flags(u16), +0x20 next
        var game = new Dictionary<uint, (string name, int w, int hgt, int refs, int flags)>();
        var bk = Rd(0x52fc70 - 0x400000 + nbase, 109 * 4);
        int live = 0, purgeable = 0;
        for (int b = 0; b < 109; b++)
        {
            uint node = BitConverter.ToUInt32(bk, b * 4);
            for (int guard = 0; node != 0 && guard < 5000; guard++)
            {
                var nb = Rd(node, 0x24);
                string name = Encoding.ASCII.GetString(nb, 0, 16); int z = name.IndexOf('\0'); if (z >= 0) name = name[..z];
                uint obj = BitConverter.ToUInt32(nb, 0x10);
                int refs = BitConverter.ToUInt16(nb, 0x14), fl = BitConverter.ToUInt16(nb, 0x16);
                if (obj != 0)
                {
                    var ob = Rd(obj, 8);
                    game[obj + 8] = (name, BitConverter.ToInt32(ob, 0), BitConverter.ToInt32(ob, 4) & 0x1fffffff, refs, fl);
                }
                if (refs > 0) live++; else purgeable++;
                node = BitConverter.ToUInt32(nb, 0x20);
            }
        }

        int ghost = 0, wrongSize = 0, renamed = 0, dup = 0, zero = 0, overlap = 0;
        var seen = new Dictionary<uint, int>();
        var ranges = new List<(uint tmu, uint a, uint b, uint key)>();
        var present = new HashSet<uint>();
        if (count > 0 && count <= 65536)
        {
            var ptrs = Rd(arr, count * 4);
            for (int i = 0; i < count; i++)
            {
                uint e = BitConverter.ToUInt32(ptrs, i * 4);
                if (e == 0) continue;
                var eb = Rd(e, 0x30);
                uint tmu = BitConverter.ToUInt32(eb, 0), key = BitConverter.ToUInt32(eb, 4), data = BitConverter.ToUInt32(eb, 0x18), addr = BitConverter.ToUInt32(eb, 0x1c);
                int small = BitConverter.ToInt32(eb, 8), large = BitConverter.ToInt32(eb, 0xc), aspect = BitConverter.ToInt32(eb, 0x10), fmt = BitConverter.ToInt32(eb, 0x14);
                int w = BitConverter.ToInt32(eb, 0x24), hgt = BitConverter.ToInt32(eb, 0x28);
                if (key == 0) { zero++; continue; }
                present.Add(key);
                seen[key] = seen.GetValueOrDefault(key) + 1;
                if (seen[key] == 2) { dup++; if (reported.Add($"dup{key:X}")) Log($"  DUPLICATE key {key:X8} cached twice"); }
                int bytes = TexBytes(small, large, aspect, fmt);
                if (bytes > 0) ranges.Add((tmu, addr, addr + (uint)bytes, key));
                if (!game.TryGetValue(key, out var g))
                {
                    ghost++;   // the game no longer has a texture at this address, zglide still does
                    if (firstName.TryGetValue(key, out var fn0) && reported.Add($"ghost{key:X}{fn0.data:X}"))
                        Log($"  GHOST key {key:X8} '{fn0.name}' {w}x{hgt}: freed by the game, still cached by zglide");
                    continue;
                }
                if (g.w != w || g.hgt != hgt)
                {
                    wrongSize++;
                    if (reported.Add($"size{key:X}{data:X}{g.name}")) { staleEvents++; Log($"  STALE (size) key {key:X8}: game has '{g.name}' {g.w}x{g.hgt}, zglide still holds a {w}x{hgt} upload" + (firstName.TryGetValue(key, out var f1) ? $" of '{f1.name}'" : "")); }
                }
                if (!firstName.TryGetValue(key, out var fn) || fn.data != data || fn.entry != e)
                    firstName[key] = (g.name, data, e);          // new or re-uploaded: remember what it is now
                else if (fn.name != g.name)
                {
                    renamed++;   // same upload as before, but the game now keeps a different texture at this address
                    if (reported.Add($"ren{key:X}{data:X}{g.name}")) { staleEvents++; Log($"  STALE key {key:X8}: zglide uploaded '{fn.name}', the game now has '{g.name}' ({g.w}x{g.hgt}, refs {g.refs}) there: '{g.name}' is drawn with the '{fn.name}' image"); }
                }
            }
        }
        foreach (var k in firstName.Keys.Where(k => !present.Contains(k)).ToList()) firstName.Remove(k);
        ranges.Sort((x, y) => x.tmu != y.tmu ? x.tmu.CompareTo(y.tmu) : x.a.CompareTo(y.a));
        for (int i = 1; i < ranges.Count; i++)
            if (ranges[i].tmu == ranges[i - 1].tmu && ranges[i].a < ranges[i - 1].b)
            {
                overlap++;
                if (reported.Add($"ov{ranges[i].key:X}{ranges[i - 1].key:X}{ranges[i].a:X}")) Log($"  OVERLAP tmu{ranges[i].tmu}: key {ranges[i - 1].key:X8} [{ranges[i - 1].a:X6}-{ranges[i - 1].b:X6}) and key {ranges[i].key:X8} [{ranges[i].a:X6}-{ranges[i].b:X6})");
            }
        if (count >= cap && cap > 0 && reported.Add("capfull")) Log($"  CACHE TABLE FULL: {count}/{cap} entries, new textures can no longer be loaded");
        if (frame < lastFrame) reported.Clear();
        lastFrame = frame;

        if (once || (DateTime.Now - lastSummary).TotalSeconds >= 5)
        {
            lastSummary = DateTime.Now;
            Log($"f{frame} | {count}/{cap} | {nextFree:X6} | {tmuCur}/{tmuUsed}/{tmuCount} | {flag}/{cool} | {N(0x652780)} | {live}/{purgeable} | ghost {ghost} wrongsize {wrongSize} renamed {renamed} dup {dup} zero {zero} overlap {overlap}");
            if (once)
            {
                Log($"mode: dllrenderer={N(0x526a38)} hw3d={N(0x653f28)} mip={Z(0x1001ee68)} pal8={Z(0x1001f754)} argb1555={Z(0x1001fd24)} boundaryctr={Z(0x1001f898)} boundId={Z(0x1001ee60):X8}");
                break;
            }
        }
    }
    catch (Exception ex) { Log("read error: " + ex.Message); }
    Thread.Sleep(interval);
}
Log($"done. stale-texture events seen: {staleEvents}. log: {logPath}");
return 0;

static class Native
{
    [DllImport("kernel32", SetLastError = true)] public static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("kernel32", SetLastError = true)] public static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, int size, out IntPtr read);
    [DllImport("kernel32", SetLastError = true)] static extern IntPtr CreateToolhelp32Snapshot(uint flags, int pid);
    [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern bool Module32FirstW(IntPtr snap, ref MODULEENTRY32W me);
    [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern bool Module32NextW(IntPtr snap, ref MODULEENTRY32W me);
    [DllImport("kernel32")] static extern bool CloseHandle(IntPtr h);

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct MODULEENTRY32W
    {
        public uint dwSize, th32ModuleID, th32ProcessID, GlblcntUsage, ProccntUsage;
        public IntPtr modBaseAddr; public uint modBaseSize; public IntPtr hModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 256)] public string szModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string szExePath;
    }

    public static List<(string name, uint b, uint size)> Modules(int pid)
    {
        var res = new List<(string, uint, uint)>();
        IntPtr snap = CreateToolhelp32Snapshot(0x18 /*SNAPMODULE|SNAPMODULE32*/, pid);
        if (snap == (IntPtr)(-1)) return res;
        var me = new MODULEENTRY32W { dwSize = (uint)Marshal.SizeOf<MODULEENTRY32W>() };
        if (Module32FirstW(snap, ref me))
            do { res.Add((me.szModule, (uint)(ulong)me.modBaseAddr, me.modBaseSize)); } while (Module32NextW(snap, ref me));
        CloseHandle(snap);
        return res;
    }
}

