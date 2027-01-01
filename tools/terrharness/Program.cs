// terrharness: runs nitro.exe's own ground-height function (0x4953e0) on a made-up height map
// and checks it against the two candidate surfaces:
//   bilinear  = smooth blend of the four cell corners (what the stock game drives on)
//   triangles = the two flat triangles split (x,z)-(x+1,z+1) (what the 3D card draws after DIAG)
// usage: terrharness <nitro.exe> [more exes...]
using System.Runtime.InteropServices;

unsafe class P
{
    [DllImport("kernel32")] static extern IntPtr VirtualAlloc(IntPtr a, UIntPtr s, uint t, uint p);
    [DllImport("kernel32")] static extern bool VirtualFree(IntPtr a, UIntPtr s, uint t);
    const uint BASE = 0x400000, SIZE = 0x280000;

    static int Main(string[] args)
    {
        if (args.Length == 0) { Console.WriteLine("usage: terrharness nitro.exe [...]"); return 2; }
        int bad = 0;
        foreach (var path in args) bad += Run(path);
        return bad == 0 ? 0 : 1;
    }

    static int Run(string path)
    {
        byte[] d = File.ReadAllBytes(path);
        IntPtr mem = VirtualAlloc((IntPtr)BASE, (UIntPtr)SIZE, 0x3000, 0x40);
        if (mem != (IntPtr)BASE) { Console.WriteLine($"could not map 0x{BASE:x} (got {mem:x})"); return 1; }
        int pe = BitConverter.ToInt32(d, 0x3c), n = BitConverter.ToUInt16(d, pe + 6), sec = pe + 24 + BitConverter.ToUInt16(d, pe + 20);
        for (int i = 0; i < n; i++)
        {
            int o = sec + i * 40;
            uint va = BitConverter.ToUInt32(d, o + 12), rsz = BitConverter.ToUInt32(d, o + 16), raw = BitConverter.ToUInt32(d, o + 20);
            if (va + rsz > SIZE) rsz = va < SIZE ? SIZE - va : 0;
            if (rsz > 0) Marshal.Copy(d, (int)raw, (IntPtr)(BASE + va), (int)rsz);
        }
        var rnd = new Random(76);
        ushort* zone = (ushort*)Marshal.AllocHGlobal(128 * 128 * 2);
        ushort[,] h = new ushort[128, 128];
        for (int z = 0; z < 128; z++) for (int x = 0; x < 128; x++)
        {
            // rough ground with potholes: mostly gentle, some cells dropped hard; random flag bits on top
            int v = 800 + rnd.Next(0, 30) - (rnd.Next(0, 6) == 0 ? rnd.Next(20, 200) : 0);
            h[x, z] = (ushort)v;
            zone[z * 128 + x] = (ushort)(v | (rnd.Next(0, 4) << 13));
        }
        uint* table = (uint*)0x5fb660;
        for (int i = 0; i < 0x4000; i++) table[i] = 0;
        table[0xc00 + (0xc00 >> 7)] = (uint)zone;
        float scale = 0.2f;                       // cells per world unit
        *(float*)0x5fb5a4 = scale;
        var height = (delegate* unmanaged[Cdecl]<double, double, double>)0x4953e0;
        double maxBil = 0, maxTri = 0, maxGap = 0; int pts = 200000;
        for (int i = 0; i < pts; i++)
        {
            double cx = rnd.NextDouble() * 126, cz = rnd.NextDouble() * 126;
            if (i < 2000) { cx = Math.Floor(cx) + (i % 3 == 0 ? 0 : 0.5); cz = Math.Floor(cz) + (i % 2 == 0 ? 0 : 0.5); }
            double got = height(cx / scale, cz / scale);
            double sx = (double)(float)scale * (cx / scale), sz = (double)(float)scale * (cz / scale);
            int ix = (int)Math.Floor(sx), iz = (int)Math.Floor(sz);
            double fx = sx - ix, fz = sz - iz;
            double h00 = h[ix, iz], h10 = h[ix + 1, iz], h01 = h[ix, iz + 1], h11 = h[ix + 1, iz + 1];
            double bil = ((h00 + fx * (h10 - h00)) * (1 - fz) + (h01 + fx * (h11 - h01)) * fz) * 0.1;
            double tri = (fz > fx ? h00 + fz * (h01 - h00) + fx * (h11 - h01) : h00 + fx * (h10 - h00) + fz * (h11 - h10)) * 0.1;
            maxBil = Math.Max(maxBil, Math.Abs(got - bil));
            maxTri = Math.Max(maxTri, Math.Abs(got - tri));
            maxGap = Math.Max(maxGap, Math.Abs(bil - tri));
        }
        double outside = height(-1e6, 5);
        string verdict = maxBil < 1e-3 ? "BILINEAR (stock physics)" : maxTri < 1e-3 ? "TRIANGLES (matches the drawn ground)" : "NEITHER";
        Console.WriteLine($"{Path.GetFileName(path)}\n  {pts} points: worst miss vs bilinear {maxBil:F5}, vs triangles {maxTri:F5}  ->  {verdict}");
        Console.WriteLine($"  biggest gap between the two surfaces on this test map: {maxGap:F3} world units; off-map height {outside}");
        Marshal.FreeHGlobal((IntPtr)zone);
        VirtualFree((IntPtr)BASE, UIntPtr.Zero, 0x8000);
        return verdict == "NEITHER" ? 1 : 0;
    }
}
