"""Cross-platform checks for DayList's XAML wiring. Run with Python 3."""
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "src" / "DayList.App"
NS = "{http://schemas.microsoft.com/winfx/2006/xaml/presentation}"
X = "{http://schemas.microsoft.com/winfx/2006/xaml}"


class UiContracts(unittest.TestCase):
    def test_xaml_event_handlers_exist(self):
        for path in APP.glob("*.xaml"):
            root = ET.parse(path).getroot()
            code = path.with_suffix(".xaml.cs").read_text()
            for element in root.iter():
                for event in ("Click", "KeyDown", "SelectionChanged", "TextChanged", "Checked", "Unchecked"):
                    handler = element.get(event)
                    if handler:
                        with self.subTest(file=path.name, event=event, handler=handler):
                            self.assertRegex(code, rf"\b{re.escape(handler)}\s*\(")

    def test_activity_ranges_match_heatmap(self):
        page = ET.parse(APP / "MainPage.xaml")
        items = page.findall(f".//{NS}SelectorBarItem")
        panel = (APP / "HeatmapPanel.cs").read_text()
        ranges = re.findall(r"public const int Weeks\w+ = (\d+);", panel)
        self.assertCountEqual([item.get("Tag") for item in items], ranges)
        self.assertEqual([item.get("Tag") for item in items if item.get("IsSelected") == "True"], ["53"])

    def test_motion_overlays_do_not_capture_input_or_mask_the_idle_ui(self):
        resources = ET.parse(APP / "App.xaml")
        style = resources.find(f".//{NS}Style[@{X}Key='CompletionSweepStyle']")
        self.assertIsNotNone(style)
        defaults = {setter.get("Property"): setter.get("Value") for setter in style}
        page = ET.parse(APP / "MainPage.xaml")
        for attr, value in (("Tag", "completionSweep"), (X + "Name", "FocusSweep")):
            band = page.find(f".//{NS}Border[@{attr}='{value}']")
            self.assertIsNotNone(band)
            self.assertEqual(band.get("Style"), "{StaticResource CompletionSweepStyle}")
            self.assertEqual(band.get("IsHitTestVisible", defaults["IsHitTestVisible"]), "False")
            self.assertEqual(band.get("Opacity", defaults["Opacity"]), "0")

    def test_settings_switches_round_trip(self):
        root = ET.parse(APP / "SettingsWindow.xaml")
        code = (APP / "SettingsWindow.xaml.cs").read_text()
        switches = root.findall(f".//{NS}ToggleSwitch")
        self.assertGreater(len(switches), 0)
        for switch in switches:
            name = switch.get(X + "Name")
            with self.subTest(switch=name):
                value = re.search(rf"\b{name}\.IsOn = settings\.(\w+);", code)
                self.assertIsNotNone(value)
                self.assertRegex(code, rf"\b{value[1]} = {name}\.IsOn\b")


if __name__ == "__main__":
    unittest.main()
