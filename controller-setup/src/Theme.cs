// Light and dark colours for the window. Dark is the default; the choice is kept in
// HKCU\Software\I76ControllerSetup (Dark = 1/0), so it follows you between game folders.
using System;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Win32;

namespace I76Pad
{
    // An on/off switch drawn as a pill with a knob, with its label to the left.
    class ToggleSwitch : CheckBox
    {
        public ToggleSwitch()
        {
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
            AutoSize = false;
            Cursor = Cursors.Hand;
        }

        public void FitToText(float scale)
        {
            var t = TextRenderer.MeasureText(Text, Font);
            Size = new Size(t.Width + (int)(52 * scale), Math.Max(t.Height, (int)(22 * scale)) + 4);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
            using (var bg = new SolidBrush(Parent != null ? Parent.BackColor : Theme.Back)) g.FillRectangle(bg, ClientRectangle);
            int h = Math.Min(Height - 4, (int)(Font.Height * 1.15f));
            int w = h * 2;
            var pill = new Rectangle(Width - w - 2, (Height - h) / 2, w, h);
            var textRect = new Rectangle(0, 0, pill.Left - 6, Height);
            TextRenderer.DrawText(g, Text, Font, textRect, Theme.Text, TextFormatFlags.Right | TextFormatFlags.VerticalCenter);
            Color on = Color.FromArgb(70, 130, 220);
            Color off = Theme.Dark ? Color.FromArgb(85, 85, 92) : Color.FromArgb(170, 170, 175);
            using (var p = new System.Drawing.Drawing2D.GraphicsPath())
            {
                p.AddArc(pill.Left, pill.Top, h, h, 90, 180);
                p.AddArc(pill.Right - h, pill.Top, h, h, 270, 180);
                p.CloseFigure();
                using (var b = new SolidBrush(Checked ? on : off)) g.FillPath(b, p);
            }
            int k = h - 6;
            int kx = Checked ? pill.Right - k - 3 : pill.Left + 3;
            using (var b = new SolidBrush(Color.White)) g.FillEllipse(b, kx, pill.Top + 3, k, k);
            if (Focused && ShowFocusCues) ControlPaint.DrawFocusRectangle(g, textRect);
        }
    }

    static class Theme
    {
        public static bool Dark = true;

        public static Color Back, Panel, Text, SubtleText, Input, ButtonBack, ButtonBorder, GridLine,
            HeaderBack, GroupBack, ConflictBack, CaptureBack, Selection, Disabled, BannerBack, Warning;

        const string RegKey = @"Software\I76ControllerSetup";

        public static void Load()
        {
            try
            {
                using (var k = Registry.CurrentUser.OpenSubKey(RegKey))
                {
                    if (k != null) { object v = k.GetValue("Dark"); if (v is int) Dark = (int)v != 0; }
                }
            }
            catch (Exception) { }
            SetColors();
        }

        public static void Save()
        {
            try { using (var k = Registry.CurrentUser.CreateSubKey(RegKey)) k.SetValue("Dark", Dark ? 1 : 0, RegistryValueKind.DWord); }
            catch (Exception) { }
        }

        public static void SetColors()
        {
            if (Dark)
            {
                Back = Color.FromArgb(32, 32, 34);
                Panel = Color.FromArgb(38, 38, 41);
                Text = Color.FromArgb(230, 230, 230);
                SubtleText = Color.FromArgb(170, 170, 175);
                Input = Color.FromArgb(50, 50, 54);
                ButtonBack = Color.FromArgb(58, 58, 63);
                ButtonBorder = Color.FromArgb(90, 90, 98);
                GridLine = Color.FromArgb(60, 60, 66);
                HeaderBack = Color.FromArgb(45, 45, 50);
                GroupBack = Color.FromArgb(48, 56, 72);
                ConflictBack = Color.FromArgb(110, 70, 25);
                CaptureBack = Color.FromArgb(95, 90, 20);
                Selection = Color.FromArgb(45, 75, 120);
                Disabled = Color.FromArgb(44, 44, 47);
                BannerBack = Color.FromArgb(80, 66, 20);
                Warning = Color.FromArgb(255, 140, 100);
            }
            else
            {
                Back = SystemColors.Control;
                Panel = SystemColors.Control;
                Text = SystemColors.ControlText;
                SubtleText = SystemColors.GrayText;
                Input = SystemColors.Window;
                ButtonBack = SystemColors.Control;
                ButtonBorder = SystemColors.ControlDark;
                GridLine = SystemColors.ControlDark;
                HeaderBack = SystemColors.Control;
                GroupBack = Color.FromArgb(225, 230, 240);
                ConflictBack = Color.FromArgb(255, 220, 170);
                CaptureBack = Color.FromArgb(255, 250, 160);
                Selection = Color.FromArgb(200, 220, 255);
                Disabled = Color.FromArgb(240, 240, 240);
                BannerBack = Color.FromArgb(255, 243, 205);
                Warning = Color.FromArgb(170, 40, 0);
            }
        }

        // Colours every control under root. Controls can opt out of a colour by Tag.
        public static void Apply(Control root)
        {
            ApplyOne(root);
            foreach (Control c in root.Controls) Apply(c);
        }

        static void ApplyOne(Control c)
        {
            if (c is Form) { c.BackColor = Back; c.ForeColor = Text; return; }
            if ("banner".Equals(c.Tag)) { c.BackColor = BannerBack; c.ForeColor = Text; return; }
            if ("warning".Equals(c.Tag)) { c.ForeColor = Warning; return; }
            var b = c as Button;
            if (b != null)
            {
                if (Dark)
                {
                    b.FlatStyle = FlatStyle.Flat;
                    b.FlatAppearance.BorderColor = ButtonBorder;
                    b.FlatAppearance.MouseOverBackColor = Color.FromArgb(72, 72, 80);
                    b.FlatAppearance.MouseDownBackColor = Color.FromArgb(85, 85, 95);
                    b.BackColor = ButtonBack;
                    b.ForeColor = Text;
                }
                else
                {
                    b.FlatStyle = FlatStyle.Standard;
                    b.BackColor = SystemColors.Control;
                    b.UseVisualStyleBackColor = true;
                    b.ForeColor = Text;
                }
                return;
            }
            if (c is ToggleSwitch) { c.BackColor = Back; c.ForeColor = Text; c.Invalidate(); return; }
            var cb = c as CheckBox;
            if (cb != null)
            {
                cb.FlatStyle = FlatStyle.Standard;   // the system box stays readable on dark
                cb.ForeColor = Text;
                cb.BackColor = Color.Transparent;
                cb.Invalidate();
                return;
            }
            if (c is TextBox) { c.BackColor = Input; c.ForeColor = Text; ((TextBox)c).BorderStyle = Dark ? BorderStyle.FixedSingle : BorderStyle.Fixed3D; return; }
            var combo = c as ComboBox;
            if (combo != null)
            {
                // A drop-down list ignores BackColor unless it draws its own items.
                combo.FlatStyle = Dark ? FlatStyle.Flat : FlatStyle.Standard;
                combo.BackColor = Input; combo.ForeColor = Text;
                if (combo.DrawMode != DrawMode.OwnerDrawFixed)
                {
                    combo.DrawMode = DrawMode.OwnerDrawFixed;
                    combo.DrawItem += DrawComboItem;
                }
                combo.Invalidate();
                return;
            }
            var g = c as DataGridView;
            if (g != null)
            {
                g.BackgroundColor = Dark ? Back : SystemColors.Window;
                g.GridColor = GridLine;
                g.DefaultCellStyle.BackColor = Dark ? Panel : SystemColors.Window;
                g.DefaultCellStyle.ForeColor = Text;
                g.DefaultCellStyle.SelectionBackColor = Selection;
                g.DefaultCellStyle.SelectionForeColor = Text;
                g.ColumnHeadersDefaultCellStyle.BackColor = HeaderBack;
                g.ColumnHeadersDefaultCellStyle.ForeColor = Text;
                g.ColumnHeadersDefaultCellStyle.SelectionBackColor = HeaderBack;
                g.ColumnHeadersBorderStyle = DataGridViewHeaderBorderStyle.Single;
                if (g.IsHandleCreated) ThemeScrollBars(g);
                else g.HandleCreated += delegate { ThemeScrollBars(g); };
                return;
            }
            c.BackColor = c is Label && c.Parent != null ? Color.Transparent : Back;
            c.ForeColor = Text;
        }

        static void DrawComboItem(object sender, DrawItemEventArgs e)
        {
            var combo = (ComboBox)sender;
            bool sel = (e.State & DrawItemState.Selected) != 0 && (e.State & DrawItemState.ComboBoxEdit) == 0;
            using (var b = new SolidBrush(sel ? Selection : Input)) e.Graphics.FillRectangle(b, e.Bounds);
            if (e.Index >= 0)
                TextRenderer.DrawText(e.Graphics, combo.GetItemText(combo.Items[e.Index]), combo.Font, e.Bounds, Text,
                    TextFormatFlags.Left | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis);
        }

        public static void ApplyMenu(ContextMenuStrip m)
        {
            m.RenderMode = ToolStripRenderMode.Professional;
            m.Renderer = new ToolStripProfessionalRenderer(new MenuColors());
            m.BackColor = Dark ? Input : SystemColors.Menu;
            m.ForeColor = Text;
            foreach (ToolStripItem i in m.Items) i.ForeColor = Text;
        }

        class MenuColors : ProfessionalColorTable
        {
            public override Color MenuItemSelected { get { return Selection; } }
            public override Color MenuItemBorder { get { return Selection; } }
            public override Color ToolStripDropDownBackground { get { return Dark ? Input : SystemColors.Menu; } }
            public override Color ImageMarginGradientBegin { get { return Dark ? Input : SystemColors.Menu; } }
            public override Color ImageMarginGradientMiddle { get { return Dark ? Input : SystemColors.Menu; } }
            public override Color ImageMarginGradientEnd { get { return Dark ? Input : SystemColors.Menu; } }
            public override Color MenuBorder { get { return ButtonBorder; } }
            public override Color CheckBackground { get { return Selection; } }
            public override Color CheckSelectedBackground { get { return Selection; } }
        }

        // Dark title bar (Windows 10 1809+ / 11) and dark scroll bars. Harmless where unsupported.
        [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int value, int size);
        [DllImport("uxtheme.dll", CharSet = CharSet.Unicode)] static extern int SetWindowTheme(IntPtr hwnd, string app, string idList);

        public static void ThemeTitleBar(Form f)
        {
            if (!f.IsHandleCreated) return;
            int on = Dark ? 1 : 0;
            try
            {
                if (DwmSetWindowAttribute(f.Handle, 20, ref on, 4) != 0) DwmSetWindowAttribute(f.Handle, 19, ref on, 4);
            }
            catch (Exception) { }
        }

        static void ThemeScrollBars(Control c)
        {
            try { SetWindowTheme(c.Handle, Dark ? "DarkMode_Explorer" : "Explorer", null); } catch (Exception) { }
        }
    }
}

