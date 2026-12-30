// zgwatch: read-only watcher for Interstate '76 Nitro's Glide renderer (zglide.dll).
// It reads the texture cache of a running nitro.exe from outside (ReadProcessMemory only,
// nothing is written to the game) and logs what it sees, so texture mix-ups can be tied
// to a cause. Addresses are for nitro.exe 1,071,104 bytes (2019 pack) and zglide.dll
// 132,608 bytes (original or patched).
//
// usage: zgwatch [logdir] [--once] [--interval ms] [--dump]
//   --dump: one pass listing every cache entry, checked against the game's pixels at that address
//   --trace: every second, which textures were bound and which draw modes were active (sampled about 2000 times a second)
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;

string logDir = ".";
bool once = false, dump = false, trace = false;
int interval = 250;
for (int i = 0; i < args.Length; i++)
{
    if (args[i] == "--once") once = true;
    else if (args[i] == "--dump") dump = true;
    else if (args[i] == "--trace") trace = true;
    else if (args[i] == "--interval") interval = int.Parse(args[++i]);
    else logDir = args[i];
}
Directory.CreateDirectory(logDir);
string logPath = Path.Combine(logDir, $"{(args.Contains("--trace") ? "zgtrace" : args.Contains("--dump") ? "zgdump" : "zgwatch")}-{DateTime.Now:yyyyMMdd-HHmmss}.log");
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

// Entries whose converted copy no longer matches the game's pixels at that address (see --dump). Returns one line each.
List<string> StaleEntries()
{
    var res = new List<string>();
    uint list = Z(0x1001fd4c); if (list == 0) return res;
    var lh = Rd(list, 12); int count = BitConverter.ToInt32(lh, 4); uint arr = BitConverter.ToUInt32(lh, 8);
    if (count <= 0 || count > 65536) return res;
    var ptrs = Rd(arr, count * 4);
    for (int i = 0; i < count; i++)
    {
        var eb = Rd(BitConverter.ToUInt32(ptrs, i * 4), 0x30);
        uint key = BitConverter.ToUInt32(eb, 4), data = BitConverter.ToUInt32(eb, 0x18), addr = BitConverter.ToUInt32(eb, 0x1c);
        int fmt = BitConverter.ToInt32(eb, 0x14), w = BitConverter.ToInt32(eb, 0x24), hgt = BitConverter.ToInt32(eb, 0x28), n = w * hgt;
        if (key == 0 || w <= 0 || hgt <= 0 || w > 256 || hgt > 256 || fmt < 8) continue;
        var px = new byte[n]; var cv = new byte[n * 2];
        if (!Native.ReadProcessMemory(h, (IntPtr)key, px, n, out _)) { res.Add($"key {key:X8} {w}x{hgt} card {addr:X6}: game memory gone"); continue; }
        if (!Native.ReadProcessMemory(h, (IntPtr)data, cv, n * 2, out _)) continue;
        var map = new int[256]; Array.Fill(map, -1); int bad = 0;
        for (int p = 0; p < n; p++) { int word = cv[p * 2] | cv[p * 2 + 1] << 8; if (map[px[p]] < 0) map[px[p]] = word; else if (map[px[p]] != word) bad++; }
        if (bad * 50 > n) res.Add($"key {key:X8} {w}x{hgt} card {addr:X6}: {bad * 100 / n}% of pixels differ from the upload");
    }
    return res;
}
if (dump)
{
    // One pass over the cache. For each entry compare zglide's converted copy with the pixels the game has at that
    // address NOW: each 8-bit game pixel value must always turn into the same 16-bit value. If not, the game has put
    // a different picture at that address since the upload and zglide is drawing the old one.
    uint list = Z(0x1001fd4c);
    if (list == 0) { Log("texture cache not created"); return 0; }
    var lh = Rd(list, 12);
    int count = BitConverter.ToInt32(lh, 4); uint arr = BitConverter.ToUInt32(lh, 8), frame = Z(0x1001f738);
    var names = new Dictionary<uint, (string name, int refs, int fl)>();
    var bk = Rd(0x52fc70 - 0x400000 + nbase, 109 * 4);
    for (int b = 0; b < 109; b++)
    {
        uint node = BitConverter.ToUInt32(bk, b * 4);
        for (int guard = 0; node != 0 && guard < 5000; guard++)
        {
            var nb = Rd(node, 0x24);
            string name = Encoding.ASCII.GetString(nb, 0, 16); int z = name.IndexOf('\0'); if (z >= 0) name = name[..z];
            uint obj = BitConverter.ToUInt32(nb, 0x10);
            if (obj != 0) names[obj + 8] = (name, BitConverter.ToUInt16(nb, 0x14), BitConverter.ToUInt16(nb, 0x16));
            node = BitConverter.ToUInt32(nb, 0x20);
        }
    }
    Log($"frame {frame}, {count} entries, bound key {Z(0x1001ee60):X8}, mip={Z(0x1001ee68)} pal8={Z(0x1001f754)} argb1555={Z(0x1001fd24)}, game heap handle {N(0x52fe28):X8}");
    Log("key | size fmt lods | card addr | idle frames | game name refs/flags | header at key-8 | region base/size/state/type | verdict");
    var ptrs = Rd(arr, count * 4);
    int nOk = 0, nStale = 0, nGone = 0, nUnknown = 0;
    var regions = new Dictionary<string, int>();
    for (int i = 0; i < count; i++)
    {
        uint e = BitConverter.ToUInt32(ptrs, i * 4);
        var eb = Rd(e, 0x30);
        uint key = BitConverter.ToUInt32(eb, 4), data = BitConverter.ToUInt32(eb, 0x18), addr = BitConverter.ToUInt32(eb, 0x1c), stamp = BitConverter.ToUInt32(eb, 0x2c);
        int small = BitConverter.ToInt32(eb, 8), large = BitConverter.ToInt32(eb, 0xc), fmt = BitConverter.ToInt32(eb, 0x14);
        int w = BitConverter.ToInt32(eb, 0x24), hgt = BitConverter.ToInt32(eb, 0x28);
        string reg = "?";
        if (Native.VirtualQueryEx(h, (IntPtr)key, out var mbi, (IntPtr)Marshal.SizeOf<Native.MBI>()) != IntPtr.Zero)
            reg = $"{(ulong)mbi.AllocationBase:X8}/{(ulong)mbi.RegionSize:X}/{(mbi.State == 0x1000 ? "commit" : mbi.State == 0x2000 ? "reserve" : "free")}/{(mbi.Type == 0x20000 ? "private" : mbi.Type == 0x40000 ? "mapped" : mbi.Type == 0x1000000 ? "image" : "-")}";
        string ab = reg.Split('/')[0]; regions[ab] = regions.GetValueOrDefault(ab) + 1;
        string gname = names.TryGetValue(key, out var g) ? $"'{g.name}' {g.refs}/{g.fl}" : "-";
        var hdr = new byte[8]; bool hdrOk = Native.ReadProcessMemory(h, (IntPtr)(key - 8), hdr, 8, out _);
        string hs = hdrOk ? $"{BitConverter.ToInt32(hdr, 0)}x{BitConverter.ToInt32(hdr, 4) & 0x1fffffff}" : "unreadable";
        string verdict;
        int n = w * hgt;
        var px = new byte[Math.Max(n, 1)]; var cv = new byte[Math.Max(n * 2, 2)];
        if (w <= 0 || hgt <= 0 || w > 256 || hgt > 256) { verdict = "odd size"; nUnknown++; }
        else if (!Native.ReadProcessMemory(h, (IntPtr)key, px, n, out _)) { verdict = "GAME MEMORY GONE"; nGone++; }
        else if (!Native.ReadProcessMemory(h, (IntPtr)data, cv, fmt >= 8 ? n * 2 : n, out _)) { verdict = "no converted copy"; nUnknown++; }
        else
        {
            int bad = 0;
            if (fmt >= 8)
            {
                var map = new int[256]; Array.Fill(map, -1);
                for (int p = 0; p < n; p++) { int word = cv[p * 2] | cv[p * 2 + 1] << 8; if (map[px[p]] < 0) map[px[p]] = word; else if (map[px[p]] != word) bad++; }
            }
            else for (int p = 0; p < n; p++) if (px[p] != cv[p]) bad++;
            if (bad * 50 > n) { verdict = $"STALE ({bad * 100 / n}% of pixels differ)"; nStale++; } else { verdict = bad == 0 ? "ok" : $"ok ({bad} px differ)"; nOk++; }
        }
        Log($"{key:X8} | {w}x{hgt} f{fmt} {large}-{small} | {addr:X6} | {frame - stamp} | {gname} | {hs} | {reg} | {verdict}");
    }
    Log($"summary: {nOk} ok, {nStale} STALE, {nGone} game memory gone, {nUnknown} unknown. keys by allocation base: " + string.Join(", ", regions.OrderByDescending(r => r.Value).Select(r => $"{r.Key} x{r.Value}")));
    return 0;
}
if (trace)
{
    // Samples two renderer globals as fast as is cheap: the key of the texture bound last ([0x1001ee60]) and the id of
    // the colour-combine mode set last ([0x1001fd2c], one id per polygon type the game sends). Each second it logs how
    // the samples were shared out. If the ground goes flat on screen and the ground texture's key drops out of this
    // list, the game stopped asking for it; if the key is still there, the fault is on the drawing side.
    try { Process.GetCurrentProcess().PriorityClass = ProcessPriorityClass.BelowNormal; } catch { }
    Log("columns: frame | samples | modes id:share% | state flags | textures bound this second: count, then key(size name) share% for the top 8");
    var buf = new byte[0xED0];
    var info = new Dictionary<uint, string>();
    uint lastF = 0; int tick = 0;
    while (!proc.HasExited)
    {
        var keys = new Dictionary<uint, int>(); var modes = new Dictionary<uint, int>(); int n = 0; uint flags = 0;
        var t0 = Stopwatch.GetTimestamp();
        while (Stopwatch.GetElapsedTime(t0).TotalMilliseconds < 1000)
        {
            for (int k = 0; k < 16; k++)
            {
                if (!Native.ReadProcessMemory(h, (IntPtr)(0x1001ee60 - 0x10000000 + zbase), buf, buf.Length, out _)) continue;
                uint key = BitConverter.ToUInt32(buf, 0), mode = BitConverter.ToUInt32(buf, 0xECC);
                flags = BitConverter.ToUInt32(buf, 0x890);   // [0x1001f6f0]
                keys[key] = keys.GetValueOrDefault(key) + 1; modes[mode] = modes.GetValueOrDefault(mode) + 1; n++;
            }
            Thread.Sleep(0);
        }
        try
        {
            uint list = Z(0x1001fd4c), frame = Z(0x1001f738);
            if (list == 0 || n == 0) { Thread.Sleep(500); continue; }
            if (frame == lastF) { lastF = frame; continue; }      // paused or in a menu: nothing drawn
            lastF = frame;
            foreach (var key in keys.Keys.Where(k => k != 0 && !info.ContainsKey(k)).ToList())
            {
                var hd = Rd(key - 8, 8); int w = BitConverter.ToInt32(hd, 0), hg = BitConverter.ToInt32(hd, 4) & 0x1fffffff;
                info[key] = (w > 0 && w <= 512 && hg > 0 && hg <= 512) ? $"{w}x{hg}" : "?";
            }
            string ms = string.Join(" ", modes.OrderBy(m => m.Key).Select(m => $"{m.Key}:{m.Value * 100.0 / n:0.#}"));
            string ks = string.Join(" ", keys.OrderByDescending(k => k.Value).Take(8).Select(k => $"{k.Key:X8}({(k.Key == 0 ? "none" : info[k.Key])}) {k.Value * 100.0 / n:0.#}"));
            Log($"f{frame} | {n} | {ms} | {flags:X} | {keys.Count}: {ks}");
            if (++tick % 2 == 0) { var st = StaleEntries(); if (st.Count > 0) { Log($"  STALE entries: {st.Count}"); foreach (var s in st.Take(12)) Log("    " + s); } }
            if (info.Count > 20000) info.Clear();
        }
        catch (Exception ex) { Log("read error: " + ex.Message); }
    }
    Log("game exited");
    return 0;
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
    [DllImport("kernel32", SetLastError = true)] public static extern IntPtr VirtualQueryEx(IntPtr h, IntPtr addr, out MBI mbi, IntPtr len);
    [StructLayout(LayoutKind.Sequential)] public struct MBI { public IntPtr BaseAddress, AllocationBase; public uint AllocationProtect; public uint pad1; public IntPtr RegionSize; public uint State, Protect, Type, pad2; }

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

