"""
Settings Dialog - Application Settings

Provides settings for theme selection, profile directories,
and other application preferences.
"""

import customtkinter as ctk
from typing import Optional, Callable, Dict, Any
from pathlib import Path
from icc_switcher.ui.theme import ThemeManager, ThemeMode


class SettingsDialog(ctk.CTkToplevel):
    """Settings dialog window."""
    
    def __init__(
        self,
        master: ctk.CTkBaseClass,
        theme: ThemeManager,
        on_save: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        """Initialize settings dialog.
        
        Args:
            master: Parent window
            theme: Theme manager instance
            on_save: Callback when settings are saved
        """
        super().__init__(master)
        
        self._theme = theme
        self._on_save = on_save
        self._result = None
        
        self.title("设置")
        self.geometry("450x500")
        self.resizable(False, False)
        
        # Make dialog modal
        self.transient(master)
        self.grab_set()
        
        self._build_ui()
        self._center_window()
    
    def _center_window(self) -> None:
        """Center the dialog on screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"+{x}+{y}")
    
    def _build_ui(self) -> None:
        """Build the settings UI."""
        colors = self._theme.colors
        spacing = self._theme.get_spacing
        
        # Main container
        main_frame = ctk.CTkFrame(self, fg_color=colors["surface"])
        main_frame.pack(fill="both", expand=True, padx=spacing("md"), pady=spacing("md"))
        
        # Header
        header_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        header_frame.pack(fill="x", padx=spacing("lg"), pady=(spacing("lg"), spacing("md")))
        
        title_label = ctk.CTkLabel(
            header_frame,
            text="⚙️ 设置",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=colors["text_primary"],
        )
        title_label.pack(anchor="w")
        
        # Theme section
        theme_frame = self._create_section(main_frame, "外观主题")
        
        self._theme_var = ctk.StringVar(value=self._theme.mode.value)
        
        theme_options = [
            ("浅色模式", "light"),
            ("深色模式", "dark"),
            ("跟随系统", "system"),
        ]
        
        for text, value in theme_options:
            radio = ctk.CTkRadioButton(
                theme_frame,
                text=text,
                variable=self._theme_var,
                value=value,
                font=ctk.CTkFont(family="Segoe UI", size=13),
                text_color=colors["text_primary"],
                fg_color=colors["primary"],
                hover_color=colors["primary_hover"],
                border_color=colors["border"],
            )
            radio.pack(anchor="w", pady=spacing("xs"))
        
        # Profile directories section
        dir_frame = self._create_section(main_frame, "配置文件目录")
        
        self._system_dir_var = ctk.StringVar(value=str(ThemeManager.COLORS["light"]["primary"]))  # Placeholder
        self._user_dir_var = ctk.StringVar(value=str(Path.home() / "AppData" / "Local" / "Microsoft" / "Windows" / "Color"))
        
        # System directory
        sys_label = ctk.CTkLabel(
            dir_frame,
            text="系统目录:",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=colors["text_secondary"],
        )
        sys_label.pack(anchor="w")
        
        sys_entry = ctk.CTkEntry(
            dir_frame,
            textvariable=self._system_dir_var,
            font=ctk.CTkFont(family="Consolas", size=11),
            state="disabled",
            height=32,
        )
        sys_entry.pack(fill="x", pady=(0, spacing("sm")))
        
        # User directory
        user_label = ctk.CTkLabel(
            dir_frame,
            text="用户目录:",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=colors["text_secondary"],
        )
        user_label.pack(anchor="w")
        
        user_entry = ctk.CTkEntry(
            dir_frame,
            textvariable=self._user_dir_var,
            font=ctk.CTkFont(family="Consolas", size=11),
            state="disabled",
            height=32,
        )
        user_entry.pack(fill="x")
        
        # Auto-refresh section
        refresh_frame = self._create_section(main_frame, "自动刷新")
        
        self._auto_refresh_var = ctk.BooleanVar(value=True)
        
        auto_refresh_check = ctk.CTkCheckBox(
            refresh_frame,
            text="启动时自动刷新配置文件列表",
            variable=self._auto_refresh_var,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=colors["text_primary"],
            fg_color=colors["primary"],
            hover_color=colors["primary_hover"],
            border_color=colors["border"],
        )
        auto_refresh_check.pack(anchor="w")
        
        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(fill="x", padx=spacing("lg"), pady=(spacing("lg"), spacing("lg")))
        
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="取消",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            fg_color=colors["surface_alt"],
            hover_color=colors["hover_bg"],
            text_color=colors["text_primary"],
            corner_radius=self._theme.get_radius("md"),
            width=100,
            command=self._on_cancel,
        )
        cancel_btn.pack(side="right", padx=(spacing("sm"), 0))
        
        save_btn = ctk.CTkButton(
            button_frame,
            text="保存",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color=colors["primary"],
            hover_color=colors["primary_hover"],
            text_color=colors["primary_text"],
            corner_radius=self._theme.get_radius("md"),
            width=100,
            command=self._on_save_click,
        )
        save_btn.pack(side="right")
    
    def _create_section(self, parent: ctk.CTkBaseClass, title: str) -> ctk.CTkFrame:
        """Create a settings section.
        
        Args:
            parent: Parent widget
            title: Section title
            
        Returns:
            Section frame
        """
        colors = self._theme.colors
        spacing = self._theme.get_spacing
        
        section = ctk.CTkFrame(parent, fg_color="transparent")
        section.pack(fill="x", padx=spacing("lg"), pady=spacing("md"))
        
        label = ctk.CTkLabel(
            section,
            text=title,
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=colors["text_primary"],
        )
        label.pack(anchor="w", pady=(0, spacing("sm")))
        
        # Separator
        sep = ctk.CTkFrame(section, height=1, fg_color=colors["border"])
        sep.pack(fill="x", pady=(0, spacing("sm")))
        
        content = ctk.CTkFrame(section, fg_color="transparent")
        content.pack(fill="x")
        
        return content
    
    def _on_save_click(self) -> None:
        """Handle save button click."""
        settings = {
            "theme": self._theme_var.get(),
            "auto_refresh": self._auto_refresh_var.get(),
        }
        
        if self._on_save:
            self._on_save(settings)
        
        self.destroy()
    
    def _on_cancel(self) -> None:
        """Handle cancel button click."""
        self.destroy()
