// Every game action, with a plain-English name.
// Action ids are the names nitro.exe uses in input.map (taken from its own table)
// and in gamekey.map.
using System;
using System.Collections.Generic;

namespace I76Pad
{
    enum ActKind
    {
        Analog,  // a stick or trigger axis, written to input.map
        Native,  // a button, written to input.map (works without this app running)
        Sender   // a gamekey.map key: this app presses the key while it runs
    }

    class GameAction
    {
        public string Id;
        public string Label;
        public string Group;
        public ActKind Kind;
        public string[] Linked = new string[0]; // input.map entries that must carry the same binding
        public string Prompt;                    // analog: what to press while binding
        public bool MinusWhenPositive;           // analog: game sign convention for the prompted direction
        public string FixedKey;                  // sender: key to press when gamekey.map has no entry
        public bool Experimental;
        public string HoldPressId, HoldReturnId;  // sender: tap one view on press, go back on release

        public IEnumerable<string> AllIds()
        {
            yield return Id;
            foreach (var l in Linked) yield return l;
        }
    }

    static class Catalog
    {
        public static readonly List<GameAction> All = new List<GameAction>();
        static string group;

        static GameAction Add(string id, string label, ActKind kind)
        {
            var a = new GameAction();
            a.Id = id; a.Label = label; a.Kind = kind; a.Group = group;
            All.Add(a);
            return a;
        }

        static void Analog(string id, string label, string prompt, bool minusWhenPositive, bool experimental)
        {
            var a = Add(id, label, ActKind.Analog);
            a.Prompt = prompt; a.MinusWhenPositive = minusWhenPositive; a.Experimental = experimental;
        }

        static void N(string id, string label, params string[] linked)
        {
            var a = Add(id, label, ActKind.Native);
            a.Linked = linked;
        }

        static void S(string id, string label, string fixedKey)
        {
            var a = Add(id, label, ActKind.Sender);
            a.FixedKey = fixedKey;
        }

        static Catalog()
        {
            group = "Driving";
            // Sign rules match the owner's working file: "- joystick1 Throttle" with RT as gas,
            // "- joystick1 Left/Right" for steering.
            Analog("throttle", "Gas / brake (analog)", "Press GAS now (for triggers: pull the right trigger)", false, false);
            Analog("steer", "Steering (analog)", "Push the stick RIGHT now", true, false);
            N("throttle_up", "Gas (button)");
            N("throttle_down", "Brake / reverse (button)");
            N("steer_left", "Steer left (button)");
            N("steer_right", "Steer right (button)");
            N("shift_up", "Shift gear up");
            N("shift_down", "Shift gear down");
            N("reverse_direction", "Forward / reverse");
            N("e_brake", "Handbrake");
            N("start_engine", "Start / stop engine");
            N("toggle_lights", "Headlights");
            N("honk_horn", "Horn");

            group = "Weapons and specials";
            N("weapon_fire", "Fire selected weapon");
            N("weapon_cycle", "Next weapon");
            N("weapon_link", "Link / unlink weapons");
            N("hardpoint1_fire", "Fire weapon 1");
            N("hardpoint2_fire", "Fire weapon 2");
            N("hardpoint3_fire", "Fire weapon 3");
            N("hardpoint4_fire", "Fire weapon 4");
            N("hardpoint5_fire", "Fire weapon 5");
            N("special1", "Special 1");
            N("special2", "Special 2");
            N("special3", "Special 3");

            group = "Targeting and radar";
            N("frontal_target", "Target car in front");
            N("next_target", "Next target");
            N("prev_target", "Previous target");
            N("target_nearest_enemy", "Target nearest enemy");
            N("reset_target", "Clear target");
            N("radar_range_toggle", "Radar range");
            N("radar_camera_toggle", "Radar / camera toggle");

            group = "Looking around";
            // The game's own Controls screen always writes these trios together.
            N("pilot_glance_up", "Look up", "track_pitch_plus", "overview_z_plus");
            N("pilot_glance_down", "Look down", "track_pitch_minus", "overview_z_minus");
            N("pilot_glance_left", "Look left", "track_yaw_minus", "overview_x_minus");
            N("pilot_glance_right", "Look right", "track_yaw_plus", "overview_x_plus");
            N("pilot_glance_target", "Look at target");
            N("zoom_factor_plus", "Zoom / camera distance +", "track_distance_plus", "overview_zoom_plus");
            N("zoom_factor_minus", "Zoom / camera distance -", "track_distance_minus", "overview_zoom_minus");
            N("zoom_factor_reset", "Zoom reset");
            N("toggle_binoculars", "Binoculars");
            Analog("pilot_yaw_delta", "Look left / right (analog, untested)", "Push the stick RIGHT now", true, true);
            Analog("pilot_pitch", "Look up / down (analog, untested)", "Push the stick UP now", false, true);
            // Chase (third-person) camera: nitro.exe rate actions, range -10..10, same game pairing as
            // the Look right / Look up rows (track_yaw_plus, track_pitch_plus). Right-click to reverse.
            Analog("track_yaw_delta", "Turn chase camera left / right (right stick)", "Push the stick RIGHT now", false, true);
            Analog("track_pitch_delta", "Tilt chase camera up / down (right stick)", "Push the stick UP now", false, true);

            group = "Menus (in-game Esc menu)";
            // nitro.exe menu actions. Analog ones take a stick only: the game reads a button bound
            // to an analog action as a bit mask, not a value, so the D-pad can't drive them.
            Analog("menu_item", "Menu up / down (stick)", "Push the stick DOWN now", false, true);
            Analog("menu_value", "Menu left / right (stick)", "Push the stick RIGHT now", false, true);
            N("menu_enter", "Menu select");
            N("menu_abort", "Menu back");

            group = "Screens and other";
            N("show_map", "Map");
            N("show_notepad", "Notepad (mission notes)");
            N("poetry", "Taurus poetry");
            N("toggle_cmbt_view", "Combat view toggle");
            N("show_player_scores", "Player scores (multiplayer)");
            N("show_team_scores", "Team scores (multiplayer)");
            N("show_game_info", "Game info (multiplayer)");

            group = "Camera views and keys (this app must be running)";
            S("PRESET_VIEW_1", "Camera view F1", "F1");
            S("PRESET_VIEW_2", "Camera view F2", "F2");
            S("PRESET_VIEW_3", "Camera view F3", "F3");
            S("PRESET_VIEW_12", "Camera view F4", "F4");
            S("PRESET_VIEW_11", "Camera view F5", "F5");
            S("PRESET_VIEW_4", "Camera view F6", "F6");
            S("PRESET_VIEW_6", "Camera view F7", "F7");
            S("PRESET_VIEW_7", "Camera view F8", "F8");
            S("PRESET_VIEW_8", "Camera view F9", "F9");
            S("PRESET_VIEW_10", "Camera view F10", "F10");
            S("PRESET_VIEW_5", "Camera view F11", "F11");
            S("TOGGLE_REARVIEW", "Rear view", "`");
            var hold = Add("LOOK_BACK_HOLD", "Look back while held (F3, back on release)", ActKind.Sender);
            hold.HoldPressId = "PRESET_VIEW_3"; hold.HoldReturnId = "PRESET_VIEW_2";
            S("TOGGLE_GOSTPIT_DETAIL", "Cockpit detail", "]");
            S("TOGGLE_2DGPIT_EXT", "2D cockpit toggle", "[");
            S("TOGGLE_VIDEOMODE", "Video mode (F12)", "F12");
            S("PAUSE_GAME", "Pause", "PAUSE");
            S("SAVE_SCREEN", "Screenshot", "Control+P");
            S("KEY_ESCAPE", "Esc key (game menu)", "Escape");
        }

        public static GameAction Find(string id)
        {
            foreach (var a in All)
                foreach (var x in a.AllIds())
                    if (string.Equals(x, id, StringComparison.OrdinalIgnoreCase)) return a;
            return null;
        }

        // Analog action ids in nitro.exe's table (type 0). Used to count the
        // game's 100 discrete-entry limit correctly.
        public static readonly HashSet<string> AnalogIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "throttle", "steer", "menu_item", "menu_value", "pilot_yaw_delta", "pilot_pitch", "pilot_roll",
            "track_distance", "track_pitch_delta", "track_yaw_delta", "zoom_factor",
            "overview_z_delta", "overview_x_delta", "overview_zoom_delta"
        };
    }
}


