"""
Theme Manager - Application Theme Configuration

Provides consistent theming across the application with
support for light and dark modes.
"""

import customtkinter as ctk
from typing import Dict, Any, Optional
from enum import Enum


class ThemeMode(Enum):
    """Available theme modes."""
    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"


class ThemeManager:
    """Manages application theme and styling."""
    
    # Color palettes
    COLORS = {
        "light": {
            "primary": "#2563EB",        # Blue
            "primary_hover": "#1D4ED8",  # Darker blue
            "primary_text": "#FFFFFF",   # White text on primary
            "secondary": "#7C3AED",      # Purple
            "secondary_hover": "#6D28D9",
            "success": "#10B981",        # Green
            "success_hover": "#059669",
            "success_bg": "#D1FAE5",     # Light green background
            "warning": "#F59E0B",        # Amber
            "warning_hover": "#D97706",
            "warning_bg": "#FEF3C7",     # Light amber background
            "danger": "#EF4444",         # Red
            "danger_hover": "#DC2626",
            "secondary_bg": "#EDE9FE",   # Light purple background
            "background": "#F8FAFC",     # Very light gray
            "surface": "#FFFFFF",        # White
            "surface_alt": "#F1F5F9",   # Light gray
            "border": "#E2E8F0",        # Light border
            "text_primary": "#0F172A",   # Almost black
            "text_secondary": "#64748B", # Gray
            "text_muted": "#94A3B8",     # Light gray text
            "active_indicator": "#2563EB",
            "hover_bg": "#F1F5F9",
            "selected_bg": "#EFF6FF",
            "selected_border": "#2563EB",
        },
        "dark": {
            "primary": "#3B82F6",        # Blue
            "primary_hover": "#2563EB",  # Lighter blue
            "primary_text": "#FFFFFF",
            "secondary": "#8B5CF6",      # Purple
            "secondary_hover": "#7C3AED",
            "success": "#34D399",        # Green
            "success_hover": "#10B981",
            "success_bg": "#064E3B",     # Dark green background
            "warning": "#FBBF24",        # Amber
            "warning_hover": "#F59E0B",
            "warning_bg": "#78350F",     # Dark amber background
            "danger": "#F87171",         # Red
            "danger_hover": "#EF4444",
            "secondary_bg": "#4C1D95",   # Dark purple background
            "background": "#0F172A",     # Very dark blue
            "surface": "#1E293B",        # Dark blue
            "surface_alt": "#334155",   # Medium dark
            "border": "#475569",        # Dark border
            "text_primary": "#F8FAFC",   # Almost white
            "text_secondary": "#94A3B8", # Gray
            "text_muted": "#64748B",     # Dark gray text
            "active_indicator": "#3B82F6",
            "hover_bg": "#334155",
            "selected_bg": "#1E3A5F",
            "selected_border": "#3B82F6",
        },
    }
    
    # Font configurations
    FONTS = {
        "heading": {"family": "Segoe UI", "size": 18, "weight": "bold"},
        "subheading": {"family": "Segoe UI", "size": 14, "weight": "bold"},
        "body": {"family": "Segoe UI", "size": 13, "weight": "normal"},
        "body_bold": {"family": "Segoe UI", "size": 13, "weight": "bold"},
        "small": {"family": "Segoe UI", "size": 11, "weight": "normal"},
        "caption": {"family": "Segoe UI", "size": 10, "weight": "normal"},
        "button": {"family": "Segoe UI", "size": 13, "weight": "bold"},
        "monospace": {"family": "Consolas", "size": 12, "weight": "normal"},
    }
    
    # Spacing constants
    SPACING = {
        "xs": 4,
        "sm": 8,
        "md": 12,
        "lg": 16,
        "xl": 24,
        "xxl": 32,
    }
    
    # Border radius
    RADIUS = {
        "sm": 6,
        "md": 8,
        "lg": 12,
        "xl": 16,
        "full": 9999,
    }
    
    # Shadow configurations
    SHADOWS = {
        "light": {
            "sm": "0 1px 2px 0 rgba(0, 0, 0, 0.05)",
            "md": "0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1)",
            "lg": "0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1)",
        },
        "dark": {
            "sm": "0 1px 2px 0 rgba(0, 0, 0, 0.3)",
            "md": "0 4px 6px -1px rgba(0, 0, 0, 0.4), 0 2px 4px -2px rgba(0, 0, 0, 0.3)",
            "lg": "0 10px 15px -3px rgba(0, 0, 0, 0.4), 0 4px 6px -4px rgba(0, 0, 0, 0.3)",
        },
    }
    
    def __init__(self, initial_mode: ThemeMode = ThemeMode.SYSTEM):
        """Initialize the Theme Manager.
        
        Args:
            initial_mode: Initial theme mode
        """
        self._mode = initial_mode
        self._current_theme = "light"
        self._update_theme()
    
    @property
    def mode(self) -> ThemeMode:
        """Get current theme mode."""
        return self._mode
    
    @property
    def current_theme(self) -> str:
        """Get current resolved theme ('light' or 'dark')."""
        return self._current_theme
    
    @property
    def colors(self) -> Dict[str, str]:
        """Get current theme colors."""
        return self.COLORS[self._current_theme]
    
    def _update_theme(self) -> None:
        """Update the current theme based on mode."""
        if self._mode == ThemeMode.SYSTEM:
            # Detect system theme
            try:
                import darkdetect
                self._current_theme = "dark" if darkdetect.isDark() else "light"
            except ImportError:
                # Fallback to light if darkdetect not available
                self._current_theme = "light"
        else:
            self._current_theme = self._mode.value
        
        # Apply to CustomTkinter
        ctk.set_appearance_mode(self._current_theme)
    
    def set_mode(self, mode: ThemeMode) -> None:
        """Set theme mode.
        
        Args:
            mode: New theme mode
        """
        self._mode = mode
        self._update_theme()
    
    def toggle_theme(self) -> None:
        """Toggle between light and dark themes."""
        if self._current_theme == "light":
            self.set_mode(ThemeMode.DARK)
        else:
            self.set_mode(ThemeMode.LIGHT)
    
    def get_color(self, color_name: str) -> str:
        """Get a specific color value.
        
        Args:
            color_name: Name of the color
            
        Returns:
            Color hex string
        """
        return self.colors.get(color_name, "#000000")
    
    def get_font(self, font_name: str) -> Dict[str, Any]:
        """Get font configuration.
        
        Args:
            font_name: Name of the font style
            
        Returns:
            Font configuration dictionary
        """
        return self.FONTS.get(font_name, self.FONTS["body"])
    
    def get_spacing(self, size: str) -> int:
        """Get spacing value.
        
        Args:
            size: Size name (xs, sm, md, lg, xl, xxl)
            
        Returns:
            Spacing value in pixels
        """
        return self.SPACING.get(size, 12)
    
    def get_radius(self, size: str) -> int:
        """Get border radius value.
        
        Args:
            size: Size name
            
        Returns:
            Border radius value
        """
        return self.RADIUS.get(size, 8)
    
    def apply_to_widget(self, widget: ctk.CTkBaseClass, style: str = "default") -> None:
        """Apply theme styling to a widget.
        
        Args:
            widget: Widget to style
            style: Style preset name
        """
        # This is a placeholder for applying consistent styling
        pass
    
    def create_button_style(self, variant: str = "primary") -> Dict[str, Any]:
        """Create button styling configuration.
        
        Args:
            variant: Button variant (primary, secondary, success, danger, ghost)
            
        Returns:
            Button configuration dictionary
        """
        colors = self.colors
        
        styles = {
            "primary": {
                "fg_color": colors["primary"],
                "hover_color": colors["primary_hover"],
                "text_color": colors["primary_text"],
                "corner_radius": self.RADIUS["md"],
            },
            "secondary": {
                "fg_color": colors["secondary"],
                "hover_color": colors["secondary_hover"],
                "text_color": colors["primary_text"],
                "corner_radius": self.RADIUS["md"],
            },
            "success": {
                "fg_color": colors["success"],
                "hover_color": colors["success_hover"],
                "text_color": colors["primary_text"],
                "corner_radius": self.RADIUS["md"],
            },
            "danger": {
                "fg_color": colors["danger"],
                "hover_color": colors["danger_hover"],
                "text_color": colors["primary_text"],
                "corner_radius": self.RADIUS["md"],
            },
            "ghost": {
                "fg_color": "transparent",
                "hover_color": colors["hover_bg"],
                "text_color": colors["text_primary"],
                "corner_radius": self.RADIUS["md"],
                "border_width": 1,
                "border_color": colors["border"],
            },
        }
        
        return styles.get(variant, styles["primary"])
