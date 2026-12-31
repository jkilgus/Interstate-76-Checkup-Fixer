// Controller inputs, named the way input.map names them, plus friendly labels.
using System;
using System.Collections.Generic;
using System.Text;
using Microsoft.Win32;

namespace I76Pad
{
    enum PadKind { None, Button, Hat, Axis }

    struct PadInput : IEquatable<PadInput>
    {
        public PadKind Kind;
        public int Index; // Button: 1..32. Hat: 0 Up, 1 Right, 2 Down, 3 Left. Axis: 0 X .. 5 V.

        public static readonly PadInput None = new PadInput();

        public PadInput(PadKind kind, int index) { Kind = kind; Index = index; }

        public bool IsSet { get { return Kind != PadKind.None; } }
        public bool IsDiscrete { get { return Kind == PadKind.Button || Kind == PadKind.Hat; } }

        // Names nitro.exe accepts (from its own name table).
        public static readonly string[] AxisMapNames = { "Left/Right", "Down/Up", "Throttle", "Rudder", "5thAxis", "6thAxis" };
        public static readonly string[] HatMapNames = { "HatUp", "HatRight", "HatDown", "HatLeft" };

        public string MapName
        {
            get
            {
                switch (Kind)
                {
                    case PadKind.Button: return "Button" + Index;
                    case PadKind.Hat: return HatMapNames[Index];
                    case PadKind.Axis: return AxisMapNames[Index];
                }
                return "";
            }
        }

        public static bool TryParse(string name, out PadInput p)
        {
            p = None;
            if (string.IsNullOrEmpty(name)) return false;
            if (name.StartsWith("Button", StringComparison.OrdinalIgnoreCase))
            {
                int n;
                if (int.TryParse(name.Substring(6), out n) && n >= 1 && n <= 32) { p = new PadInput(PadKind.Button, n); return true; }
                return false;
            }
            for (int i = 0; i < HatMapNames.Length; i++)
                if (string.Equals(name, HatMapNames[i], StringComparison.OrdinalIgnoreCase)) { p = new PadInput(PadKind.Hat, i); return true; }
            for (int i = 0; i < AxisMapNames.Length; i++)
                if (string.Equals(name, AxisMapNames[i], StringComparison.OrdinalIgnoreCase)) { p = new PadInput(PadKind.Axis, i); return true; }
            return false;
        }

        static readonly string[] XboxButtons = { "", "A", "B", "X", "Y", "LB", "RB", "Back", "Start", "Left stick click", "Right stick click" };
        static readonly string[] XboxAxes = { "Left stick left/right", "Left stick up/down", "Triggers (LT/RT)", "Right stick up/down", "Right stick left/right", "6th axis" };
        static readonly string[] PlainAxes = { "X axis (left/right)", "Y axis (up/down)", "Z axis (throttle)", "R axis (rudder)", "U axis", "V axis" };
        static readonly string[] HatWords = { "Up", "Right", "Down", "Left" };

        public string Label(bool xbox)
        {
            switch (Kind)
            {
                case PadKind.Button:
                    if (xbox && Index < XboxButtons.Length) return XboxButtons[Index];
                    return "Button " + Index;
                case PadKind.Hat:
                    return (xbox ? "D-pad " : "Hat ") + HatWords[Index];
                case PadKind.Axis:
                    return xbox ? XboxAxes[Index] : PlainAxes[Index];
            }
            return "";
        }

        public bool Equals(PadInput o) { return Kind == o.Kind && Index == o.Index; }
        public override bool Equals(object o) { return o is PadInput && Equals((PadInput)o); }
        public override int GetHashCode() { return ((int)Kind << 8) | Index; }
        public static bool operator ==(PadInput a, PadInput b) { return a.Equals(b); }
        public static bool operator !=(PadInput a, PadInput b) { return !a.Equals(b); }
        public override string ToString() { return MapName; }
    }

    class PadState
    {
        public bool Connected;
        public bool[] Buttons = new bool[33];  // 1..32
        public bool[] Hat = new bool[4];
        public double[] Axes = new double[6];  // -1..1
        public bool[] HasAxis = new bool[6];

        public bool IsDown(PadInput p)
        {
            if (!Connected) return false;
            if (p.Kind == PadKind.Button) return p.Index >= 1 && p.Index <= 32 && Buttons[p.Index];
            if (p.Kind == PadKind.Hat) return Hat[p.Index];
            return false;
        }

        public List<PadInput> PressedDiscrete()
        {
            var l = new List<PadInput>();
            if (!Connected) return l;
            for (int i = 0; i < 4; i++) if (Hat[i]) l.Add(new PadInput(PadKind.Hat, i));
            for (int i = 1; i <= 32; i++) if (Buttons[i]) l.Add(new PadInput(PadKind.Button, i));
            return l;
        }
    }

    class PadDevice
    {
        public int Id;            // winmm id: 0 = game's joystick1, 1 = joystick2
        public bool Connected;
        public string Name = "";
        public int NumButtons;
        public Native.JOYCAPS Caps;

        public static PadDevice Probe(int id)
        {
            var d = new PadDevice();
            d.Id = id;
            var caps = new Native.JOYCAPS();
            int r = Native.joyGetDevCaps(new IntPtr(id), ref caps, System.Runtime.InteropServices.Marshal.SizeOf(typeof(Native.JOYCAPS)));
            if (r != 0) return d;
            var info = new Native.JOYINFOEX();
            info.dwSize = System.Runtime.InteropServices.Marshal.SizeOf(typeof(Native.JOYINFOEX));
            info.dwFlags = Native.JOY_RETURNALL;
            if (Native.joyGetPosEx(id, ref info) != 0) return d;
            d.Connected = true;
            d.Caps = caps;
            d.NumButtons = caps.wNumButtons;
            d.Name = OemName(id, caps.szRegKey);
            if (string.IsNullOrEmpty(d.Name)) d.Name = caps.szPname ?? "";
            return d;
        }

        // Same registry lookup the game does, to get the real product name.
        static string OemName(int id, string regKey)
        {
            if (string.IsNullOrEmpty(regKey)) return null;
            string valName = "Joystick" + (id + 1) + "OEMName";
            foreach (RegistryKey root in new[] { Registry.CurrentUser, Registry.LocalMachine })
            {
                try
                {
                    using (var k = root.OpenSubKey(@"System\CurrentControlSet\Control\MediaResources\Joystick\" + regKey + @"\CurrentJoystickSettings"))
                    {
                        if (k == null) continue;
                        var oem = k.GetValue(valName) as string;
                        if (string.IsNullOrEmpty(oem)) continue;
                        foreach (RegistryKey root2 in new[] { Registry.CurrentUser, Registry.LocalMachine })
                        {
                            using (var k2 = root2.OpenSubKey(@"System\CurrentControlSet\Control\MediaProperties\PrivateProperties\Joystick\OEM\" + oem))
                            {
                                if (k2 == null) continue;
                                var n = k2.GetValue("OEMName") as string;
                                if (!string.IsNullOrEmpty(n)) return n;
                            }
                        }
                        return oem;
                    }
                }
                catch (Exception) { }
            }
            return null;
        }

        static double Norm(int v, int min, int max)
        {
            if (max <= min) return 0;
            double c = (min + (double)max) / 2.0, h = (max - (double)min) / 2.0;
            double x = (v - c) / h;
            if (x < -1) x = -1; if (x > 1) x = 1;
            return x;
        }

        public PadState Read()
        {
            var s = new PadState();
            if (!Connected) return s;
            var info = new Native.JOYINFOEX();
            info.dwSize = System.Runtime.InteropServices.Marshal.SizeOf(typeof(Native.JOYINFOEX));
            info.dwFlags = Native.JOY_RETURNALL;
            if (Native.joyGetPosEx(Id, ref info) != 0) return s;
            s.Connected = true;
            for (int i = 0; i < 32; i++) s.Buttons[i + 1] = (info.dwButtons & (1 << i)) != 0;
            int pov = info.dwPOV;
            if ((Caps.wCaps & Native.JOYCAPS_HASPOV) != 0 && pov >= 0 && pov < 36000)
            {
                // 0 = up, 9000 = right, 18000 = down, 27000 = left; diagonals light two.
                s.Hat[0] = pov > 27000 || pov < 9000;
                s.Hat[1] = pov > 0 && pov < 18000;
                s.Hat[2] = pov > 9000 && pov < 27000;
                s.Hat[3] = pov > 18000;
            }
            s.HasAxis[0] = true; s.HasAxis[1] = true;
            s.Axes[0] = Norm(info.dwXpos, Caps.wXmin, Caps.wXmax);
            s.Axes[1] = Norm(info.dwYpos, Caps.wYmin, Caps.wYmax);
            s.HasAxis[2] = (Caps.wCaps & Native.JOYCAPS_HASZ) != 0;
            s.HasAxis[3] = (Caps.wCaps & Native.JOYCAPS_HASR) != 0;
            s.HasAxis[4] = (Caps.wCaps & Native.JOYCAPS_HASU) != 0;
            s.HasAxis[5] = (Caps.wCaps & Native.JOYCAPS_HASV) != 0;
            if (s.HasAxis[2]) s.Axes[2] = Norm(info.dwZpos, Caps.wZmin, Caps.wZmax);
            if (s.HasAxis[3]) s.Axes[3] = Norm(info.dwRpos, Caps.wRmin, Caps.wRmax);
            if (s.HasAxis[4]) s.Axes[4] = Norm(info.dwUpos, Caps.wUmin, Caps.wUmax);
            if (s.HasAxis[5]) s.Axes[5] = Norm(info.dwVpos, Caps.wVmin, Caps.wVmax);
            return s;
        }

        // A PowerA MOGA in its Android ("D-input") mode: triggers are on the HID
        // simulation page (gas/brake), which winmm and so the game never see, and
        // Z / R are the right stick. Holding View + Menu for 3 s on USB switches it
        // to Xbox ("X-input") mode, where it looks just like a 360 pad.
        public bool IsMogaAndroidMode()
        {
            if (!Connected) return false;
            bool moga = Caps.wMid == 0x24C6 || (Name ?? "").IndexOf("moga", StringComparison.OrdinalIgnoreCase) >= 0;
            return moga && NumButtons != 10 && NumButtons != 11;
        }

        public string Signature { get { return Connected ? Name + "|" + NumButtons + "|" + Caps.wCaps + "|" + Caps.wPid : ""; } }

        public bool LooksLikeXbox()
        {
            string n = (Name ?? "").ToLowerInvariant();
            if (n.Contains("xbox") || n.Contains("x-box") || n.Contains("xinput") || n.Contains("360")) return true;
            return Connected && (NumButtons == 10 || NumButtons == 11) && Native.XInputConnectedCount() > 0;
        }
    }
}

