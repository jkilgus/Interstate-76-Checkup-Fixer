// zgharness: drives the real zglide.dll (Interstate '76 Nitro's Glide renderer) against a fake
// 3dfx card, the way the game does, and checks that every texture the game asks for is the one
// that would be drawn. 32-bit process. zglide.dll is loaded from disk unmodified; only its import
// table is pointed at the fake Glide functions below.
//
// usage: zgharness <zglide.dll> <glide2x.dll to satisfy the loader> [tmus=2] [tmuKB=4096] [frames=6000] [seed=1] [pool=96] [window=40] [-v] [-reloc]
//        zgharness probe <dir with dgVoodoo Glide2x.dll + dgVoodoo.conf>
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

unsafe class Program
{
    [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr LoadLibraryExW(string path, IntPtr file, uint flags);
    [DllImport("kernel32", CharSet = CharSet.Ansi, SetLastError = true)] static extern IntPtr GetProcAddress(IntPtr mod, string name);
    [DllImport("kernel32", SetLastError = true)] static extern bool VirtualProtect(IntPtr addr, UIntPtr size, uint prot, out uint old);
    [DllImport("kernel32", SetLastError = true)] static extern IntPtr VirtualAlloc(IntPtr addr, UIntPtr size, uint type, uint prot);

    // ---------------- fake 3dfx card ----------------
    static int Tmus = 2, TmuBytes = 4096 * 1024;
    static byte[][] mem;
    static (int addr, int size)[] bound;          // last grTexSource per TMU
    static int swaps, downloads, badDownloads;
    static string firstBadDownload;

    static int TexBytes(int small, int large, int aspect, int fmt)
    {
        int bpp = fmt >= 8 ? 2 : 1, total = 0;
        for (int lod = large; lod <= small; lod++)
        {
            int L = 256 >> lod, w, h;
            if (aspect <= 3) { w = L; h = Math.Max(1, L >> (3 - aspect)); } else { w = Math.Max(1, L >> (aspect - 3)); h = L; }
            total += w * h * bpp;
        }
        return (total + 7) & ~7;
    }

    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvStdcall) })]
    static int QueryHardware(int* hw) { hw[0] = 1; hw[1] = 0; hw[2] = 4; hw[3] = 2; hw[4] = Tmus; hw[5] = 0; hw[6] = 1; hw[7] = TmuBytes >> 20; hw[8] = 1; hw[9] = TmuBytes >> 20; return 1; }
    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvStdcall) })] static int WinOpen(int a, int b, int c, int d, int e, int f, int g) => 1;
    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvStdcall) })] static int MinAddress(int tmu) => 0;
    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvStdcall) })] static int MaxAddress(int tmu) => TmuBytes - 8;
    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvStdcall) })] static int CalcMem(int small, int large, int aspect, int fmt) => TexBytes(small, large, aspect, fmt);
    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvStdcall) })] static void BufferSwap(int n) { swaps++; }
    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvStdcall) })]
    static void Download(int tmu, int addr, int evenOdd, int* info)
    {
        int size = TexBytes(info[0], info[1], info[2], info[3]);
        downloads++;
        if (tmu < 0 || tmu >= Tmus || addr < 0 || addr + size > TmuBytes)
        {
            badDownloads++; firstBadDownload ??= $"tmu {tmu} addr {addr:X} size {size:X}";
            return;
        }
        new ReadOnlySpan<byte>((void*)info[4], size).CopyTo(mem[tmu].AsSpan(addr));
    }
    [UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvStdcall) })]
    static void Source(int tmu, int addr, int evenOdd, int* info)
    {
        if (tmu >= 0 && tmu < Tmus) bound[tmu] = (addr, TexBytes(info[0], info[1], info[2], info[3]));
    }

    static readonly (string name, int args)[] Imports =
    {
        ("grBufferSwap",4),("grGlideGetState",4),("grGlideSetState",4),("grDrawTriangle",12),("grLfbUnlock",8),("grLfbLock",24),("grColorCombine",20),
        ("grDrawPoint",4),("grDrawLine",8),("grGlideShutdown",0),("grConstantColorValue",4),("grSstWinClose",0),("grSstSelect",4),("grGlideInit",0),
        ("grSstQueryHardware",4),("grCullMode",4),("grSstWinOpen",28),("grRenderBuffer",4),("grTexClampMode",12),("grTexFilterMode",12),("grTexMipMapMode",12),
        ("grDepthMask",4),("grDepthBufferMode",4),("grDepthBufferFunction",4),("grFogColorValue",4),("grBufferClear",12),("grFogMode",4),("grAlphaBlendFunction",16),
        ("grTexCombine",28),("grAlphaCombine",20),("grTexMaxAddress",4),("grSstQueryBoards",4),("grTexCalcMemRequired",16),("grChromakeyMode",4),("grTexMinAddress",4),
        ("grTexDownloadTable",12),("grTexDownloadMipMap",16),("grChromakeyValue",4),("grTexSource",16),
    };

    // ---------------- the game's side ----------------
    class Tex { public int id, block = -1, w, h, v, refs; public bool onPurge, hwFlag; public int gen; }
    static byte* zg;                                   // zglide.dll base
    static byte* blocks; const int BlockSize = 256 * 256 + 16;
    static int* texStruct; static int** srcCell; static byte* palette;
    static uint Z(uint va) => *(uint*)(zg + (va - 0x10000000));
    static int SetState(int state, int arg) => ((delegate* unmanaged[Cdecl]<int, int, int>)(zg + 0x2dd0))(state, arg);

    static int Main(string[] args)
    {
        if (args.Length >= 2 && args[0] == "probe") return Probe(args[1]);
        string dll = Path.GetFullPath(args[0]), glide = Path.GetFullPath(args[1]);
        if (args.Length > 2) Tmus = int.Parse(args[2]);
        if (args.Length > 3) TmuBytes = int.Parse(args[3]) * 1024;
        int frames = args.Length > 4 ? int.Parse(args[4]) : 6000;
        int seed = args.Length > 5 ? int.Parse(args[5]) : 1;
        int pool = args.Length > 6 ? int.Parse(args[6]) : 96;
        bool verbose = args.Contains("-v");

        // run dir: the DLL under test as zglide.dll next to a glide2x.dll so the loader is satisfied
        string run = Path.Combine(Path.GetTempPath(), "zgharness-" + Environment.ProcessId);
        Directory.CreateDirectory(run);
        File.Copy(dll, Path.Combine(run, "zglide.dll"), true);
        File.Copy(glide, Path.Combine(run, "glide2x.dll"), true);
        if (args.Contains("-reloc")) VirtualAlloc((IntPtr)0x10000000, (UIntPtr)0x10000, 0x2000, 1);   // occupy the preferred base so Windows has to relocate the DLL
        IntPtr hmod = LoadLibraryExW(Path.Combine(run, "zglide.dll"), IntPtr.Zero, 8 /*LOAD_WITH_ALTERED_SEARCH_PATH*/);
        if (hmod == IntPtr.Zero) { Console.WriteLine("LoadLibrary failed " + Marshal.GetLastWin32Error()); return 2; }
        zg = (byte*)hmod;

        // point zglide's imports at the fake card
        byte* stubs = (byte*)VirtualAlloc(IntPtr.Zero, (UIntPtr)4096, 0x3000, 0x40);
        uint* iat = (uint*)(zg + 0x180E4);
        VirtualProtect((IntPtr)iat, (UIntPtr)(Imports.Length * 4), 4, out _);
        for (int i = 0; i < Imports.Length; i++)
        {
            byte* s = stubs + i * 8;
            s[0] = 0x33; s[1] = 0xC0;                                             // xor eax,eax
            if (Imports[i].args == 0) s[2] = 0xC3; else { s[2] = 0xC2; s[3] = (byte)Imports[i].args; s[4] = 0; }   // ret n
            iat[i] = Imports[i].name switch
            {
                "grSstQueryHardware" => (uint)(delegate* unmanaged[Stdcall]<int*, int>)&QueryHardware,
                "grSstWinOpen" => (uint)(delegate* unmanaged[Stdcall]<int, int, int, int, int, int, int, int>)&WinOpen,
                "grTexMinAddress" => (uint)(delegate* unmanaged[Stdcall]<int, int>)&MinAddress,
                "grTexMaxAddress" => (uint)(delegate* unmanaged[Stdcall]<int, int>)&MaxAddress,
                "grTexCalcMemRequired" => (uint)(delegate* unmanaged[Stdcall]<int, int, int, int, int>)&CalcMem,
                "grBufferSwap" => (uint)(delegate* unmanaged[Stdcall]<int, void>)&BufferSwap,
                "grTexDownloadMipMap" => (uint)(delegate* unmanaged[Stdcall]<int, int, int, int*, void>)&Download,
                "grTexSource" => (uint)(delegate* unmanaged[Stdcall]<int, int, int, int*, void>)&Source,
                _ => (uint)s,
            };
        }
        mem = new byte[Tmus][]; for (int t = 0; t < Tmus; t++) mem[t] = new byte[TmuBytes];
        bound = new (int, int)[Tmus];

        // FirstDevice with the same settings nitro.exe passes
        int* dev = (int*)NativeMemory.AllocZeroed(0x80);
        dev[0] = (int)NativeMemory.AllocZeroed(0x100);
        dev[1] = 8; dev[2] = 0x300; dev[4] = 1; dev[5] = 0x40ffffff; dev[6] = 0x43fa0000; dev[7] = 0x48f42400;
        dev[10] = 0x400; dev[15] = 640; dev[16] = 480; dev[17] = 0x7d00;
        int rc = ((delegate* unmanaged[Cdecl]<int*, int>)GetProcAddress(hmod, "FirstDevice"))(dev);
        if (rc != 0) { Console.WriteLine("FirstDevice failed " + rc); return 2; }
        var renderRefresh = (delegate* unmanaged[Cdecl]<int>)GetProcAddress(hmod, "RenderRefresh");
        var refreshDisplay = (delegate* unmanaged[Cdecl]<void>)GetProcAddress(hmod, "RefreshDisplay");
        var updateTexture = (delegate* unmanaged[Cdecl]<int**, int, int>)GetProcAddress(hmod, "UpdateTexture");
        var getOrLoad = (delegate* unmanaged[Cdecl]<int**, int, void>)(zg + 0x1850);

        // game texture memory: a pool of fixed blocks, like the game's fixed-size texture heap, so addresses get reused
        blocks = (byte*)NativeMemory.AllocZeroed((nuint)(pool * BlockSize));
        texStruct = (int*)NativeMemory.AllocZeroed(64); srcCell = (int**)NativeMemory.AllocZeroed(8); *srcCell = texStruct;
        palette = (byte*)NativeMemory.AllocZeroed(4 + 512);
        *(int*)palette = 256;
        for (int i = 0; i < 256; i++) *(ushort*)(palette + 4 + i * 2) = (ushort)(((i & 0x1f) << 11) | (((i >> 5) & 7) << 8));

        var rng = new Random(seed);
        var texs = new Dictionary<int, Tex>();
        var freeBlocks = new Stack<int>(Enumerable.Range(0, pool).Reverse());
        var purge = new LinkedList<Tex>();             // first = most recently released, last = oldest (the game purges from the tail)
        int[] dims = { 32, 64, 64, 64, 128, 128, 128, 256, 256 };
        int nextGen = 0, purges = 0, freeCalls = 0;

        void Fill(Tex t)
        {
            byte* o = blocks + (long)t.block * BlockSize;
            *(int*)o = t.w; *(int*)(o + 4) = t.h;
            new Span<byte>(o + 8, t.w * t.h).Fill((byte)t.v);
        }
        int Key(Tex t) => (int)(blocks + (long)t.block * BlockSize + 8);
        void SetSrc(Tex t) { texStruct[0] = t.w; texStruct[1] = t.h; texStruct[2] = Key(t); texStruct[3] = (int)palette; texStruct[4] = 0xff; }

        bool Acquire(Tex t)
        {
            if (t.block >= 0)
            {
                if (t.onPurge) { purge.Remove(t); t.onPurge = false; t.hwFlag = false; }
                t.refs++; return true;
            }
            if (freeBlocks.Count == 0)
            {
                if (purge.Count == 0) return false;
                // the game's purge: prefer an unreferenced texture the renderer says it does not hold, else the oldest one and tell the renderer
                Tex victim = null;
                for (var n = purge.Last; n != null; n = n.Previous) if (!n.Value.hwFlag) { victim = n.Value; break; }
                if (victim == null) { victim = purge.Last.Value; SetState(12, Key(victim)); freeCalls++; }
                purge.Remove(victim); victim.onPurge = false; victim.hwFlag = false;
                freeBlocks.Push(victim.block); victim.block = -1; purges++;
            }
            t.block = freeBlocks.Pop();
            int d = dims[rng.Next(dims.Length)];
            t.w = d; t.h = rng.Next(4) == 0 ? Math.Max(16, d / 2) : d;      // some 2:1 textures
            t.v = 1 + (nextGen++ * 37 + t.id) % 254; t.gen++;
            Fill(t);
            t.refs = 1; return true;
        }
        void Release(Tex t)
        {
            if (--t.refs > 0) return;
            purge.AddFirst(t); t.onPurge = true;
            t.hwFlag = SetState(11, Key(t)) != 0;
        }

        // one mission: a few always-on textures (sky, HUD, the car), a sliding window of world textures
        // (terrain you drive through), bursts of effects (fire, smoke), and a HUD texture rewritten in place
        int Always = 24, Window = args.Length > 7 && !args[7].StartsWith("-") ? int.Parse(args[7]) : 40;
        var active = new List<Tex>();
        Tex Get(int id) { if (!texs.TryGetValue(id, out var t)) texs[id] = t = new Tex { id = id }; return t; }
        long draws = 0, wrongShown = 0, wrongHidden = 0, framesShown = 0, framesDropped = 0, noRoom = 0; int dropRun = 0, maxDropRun = 0;
        int firstWrongFrame = -1; string firstWrong = null;
        int maxCount = 0; uint maxNext = 0;

        for (int f = 0; f < frames; f++)
        {
            // working set for this frame
            var want = new List<int>();
            for (int i = 0; i < Always; i++) want.Add(i);
            int pos = f / 6;                                                    // drive forward: one new world texture every 6 frames
            for (int i = 0; i < Window; i++) want.Add(1000 + pos + i);
            if (f % 200 < 60) for (int i = 0; i < 8; i++) want.Add(500000 + (f / 200) * 8 + i);   // an explosion now and then
            var wantSet = new HashSet<int>(want);
            foreach (var t in active.Where(t => !wantSet.Contains(t.id)).ToList()) { Release(t); active.Remove(t); }
            foreach (int id in want) { var t = Get(id); if (!active.Contains(t)) { if (Acquire(t)) active.Add(t); else noRoom++; } }

            renderRefresh();
            int swapsBefore = swaps;
            var wrongThisFrame = new List<string>();
            if (f % 5 == 0 && active.Count > 0)
            {   // HUD-style texture rewritten in place, then the game calls UpdateTexture
                var t = active[0]; t.v = 1 + (nextGen++ * 37 + t.id) % 254; Fill(t); SetSrc(t); updateTexture(srcCell, 1);
            }
            foreach (var t in active.OrderBy(_ => rng.Next()))
            {
                SetSrc(t);
                getOrLoad(srcCell, 0);
                draws++;
                // what the card would draw: only TMU 0 is ever switched on by this renderer
                var (addr, size) = bound[0];
                int need = t.w * t.h * 2;
                ushort got = size >= 2 ? BitConverter.ToUInt16(mem[0], addr) : (ushort)0;
                ushort expect = Expected(t.v);
                bool ok = size >= need && Uniform(mem[0], addr, need, expect);
                if (!ok) wrongThisFrame.Add($"frame {f}: texture #{t.id} ({t.w}x{t.h}, value {t.v}) drawn from tmu0@{addr:X} size {size:X} holding {got:X4}, expected {expect:X4}");
            }
            refreshDisplay();
            bool shown = swaps != swapsBefore;
            if (shown) { framesShown++; dropRun = 0; } else { framesDropped++; maxDropRun = Math.Max(maxDropRun, ++dropRun); }
            if (wrongThisFrame.Count > 0)
            {
                if (shown) { wrongShown += wrongThisFrame.Count; if (firstWrongFrame < 0) { firstWrongFrame = f; firstWrong = wrongThisFrame[0]; } if (verbose) foreach (var s in wrongThisFrame.Take(3)) Console.WriteLine("  WRONG " + s); }
                else wrongHidden += wrongThisFrame.Count;
            }
            uint list = Z(0x1001fd4c);
            int count = *(int*)(list + 4);
            maxCount = Math.Max(maxCount, count); maxNext = Math.Max(maxNext, Z(0x1001fd20));
            if (verbose && f % 500 == 0) Console.WriteLine($"  f{f}: cache {count}/{*(int*)list} next {Z(0x1001fd20):X} tmu cur/used/total {Z(0x1001f750)}/{Z(0x1001f894)}/{Z(0x1001fd40)} downloads {downloads} purges {purges}");
        }

        Console.WriteLine($"{Path.GetFileName(dll)}: tmus={Tmus} tmuKB={TmuBytes / 1024} frames={frames} seed={seed} pool={pool} window={Window} loaded at {(uint)zg:X8}");
        Console.WriteLine($"  draws {draws}, uploads {downloads}, game purges {purges} (free calls sent {freeCalls}), frames shown {framesShown}, dropped for a flush {framesDropped} (longest freeze {maxDropRun} frames)");
        Console.WriteLine($"  cache entries max {maxCount}/1024, texture memory high mark {maxNext:X}, used second TMU: {(Z(0x1001f894) > 1 ? "yes" : "no")}, uploads outside memory {badDownloads}{(firstBadDownload != null ? " (" + firstBadDownload + ")" : "")}, textures the game could not load {noRoom}");
        Console.WriteLine($"  WRONG TEXTURE ON SCREEN: {wrongShown} draws" + (firstWrongFrame >= 0 ? $", first at frame {firstWrongFrame}: {firstWrong}" : "") + $"; wrong in dropped frames (not visible): {wrongHidden}");
        Console.WriteLine(wrongShown == 0 && badDownloads == 0 ? "  RESULT: PASS" : "  RESULT: FAIL");
        return wrongShown == 0 && badDownloads == 0 ? 0 : 1;
    }

    // the renderer's 8-bit -> ARGB1555 conversion through the palette set up in Main
    static ushort Expected(int v)
    {
        int c = ((v & 0x1f) << 11) | (((v >> 5) & 7) << 8);                   // RGB565 palette entry
        int r5 = (c >> 11) & 0x1f, g5 = (c >> 6) & 0x1f, b5 = c & 0x1f;
        return (ushort)(0x8000 | (r5 << 10) | (g5 << 5) | b5);
    }
    static bool Uniform(byte[] m, int addr, int bytes, ushort word)
    {
        if (addr < 0 || addr + bytes > m.Length) return false;
        var s = MemoryMarshal.Cast<byte, ushort>(m.AsSpan(addr, bytes));
        foreach (var x in s) if (x != word) return false;
        return true;
    }

    // ask the real dgVoodoo Glide2x.dll what card it emulates with the conf next to it (no window is opened)
    static int Probe(string dir)
    {
        IntPtr g = LoadLibraryExW(Path.Combine(Path.GetFullPath(dir), "Glide2x.dll"), IntPtr.Zero, 8);
        if (g == IntPtr.Zero) { Console.WriteLine("LoadLibrary failed " + Marshal.GetLastWin32Error()); return 2; }
        ((delegate* unmanaged[Stdcall]<void>)GetProcAddress(g, "_grGlideInit@0"))();
        int* hw = stackalloc int[64];
        int ok = ((delegate* unmanaged[Stdcall]<int*, int>)GetProcAddress(g, "_grSstQueryHardware@4"))(hw);
        Console.WriteLine($"grSstQueryHardware={ok} num_sst={hw[0]} type={hw[1]} fbRam={hw[2]} fbiRev={hw[3]} nTexelfx={hw[4]} sli={hw[5]} tmu0 rev/ram={hw[6]}/{hw[7]} tmu1 rev/ram={hw[8]}/{hw[9]}");
        ((delegate* unmanaged[Stdcall]<void>)GetProcAddress(g, "_grGlideShutdown@0"))();
        return 0;
    }
}



