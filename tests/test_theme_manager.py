"""
Unit Tests for ThemeManager

Tests theme management, color palettes, spacing, font configs,
and theme toggling behavior.
"""

import pytest
from unittest.mock import patch, MagicMock

import sys
from pathlib import Path as P
sys.path.insert(0, str(P(__file__).parent.parent))

from icc_switcher.ui.theme import ThemeManager, ThemeMode


# ──────────────────────────────────────────────
# Test: ThemeMode Enum
# ──────────────────────────────────────────────

class TestThemeModeEnum:
    """Test ThemeMode enum values."""

    def test_light_value(self):
        assert ThemeMode.LIGHT.value == "light"

    def test_dark_value(self):
        assert ThemeMode.DARK.value == "dark"

    def test_system_value(self):
        assert ThemeMode.SYSTEM.value == "system"

    def test_enum_member_count(self):
        assert len(ThemeMode) == 3


# ──────────────────────────────────────────────
# Test: Theme Manager Initialization
# ──────────────────────────────────────────────

class TestThemeManagerInit:
    """Test ThemeManager initialization."""

    def test_default_init_uses_system_mode(self):
        """Default initialization uses SYSTEM mode."""
        manager = ThemeManager()
        assert manager.mode == ThemeMode.SYSTEM

    def test_init_with_light_mode(self):
        """Can initialize with LIGHT mode."""
        manager = ThemeManager(ThemeMode.LIGHT)
        assert manager.mode == ThemeMode.LIGHT
        assert manager.current_theme == "light"

    def test_init_with_dark_mode(self):
        """Can initialize with DARK mode."""
        manager = ThemeManager(ThemeMode.DARK)
        assert manager.mode == ThemeMode.DARK
        assert manager.current_theme == "dark"

    def test_system_mode_fallback_to_light(self):
        """System mode falls back to light when darkdetect unavailable."""
        with patch.dict('sys.modules', {'darkdetect': None}):
            manager = ThemeManager(ThemeMode.SYSTEM)
            assert manager.current_theme == "light"


# ──────────────────────────────────────────────
# Test: Color Palettes
# ──────────────────────────────────────────────

class TestColorPalettes:
    """Test color palette completeness and consistency."""

    def test_light_palette_has_all_keys(self):
        """Light palette contains all required color keys."""
        manager = ThemeManager(ThemeMode.LIGHT)
        colors = manager.colors
        required = [
            "primary", "primary_hover", "primary_text",
            "secondary", "success", "warning", "danger",
            "background", "surface", "surface_alt", "border",
            "text_primary", "text_secondary", "text_muted",
            "active_indicator", "hover_bg", "selected_bg", "selected_border",
        ]
        for key in required:
            assert key in colors, f"Missing color key: {key}"

    def test_dark_palette_has_all_keys(self):
        """Dark palette contains all required color keys."""
        manager = ThemeManager(ThemeMode.DARK)
        colors = manager.colors
        required = [
            "primary", "primary_hover", "primary_text",
            "secondary", "success", "warning", "danger",
            "background", "surface", "surface_alt", "border",
            "text_primary", "text_secondary", "text_muted",
            "active_indicator", "hover_bg", "selected_bg", "selected_border",
        ]
        for key in required:
            assert key in colors, f"Missing color key: {key}"

    def test_both_palettes_same_keys(self):
        """Light and dark palettes have the same set of keys."""
        light_keys = set(ThemeManager.COLORS["light"].keys())
        dark_keys = set(ThemeManager.COLORS["dark"].keys())
        assert light_keys == dark_keys

    def test_colors_are_valid_hex(self):
        """All color values are valid hex strings."""
        import re
        hex_pattern = re.compile(r'^#[0-9A-Fa-f]{6}$')
        for theme_name, palette in ThemeManager.COLORS.items():
            for key, value in palette.items():
                assert hex_pattern.match(value), f"Invalid hex color {value} for {theme_name}/{key}"

    def test_light_and_dark_backgrounds_differ(self):
        """Light and dark themes have different backgrounds."""
        light_bg = ThemeManager.COLORS["light"]["background"]
        dark_bg = ThemeManager.COLORS["dark"]["background"]
        assert light_bg != dark_bg

    def test_get_color_returns_valid_color(self):
        """get_color returns correct value."""
        manager = ThemeManager(ThemeMode.LIGHT)
        primary = manager.get_color("primary")
        assert primary.startswith("#")

    def test_get_color_returns_default_for_unknown(self):
        """get_color returns default for unknown key."""
        manager = ThemeManager(ThemeMode.LIGHT)
        color = manager.get_color("nonexistent_color")
        assert color == "#000000"


# ──────────────────────────────────────────────
# Test: Theme Toggling
# ──────────────────────────────────────────────

class TestThemeToggling:
    """Test theme mode toggling."""

    def test_toggle_from_light_to_dark(self):
        """Toggling from light switches to dark."""
        manager = ThemeManager(ThemeMode.LIGHT)
        manager.toggle_theme()
        assert manager.mode == ThemeMode.DARK
        assert manager.current_theme == "dark"

    def test_toggle_from_dark_to_light(self):
        """Toggling from dark switches to light."""
        manager = ThemeManager(ThemeMode.DARK)
        manager.toggle_theme()
        assert manager.mode == ThemeMode.LIGHT
        assert manager.current_theme == "light"

    def test_double_toggle_returns_to_original(self):
        """Double toggle returns to original theme."""
        manager = ThemeManager(ThemeMode.LIGHT)
        manager.toggle_theme()
        manager.toggle_theme()
        assert manager.current_theme == "light"

    def test_set_mode_updates_theme(self):
        """set_mode correctly updates the theme."""
        manager = ThemeManager(ThemeMode.LIGHT)
        manager.set_mode(ThemeMode.DARK)
        assert manager.mode == ThemeMode.DARK
        assert manager.current_theme == "dark"

    def test_set_mode_updates_colors(self):
        """set_mode changes the color palette."""
        manager = ThemeManager(ThemeMode.LIGHT)
        light_bg = manager.get_color("background")
        manager.set_mode(ThemeMode.DARK)
        dark_bg = manager.get_color("background")
        assert light_bg != dark_bg


# ──────────────────────────────────────────────
# Test: Font Configuration
# ──────────────────────────────────────────────

class TestFontConfiguration:
    """Test font configuration retrieval."""

    def test_get_heading_font(self):
        """Heading font has correct properties."""
        manager = ThemeManager()
        font = manager.get_font("heading")
        assert font["family"] == "Segoe UI"
        assert font["weight"] == "bold"
        assert font["size"] == 18

    def test_get_body_font(self):
        """Body font has correct properties."""
        manager = ThemeManager()
        font = manager.get_font("body")
        assert font["family"] == "Segoe UI"
        assert font["weight"] == "normal"
        assert font["size"] == 13

    def test_get_monospace_font(self):
        """Monospace font uses Consolas."""
        manager = ThemeManager()
        font = manager.get_font("monospace")
        assert font["family"] == "Consolas"

    def test_get_unknown_font_falls_back_to_body(self):
        """Unknown font name falls back to body font."""
        manager = ThemeManager()
        font = manager.get_font("nonexistent")
        assert font == manager.get_font("body")

    def test_all_fonts_have_required_keys(self):
        """All font configs have family, size, weight keys."""
        manager = ThemeManager()
        for name, font_config in ThemeManager.FONTS.items():
            assert "family" in font_config, f"Font {name} missing 'family'"
            assert "size" in font_config, f"Font {name} missing 'size'"
            assert "weight" in font_config, f"Font {name} missing 'weight'"


# ──────────────────────────────────────────────
# Test: Spacing
# ──────────────────────────────────────────────

class TestSpacing:
    """Test spacing value retrieval."""

    @pytest.mark.parametrize("size,expected", [
        ("xs", 4),
        ("sm", 8),
        ("md", 12),
        ("lg", 16),
        ("xl", 24),
        ("xxl", 32),
    ])
    def test_spacing_values(self, size, expected):
        """Spacing values match expected pixel values."""
        manager = ThemeManager()
        assert manager.get_spacing(size) == expected

    def test_unknown_spacing_returns_default(self):
        """Unknown spacing returns default value 12."""
        manager = ThemeManager()
        assert manager.get_spacing("nonexistent") == 12

    def test_spacing_is_numeric(self):
        """All spacing values are numeric."""
        manager = ThemeManager()
        for size in ThemeManager.SPACING:
            assert isinstance(manager.get_spacing(size), int)


# ──────────────────────────────────────────────
# Test: Border Radius
# ──────────────────────────────────────────────

class TestBorderRadius:
    """Test border radius value retrieval."""

    @pytest.mark.parametrize("size,expected", [
        ("sm", 6),
        ("md", 8),
        ("lg", 12),
        ("xl", 16),
        ("full", 9999),
    ])
    def test_radius_values(self, size, expected):
        """Radius values match expected pixel values."""
        manager = ThemeManager()
        assert manager.get_radius(size) == expected

    def test_unknown_radius_returns_default(self):
        """Unknown radius returns default value 8."""
        manager = ThemeManager()
        assert manager.get_radius("nonexistent") == 8


# ──────────────────────────────────────────────
# Test: Button Styles
# ──────────────────────────────────────────────

class TestButtonStyles:
    """Test button style generation."""

    def test_primary_button_style(self):
        """Primary button style has correct properties."""
        manager = ThemeManager(ThemeMode.LIGHT)
        style = manager.create_button_style("primary")
        assert "fg_color" in style
        assert "hover_color" in style
        assert "text_color" in style
        assert "corner_radius" in style

    def test_all_button_variants(self):
        """All button variants produce valid styles."""
        manager = ThemeManager()
        variants = ["primary", "secondary", "success", "danger", "ghost"]
        for variant in variants:
            style = manager.create_button_style(variant)
            assert "fg_color" in style
            assert "hover_color" in style

    def test_ghost_button_transparent(self):
        """Ghost button has transparent background."""
        manager = ThemeManager()
        style = manager.create_button_style("ghost")
        assert style["fg_color"] == "transparent"
        assert "border_width" in style
        assert "border_color" in style

    def test_unknown_variant_falls_back_to_primary(self):
        """Unknown variant falls back to primary style."""
        manager = ThemeManager()
        unknown_style = manager.create_button_style("nonexistent")
        primary_style = manager.create_button_style("primary")
        assert unknown_style == primary_style

    def test_button_styles_differ_between_themes(self):
        """Button colors differ between light and dark themes."""
        light_mgr = ThemeManager(ThemeMode.LIGHT)
        dark_mgr = ThemeManager(ThemeMode.DARK)
        light_primary = light_mgr.create_button_style("primary")
        dark_primary = dark_mgr.create_button_style("primary")
        assert light_primary["fg_color"] != dark_primary["fg_color"]


# ──────────────────────────────────────────────
# Test: System Theme Detection
# ──────────────────────────────────────────────

class TestSystemThemeDetection:
    """Test system theme detection."""

    def test_system_mode_with_darkdetect_dark(self):
        """System mode detects dark theme via darkdetect."""
        mock_darkdetect = MagicMock()
        mock_darkdetect.isDark.return_value = True

        with patch.dict('sys.modules', {'darkdetect': mock_darkdetect}):
            manager = ThemeManager(ThemeMode.SYSTEM)
            assert manager.current_theme == "dark"

    def test_system_mode_with_darkdetect_light(self):
        """System mode detects light theme via darkdetect."""
        mock_darkdetect = MagicMock()
        mock_darkdetect.isDark.return_value = False

        with patch.dict('sys.modules', {'darkdetect': mock_darkdetect}):
            manager = ThemeManager(ThemeMode.SYSTEM)
            assert manager.current_theme == "light"
