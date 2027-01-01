using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Windows.Forms;

namespace I76Pad
{
    static class Program
    {
        [STAThread]
        static int Main(string[] args)
        {
            if (args.Length >= 3 && args[0] == "--selftest") return SelfTest(args[1], args[2]);

            try { Native.SetProcessDPIAware(); } catch (Exception) { }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            string folder = null;
            bool send = false;
            foreach (var a in args)
            {
                if (a == "--send") send = true;
                else if (Directory.Exists(a)) folder = Path.GetFullPath(a.TrimEnd('\\', '"'));
            }
            if (folder == null)
            {
                string here = Path.GetDirectoryName(Application.ExecutablePath);
                if (File.Exists(Path.Combine(here, "nitro.exe"))) folder = here;
                else if (File.Exists(@"C:\I76Nitro\nitro.exe")) folder = @"C:\I76Nitro";
            }
            var f = new MainForm(folder);
            if (send) f.Shown += delegate { f.StartSending(); };
            int si = Array.IndexOf(args, "--snapshot");
            if (si >= 0 && si + 1 < args.Length)
            {
                // Draw the window off-screen to a PNG (for checking the layout without
                // taking over the desktop).
                string outPng = args[si + 1];
                f.StartPosition = FormStartPosition.Manual;
                f.Location = new System.Drawing.Point(-30000, -30000);
                f.ShowInTaskbar = false;
                f.Shown += delegate
                {
                    var t = new Timer { Interval = 800 };
                    t.Tick += delegate
                    {
                        t.Stop();
                        if (Array.IndexOf(args, "--end") >= 0) { f.ScrollToEnd(); Application.DoEvents(); }
                        using (var bmp = new System.Drawing.Bitmap(f.Width, f.Height))
                        {
                            f.DrawToBitmap(bmp, new System.Drawing.Rectangle(0, 0, f.Width, f.Height));
                            bmp.Save(outPng);
                        }
                        f.Close();
                    };
                    t.Start();
                };
            }
            Application.Run(f);
            return 0;
        }

        // --selftest <input.map> <report.txt>: load, edit, write, reload, and check.
        static int SelfTest(string mapPath, string reportPath)
        {
            var r = new StringBuilder();
            int fails = 0;
            Action<bool, string> check = (ok, what) => { r.AppendLine((ok ? "PASS " : "FAIL ") + what); if (!ok) fails++; };

            var st = new Settings();
            var segs = MapParser.Parse(File.ReadAllLines(mapPath));
            var p = PadProfile.Load(segs, st);
            r.AppendLine("Loaded " + mapPath + ": " + segs.Count(s => s.Block != null) + " entries, shift guess " + (p.Shift.IsSet ? p.Shift.MapName : "none"));
            foreach (var kv in p.Normal) r.AppendLine("  normal  " + kv.Key + " = " + kv.Value.MapName + (p.AxisSign.ContainsKey(kv.Key) ? " sign " + p.AxisSign[kv.Key] : ""));
            foreach (var kv in p.Shifted) r.AppendLine("  shifted " + kv.Key + " = " + kv.Value.MapName);
            r.AppendLine("  kept as-is: " + p.KeptPadEntries);

            // Simulate the owner's typical edit: LB as shift, LB+A = weapon 1, LB+D-pad up = camera F1,
            // left stick steering, triggers throttle, and a fresh shift_down on D-pad left.
            p.Shift = new PadInput(PadKind.Button, 5); st.Shift = p.Shift; st.ShiftKnown = true;
            p.Normal["steer"] = new PadInput(PadKind.Axis, 0); p.AxisSign["steer"] = '-';
            p.Normal["throttle"] = new PadInput(PadKind.Axis, 2); p.AxisSign["throttle"] = '-';
            p.Normal["shift_down"] = new PadInput(PadKind.Hat, 3);
            p.Normal["pilot_glance_up"] = new PadInput(PadKind.Button, 4);
            p.Shifted["hardpoint1_fire"] = new PadInput(PadKind.Button, 1);
            p.Shifted["pilot_glance_left"] = new PadInput(PadKind.Hat, 3);
            // Main fire on B, and B on the shift layer too (weapon 2): main fire keeps working with shift held.
            p.Normal["weapon_fire"] = new PadInput(PadKind.Button, 2);
            p.Shifted["hardpoint2_fire"] = new PadInput(PadKind.Button, 2);
            p.Normal["track_yaw_delta"] = new PadInput(PadKind.Axis, 4); p.AxisSign["track_yaw_delta"] = '+';
            st.SenderShift["PRESET_VIEW_1"] = new PadInput(PadKind.Hat, 0);

            int discrete;
            var outLines = p.BuildFile(st, out discrete);
            File.WriteAllText(reportPath + ".map", string.Join("\r\n", outLines.ToArray()) + "\r\n", Encoding.ASCII);
            r.AppendLine("Wrote " + reportPath + ".map, discrete entries " + discrete);
            check(discrete <= 100, "under the game's 100-entry limit");
            check(outLines.All(l => l.Length < 250), "every line fits the game's 255-char line buffer");

            var segs2 = MapParser.Parse(outLines);
            foreach (var s in segs2.Where(x => x.Block != null))
                check(s.Block.Lines.Count <= 8, "entry " + s.Block.Name + " has <= 8 lines");

            var st2 = new Settings(); st2.Shift = st.Shift; st2.ShiftKnown = true; st2.SenderShift = st.SenderShift;
            var p2 = PadProfile.Load(segs2, st2);
            check(p2.Normal.ContainsKey("steer") && p2.Normal["steer"].MapName == "Left/Right" && p2.AxisSign["steer"] == '-', "steer round-trips");
            check(p2.Normal.ContainsKey("throttle") && p2.Normal["throttle"].MapName == "Throttle", "throttle round-trips");
            check(p2.Normal.ContainsKey("shift_down") && p2.Normal["shift_down"].MapName == "HatLeft", "shift_down round-trips");
            check(p2.Shifted.ContainsKey("hardpoint1_fire") && p2.Shifted["hardpoint1_fire"].MapName == "Button1", "LB+A weapon 1 round-trips");
            check(p2.Shifted.ContainsKey("pilot_glance_left"), "shifted look-left round-trips");
            foreach (var k in p.Normal.Keys) check(p2.Normal.ContainsKey(k) && p2.Normal[k] == p.Normal[k], "normal " + k + " kept");
            check(p2.KeptPadEntries == p.KeptPadEntries, "unknown controller entries kept (" + p2.KeptPadEntries + ")");

            // The A button carries handbrake normally and weapon 1 when shifted, so the
            // handbrake entry must say "- Button5".
            var ebrake = segs2.Where(x => x.Block != null && x.Block.Name == "e_brake" && x.Block.Lines.Any(l => l.Device == "joystick1")).ToList();
            if (p.Normal.ContainsKey("e_brake") && p.Normal["e_brake"].MapName == "Button1")
                check(ebrake.Count == 1 && ebrake[0].Block.Lines.Any(l => l.Sign == '-' && l.Key == "Button5"), "handbrake on A is blocked while LB is held");
            var wf = segs2.Where(x => x.Block != null && x.Block.Name == "weapon_fire" && x.Block.Lines.Any(l => l.Device == "joystick1")).ToList();
            check(wf.Count == 1 && wf[0].Block.Lines.Count == 1, "main fire on B still works while shift is held (no - Shift line)");
            check(p2.Normal.ContainsKey("track_yaw_delta") && p2.Normal["track_yaw_delta"].MapName == "5thAxis", "chase camera on right stick round-trips");
            var trio = segs2.Where(x => x.Block != null && (x.Block.Name == "track_yaw_minus" || x.Block.Name == "overview_x_minus") && x.Block.Lines.Any(l => l.Key == "HatLeft")).Count();
            check(trio == 2, "look-left twins (track_yaw_minus, overview_x_minus) written with it");
            // shift_down on D-pad left normal + look-left on LB+D-pad left: shift_down must get "- Button5"
            var sd = segs2.First(x => x.Block != null && x.Block.Name == "shift_down" && x.Block.Lines.Any(l => l.Device == "joystick1"));
            check(sd.Block.Lines.Any(l => l.Sign == '-' && l.Key == "Button5"), "D-pad left shift_down blocked while LB held");
            // D-pad up is only used by the camera key sender on the shift layer: any normal
            // D-pad up entry must also get "- Button5".
            foreach (var s in segs2.Where(x => x.Block != null && x.Block.Lines.Count(l => l.Sign == '+' && l.Key == "HatUp") == 1 && x.Block.Lines.Count(l => l.Sign == '+') == 1))
                check(s.Block.Lines.Any(l => l.Sign == '-' && l.Key == "Button5"), s.Block.Name + " on D-pad up blocked while LB held");

            // keyboard entries untouched
            int kb1 = segs.Count(x => x.Block != null && x.Block.Lines.Any(l => l.Device.Equals("keyboard", StringComparison.OrdinalIgnoreCase)));
            int kb2 = segs2.Count(x => x.Block != null && x.Block.Lines.Any(l => l.Device.Equals("keyboard", StringComparison.OrdinalIgnoreCase)));
            check(kb1 == kb2, "keyboard entries kept (" + kb1 + " -> " + kb2 + ")");

            // writing twice gives the same controller section (idempotent)
            int d2;
            var again = p2.BuildFile(st2, out d2);
            check(again.Where(l => !l.StartsWith(PadProfile.Marker)).SequenceEqual(outLines.Where(l => !l.StartsWith(PadProfile.Marker))), "saving again changes nothing");

            // key names used by the sender all resolve
            var gk = GameKeys.Load(Path.GetDirectoryName(Path.GetFullPath(mapPath)));
            foreach (var a in Catalog.All.Where(x => x.Kind == ActKind.Sender))
                check(KeySender.KeyFor(a, gk) != null, "key for " + a.Id + " = " + (KeySender.KeyFor(a, gk) == null ? "?" : KeySender.KeyFor(a, gk).Text));

            r.AppendLine(fails == 0 ? "ALL PASSED" : fails + " FAILED");
            File.WriteAllText(reportPath, r.ToString());
            return fails == 0 ? 0 : 1;
        }
    }
}


