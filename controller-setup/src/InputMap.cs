// Reading and writing input.map, gamekey.map and this app's own settings file.
//
// input.map rules, read out of nitro.exe's loader (fcn 0x4403f0 and its callers):
//  * "name {" ... "}" is one entry. One action may have many entries; any of them triggers it.
//  * Each line is "+ device key" or "- device key". An entry fires only when every "+"
//    key is held and every "-" key is NOT held. So "+ Button5 / + Button1" is a real
//    LB+A combo, built into the game.
//  * At most 8 lines per entry ("chord too big") and at most 100 button entries in the
//    whole file ("too many discrete controls").
//  * For a stick/trigger axis, "-" or "+" only picks the direction.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace I76Pad
{
    class MapLine
    {
        public char Sign;
        public string Device;
        public string Key;
    }

    class MapBlock
    {
        public string Name;
        public List<MapLine> Lines = new List<MapLine>();
    }

    class Segment
    {
        public MapBlock Block;                 // null: comments or blank lines
        public List<string> Raw = new List<string>();
    }

    static class MapParser
    {
        static readonly Regex Head = new Regex(@"^\s*([A-Za-z0-9_]+)\s*\{\s*$");
        static readonly Regex LineRx = new Regex(@"^\s*([+-])\s*(\S+)\s+(\S+)");

        public static List<Segment> Parse(IEnumerable<string> lines)
        {
            var segs = new List<Segment>();
            Segment cur = null;
            foreach (var raw in lines)
            {
                string line = raw.TrimEnd('\r', '\n');
                if (cur != null && cur.Block != null)
                {
                    cur.Raw.Add(line);
                    string t = StripComment(line).Trim();
                    if (t.StartsWith("}")) { cur = null; continue; }
                    var m = LineRx.Match(t);
                    if (m.Success)
                    {
                        var ml = new MapLine();
                        ml.Sign = m.Groups[1].Value[0];
                        ml.Device = m.Groups[2].Value;
                        ml.Key = m.Groups[3].Value;
                        cur.Block.Lines.Add(ml);
                    }
                    continue;
                }
                var h = Head.Match(StripComment(line));
                if (h.Success)
                {
                    cur = new Segment();
                    cur.Block = new MapBlock();
                    cur.Block.Name = h.Groups[1].Value;
                    cur.Raw.Add(line);
                    segs.Add(cur);
                    continue;
                }
                if (cur == null || cur.Block != null)
                {
                    cur = new Segment();
                    segs.Add(cur);
                }
                cur.Raw.Add(line);
            }
            return segs;
        }

        static string StripComment(string s)
        {
            int i = s.IndexOf('#');
            return i >= 0 ? s.Substring(0, i) : s;
        }
    }

    class Settings
    {
        public int Joystick = 1;
        public PadInput Shift = PadInput.None;
        public bool ShiftKnown;
        public string Labels = "auto";      // auto / xbox / plain
        public bool OnlySendToGame = true;
        public Dictionary<string, PadInput> SenderNormal = new Dictionary<string, PadInput>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, PadInput> SenderShift = new Dictionary<string, PadInput>(StringComparer.OrdinalIgnoreCase);
        // Actions whose normal button keeps working while Shift is held (no "- Shift" line),
        // so you can hold main fire and fire a shifted gun at the same time.
        public HashSet<string> KeepWithShift = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "weapon_fire" };

        public const string FileName = "controller-setup.ini";

        public static Settings Load(string folder)
        {
            var s = new Settings();
            string path = Path.Combine(folder, FileName);
            if (!File.Exists(path)) return s;
            string section = "";
            foreach (var raw in File.ReadAllLines(path))
            {
                string line = raw.Trim();
                if (line.Length == 0 || line.StartsWith(";") || line.StartsWith("#")) continue;
                if (line.StartsWith("[")) { section = line.Trim('[', ']').ToLowerInvariant(); continue; }
                int eq = line.IndexOf('=');
                if (eq < 0) continue;
                string k = line.Substring(0, eq).Trim(), v = line.Substring(eq + 1).Trim();
                PadInput p;
                if (section == "settings")
                {
                    if (k == "joystick") { int j; if (int.TryParse(v, out j) && (j == 1 || j == 2)) s.Joystick = j; }
                    else if (k == "shift") { s.ShiftKnown = true; if (PadInput.TryParse(v, out p)) s.Shift = p; }
                    else if (k == "labels") s.Labels = v;
                    else if (k == "onlysendtogame") s.OnlySendToGame = v != "0";
                    else if (k == "keepwithshift")
                    {
                        s.KeepWithShift.Clear();
                        foreach (var id in v.Split(new[] { ',', ' ' }, StringSplitOptions.RemoveEmptyEntries)) s.KeepWithShift.Add(id);
                    }
                }
                else if (section == "keys" && PadInput.TryParse(v, out p))
                {
                    if (k.EndsWith(".shift", StringComparison.OrdinalIgnoreCase)) s.SenderShift[k.Substring(0, k.Length - 6)] = p;
                    else s.SenderNormal[k] = p;
                }
            }
            return s;
        }

        public void Save(string folder)
        {
            var sb = new StringBuilder();
            sb.AppendLine("; I76 Controller Setup settings. Controller bindings for driving, weapons etc.");
            sb.AppendLine("; live in input.map. The [keys] below are pressed by the app while it runs.");
            sb.AppendLine("[settings]");
            sb.AppendLine("joystick=" + Joystick);
            sb.AppendLine("shift=" + (Shift.IsSet ? Shift.MapName : "none"));
            sb.AppendLine("labels=" + Labels);
            sb.AppendLine("onlysendtogame=" + (OnlySendToGame ? "1" : "0"));
            sb.AppendLine("; Buttons that keep working while Shift is held (comma-separated action names)");
            sb.AppendLine("keepwithshift=" + string.Join(",", KeepWithShift.ToArray()));
            sb.AppendLine("[keys]");
            foreach (var kv in SenderNormal) sb.AppendLine(kv.Key + "=" + kv.Value.MapName);
            foreach (var kv in SenderShift) sb.AppendLine(kv.Key + ".shift=" + kv.Value.MapName);
            File.WriteAllText(Path.Combine(folder, FileName), sb.ToString(), Encoding.ASCII);
        }
    }

    // The controller half of input.map, as this app edits it.
    class PadProfile
    {
        public int Joystick = 1;
        public PadInput Shift = PadInput.None;
        public Dictionary<string, PadInput> Normal = new Dictionary<string, PadInput>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, PadInput> Shifted = new Dictionary<string, PadInput>(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, char> AxisSign = new Dictionary<string, char>(StringComparer.OrdinalIgnoreCase);
        public List<Segment> Segments = new List<Segment>();
        public HashSet<Segment> Managed = new HashSet<Segment>();
        public int KeptPadEntries;   // controller entries this app does not understand; left as they are

        public const string Marker = "#[controller-setup]";

        string Dev { get { return "joystick" + Joystick; } }

        bool IsOurDevice(MapLine l) { return string.Equals(l.Device, Dev, StringComparison.OrdinalIgnoreCase); }

        public static PadProfile Load(List<Segment> segs, Settings st)
        {
            var p = new PadProfile();
            p.Joystick = st.Joystick;
            p.Segments = segs;
            p.Shift = st.Shift;
            if (!st.ShiftKnown) p.Shift = InferShift(segs, p.Dev);

            foreach (var seg in segs)
            {
                var b = seg.Block;
                if (b == null || b.Lines.Count == 0) continue;
                if (!b.Lines.All(p.IsOurDevice)) continue;
                var act = Catalog.Find(b.Name);
                if (act == null || act.Kind == ActKind.Sender) { p.KeptPadEntries++; continue; }
                if (!string.Equals(act.Id, b.Name, StringComparison.OrdinalIgnoreCase))
                {
                    // A linked twin (e.g. track_pitch_plus); rewritten from its main action.
                    p.Managed.Add(seg);
                    continue;
                }
                PadInput first;
                if (act.Kind == ActKind.Analog)
                {
                    if (b.Lines.Count == 1 && PadInput.TryParse(b.Lines[0].Key, out first) && first.Kind == PadKind.Axis && !p.Normal.ContainsKey(act.Id))
                    {
                        p.Normal[act.Id] = first;
                        p.AxisSign[act.Id] = b.Lines[0].Sign;
                        p.Managed.Add(seg);
                    }
                    else p.KeptPadEntries++;
                    continue;
                }
                var plus = new List<PadInput>();
                bool ok = true;
                foreach (var l in b.Lines)
                {
                    PadInput pi;
                    if (!PadInput.TryParse(l.Key, out pi) || !pi.IsDiscrete) { ok = false; break; }
                    if (l.Sign == '+') plus.Add(pi);
                }
                if (ok && plus.Count == 1 && !p.Normal.ContainsKey(act.Id))
                {
                    p.Normal[act.Id] = plus[0]; p.Managed.Add(seg);
                }
                else if (ok && plus.Count == 2 && p.Shift.IsSet && plus.Contains(p.Shift) && plus[0] != plus[1] && !p.Shifted.ContainsKey(act.Id))
                {
                    p.Shifted[act.Id] = plus[0] == p.Shift ? plus[1] : plus[0];
                    p.Managed.Add(seg);
                }
                else p.KeptPadEntries++;
            }
            return p;
        }

        static PadInput InferShift(List<Segment> segs, string dev)
        {
            var counts = new Dictionary<PadInput, int>();
            foreach (var seg in segs)
            {
                if (seg.Block == null) continue;
                var plus = seg.Block.Lines.Where(l => l.Sign == '+' && string.Equals(l.Device, dev, StringComparison.OrdinalIgnoreCase)).ToList();
                if (plus.Count != 2) continue;
                foreach (var l in plus)
                {
                    PadInput p;
                    if (PadInput.TryParse(l.Key, out p) && p.IsDiscrete)
                    {
                        int c; counts.TryGetValue(p, out c); counts[p] = c + 1;
                    }
                }
            }
            if (counts.Count == 0) return PadInput.None;
            return counts.OrderByDescending(kv => kv.Value).First().Key;
        }

        // Buttons that have something on the shift layer get "- Shift" on their normal
        // entry, so holding Shift turns their normal action off.
        public static HashSet<PadInput> ShiftedInputs(PadProfile p, Settings st)
        {
            var hs = new HashSet<PadInput>(p.Shifted.Values);
            foreach (var v in st.SenderShift.Values) hs.Add(v);
            return hs;
        }

        public List<string> BuildOurLines(Settings st)
        {
            var o = new List<string>();
            var shiftedInputs = ShiftedInputs(this, st);
            o.Add(Marker + " Controller entries for " + Dev + ", written by I76 Controller Setup on " + DateTime.Now.ToString("yyyy-MM-dd HH:mm") + ".");
            o.Add(Marker + " Edit them in I76ControllerSetup.exe. The game's own Controls screen can drop combo entries.");
            if (Shift.IsSet) o.Add(Marker + " Shift button: " + Shift.MapName);
            foreach (var a in Catalog.All)
            {
                if (a.Kind == ActKind.Sender) continue;
                PadInput n;
                if (Normal.TryGetValue(a.Id, out n) && n.IsSet)
                {
                    foreach (var id in a.AllIds())
                    {
                        o.Add(id + " {");
                        if (a.Kind == ActKind.Analog)
                        {
                            char sign;
                            if (!AxisSign.TryGetValue(a.Id, out sign)) sign = '-';
                            o.Add("   " + sign + " " + Dev + "  " + n.MapName);
                        }
                        else
                        {
                            o.Add("   + " + Dev + "  " + n.MapName);
                            if (Shift.IsSet && shiftedInputs.Contains(n) && !st.KeepWithShift.Contains(a.Id)) o.Add("   - " + Dev + "  " + Shift.MapName);
                        }
                        o.Add("}");
                    }
                }
                PadInput s;
                if (a.Kind == ActKind.Native && Shift.IsSet && Shifted.TryGetValue(a.Id, out s) && s.IsSet)
                {
                    foreach (var id in a.AllIds())
                    {
                        o.Add(id + " {");
                        o.Add("   + " + Dev + "  " + Shift.MapName);
                        o.Add("   + " + Dev + "  " + s.MapName);
                        o.Add("}");
                    }
                }
            }
            return o;
        }

        public List<string> BuildFile(Settings st, out int discreteCount)
        {
            var o = new List<string>();
            foreach (var seg in Segments)
            {
                if (Managed.Contains(seg)) continue;
                foreach (var line in seg.Raw)
                    if (!line.StartsWith(Marker)) o.Add(line);
            }
            while (o.Count > 0 && o[o.Count - 1].Trim().Length == 0) o.RemoveAt(o.Count - 1);
            o.AddRange(BuildOurLines(st));
            discreteCount = 0;
            foreach (var seg in MapParser.Parse(o))
                if (seg.Block != null && !Catalog.AnalogIds.Contains(seg.Block.Name)) discreteCount++;
            return o;
        }

        public static string KeyboardText(List<Segment> segs, string actionId)
        {
            var keys = new List<string>();
            foreach (var seg in segs)
            {
                var b = seg.Block;
                if (b == null || !string.Equals(b.Name, actionId, StringComparison.OrdinalIgnoreCase)) continue;
                foreach (var l in b.Lines)
                {
                    if (l.Sign != '+') continue;
                    if (l.Device.Equals("keyboard", StringComparison.OrdinalIgnoreCase)) keys.Add(l.Key);
                    else if (l.Device.Equals("mouse", StringComparison.OrdinalIgnoreCase)) keys.Add("Mouse " + l.Key);
                }
            }
            return string.Join(", ", keys.Distinct().ToArray());
        }
    }

    static class GameKeys
    {
        // gamekey.map: "NAME   KEY" per line, KEY may be a combo like Control+P.
        public static Dictionary<string, string> Load(string folder)
        {
            var d = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            string path = Path.Combine(folder, "gamekey.map");
            if (!File.Exists(path)) return d;
            foreach (var raw in File.ReadAllLines(path))
            {
                string t = raw.Trim();
                if (t.Length == 0 || t.StartsWith("#")) continue;
                var parts = t.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
                if (parts.Length < 2) continue;
                if (!d.ContainsKey(parts[0])) d[parts[0]] = parts[1];
            }
            return d;
        }
    }
}

