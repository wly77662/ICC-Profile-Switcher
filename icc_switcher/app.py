"""
ICC Profile Switcher - Main Application

This module contains the main application class that orchestrates
the ICC profile switching functionality.
"""

import customtkinter as ctk
from typing import Optional, Dict, Any
from pathlib import Path
import logging
import threading
from tkinter import filedialog, messagebox

from icc_switcher.icc_manager import ICCManager, ICCProfile
from icc_switcher.ui.theme import ThemeManager, ThemeMode
from icc_switcher.ui.profile_list import ProfileListFrame
from icc_switcher.ui.settings_dialog import SettingsDialog


logger = logging.getLogger(__name__)


class ICCSwitcherApp(ctk.CTk):
    """Main ICC Profile Switcher Application."""
    
    # Application constants
    APP_TITLE = "ICC 配置文件切换器"
    APP_VERSION = "1.0.0"
    WINDOW_MIN_WIDTH = 800
    WINDOW_MIN_HEIGHT = 600
    
    def __init__(self):
        """Initialize the application."""
        super().__init__()
        
        # Initialize managers
        self._theme = ThemeManager(ThemeMode.SYSTEM)
        self._icc_manager = ICCManager()
        self._selected_profile: Optional[ICCProfile] = None
        
        # Configure window
        self.title(self.APP_TITLE)
        self.geometry(f"{self.WINDOW_MIN_WIDTH}x{self.WINDOW_MIN_HEIGHT}")
        self.minsize(self.WINDOW_MIN_WIDTH, self.WINDOW_MIN_HEIGHT)
        
        # Set appearance
        ctk.set_default_color_theme("blue")
        
        # Build UI
        self._build_ui()
        
        # Load profiles
        self._load_profiles()
        
        logger.info("Application initialized")
    
    def _build_ui(self) -> None:
        """Build the main application UI."""
        colors = self._theme.colors
        spacing = self._theme.get_spacing
        
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header
        self._build_header()
        
        # Main content area
        self._build_main_content()
        
        # Status bar
        self._build_status_bar()
    
    def _build_header(self) -> None:
        """Build the application header."""
        colors = self._theme.colors
        spacing = self._theme.get_spacing
        
        header = ctk.CTkFrame(self, fg_color=colors["surface"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)
        
        # App icon and title
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=spacing("lg"), pady=spacing("md"), sticky="w")
        
        icon_label = ctk.CTkLabel(
            title_frame,
            text="🎨",
            font=ctk.CTkFont(size=28),
        )
        icon_label.pack(side="left", padx=(0, spacing("sm")))
        
        title_text = ctk.CTkLabel(
            title_frame,
            text=self.APP_TITLE,
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=colors["text_primary"],
        )
        title_text.pack(side="left")
        
        version_label = ctk.CTkLabel(
            title_frame,
            text=f"v{self.APP_VERSION}",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=colors["text_muted"],
        )
        version_label.pack(side="left", padx=(spacing("sm"), 0))
        
        # Action buttons
        actions_frame = ctk.CTkFrame(header, fg_color="transparent")
        actions_frame.grid(row=0, column=1, padx=spacing("lg"), pady=spacing("md"), sticky="e")
        
        # Refresh button
        self._refresh_btn = ctk.CTkButton(
            actions_frame,
            text="🔄 刷新",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color=colors["surface_alt"],
            hover_color=colors["hover_bg"],
            text_color=colors["text_primary"],
            corner_radius=self._theme.get_radius("md"),
            width=80,
            height=32,
            command=self._on_refresh,
        )
        self._refresh_btn.pack(side="left", padx=(0, spacing("sm")))
        
        # Add profile button
        self._add_btn = ctk.CTkButton(
            actions_frame,
            text="➕ 添加",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color=colors["surface_alt"],
            hover_color=colors["hover_bg"],
            text_color=colors["text_primary"],
            corner_radius=self._theme.get_radius("md"),
            width=80,
            height=32,
            command=self._on_add_profile,
        )
        self._add_btn.pack(side="left", padx=(0, spacing("sm")))
        
        # Settings button
        self._settings_btn = ctk.CTkButton(
            actions_frame,
            text="⚙️ 设置",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color=colors["surface_alt"],
            hover_color=colors["hover_bg"],
            text_color=colors["text_primary"],
            corner_radius=self._theme.get_radius("md"),
            width=80,
            height=32,
            command=self._on_settings,
        )
        self._settings_btn.pack(side="left", padx=(0, spacing("sm")))
        
        # Theme toggle button
        self._theme_btn = ctk.CTkButton(
            actions_frame,
            text="🌙" if self._theme.current_theme == "light" else "☀️",
            font=ctk.CTkFont(size=16),
            fg_color=colors["surface_alt"],
            hover_color=colors["hover_bg"],
            text_color=colors["text_primary"],
            corner_radius=self._theme.get_radius("md"),
            width=40,
            height=32,
            command=self._toggle_theme,
        )
        self._theme_btn.pack(side="left")
    
    def _build_main_content(self) -> None:
        """Build the main content area."""
        colors = self._theme.colors
        spacing = self._theme.get_spacing
        
        # Main container
        main_container = ctk.CTkFrame(self, fg_color=colors["background"])
        main_container.grid(row=1, column=0, sticky="nsew", padx=spacing("md"), pady=spacing("md"))
        main_container.grid_columnconfigure(0, weight=1)
        main_container.grid_rowconfigure(1, weight=1)
        
        # Current profile section
        self._build_current_profile_section(main_container)
        
        # Profile list
        self._profile_list = ProfileListFrame(
            main_container,
            theme=self._theme,
            on_profile_select=self._on_profile_select,
        )
        self._profile_list.grid(row=1, column=0, sticky="nsew", pady=(spacing("md"), 0))
        
        # Apply button
        self._build_apply_section(main_container)
    
    def _build_current_profile_section(self, parent: ctk.CTkBaseClass) -> None:
        """Build the current profile display section."""
        colors = self._theme.colors
        spacing = self._theme.get_spacing
        
        current_frame = ctk.CTkFrame(
            parent,
            fg_color=colors["surface"],
            corner_radius=self._theme.get_radius("lg"),
            border_width=1,
            border_color=colors["border"],
        )
        current_frame.grid(row=0, column=0, sticky="ew")
        current_frame.grid_columnconfigure(1, weight=1)
        
        # Active indicator
        indicator = ctk.CTkLabel(
            current_frame,
            text="●",
            text_color=colors["success"],
            font=ctk.CTkFont(size=16),
            width=30,
        )
        indicator.grid(row=0, column=0, rowspan=2, padx=(spacing("lg"), 0), pady=spacing("md"))
        
        # Current profile info
        info_frame = ctk.CTkFrame(current_frame, fg_color="transparent")
        info_frame.grid(row=0, column=1, rowspan=2, padx=spacing("md"), pady=spacing("md"), sticky="w")
        
        current_label = ctk.CTkLabel(
            info_frame,
            text="当前配置文件",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=colors["text_muted"],
            anchor="w",
        )
        current_label.pack(anchor="w")
        
        self._current_profile_label = ctk.CTkLabel(
            info_frame,
            text="加载中...",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=colors["text_primary"],
            anchor="w",
        )
        self._current_profile_label.pack(anchor="w")
        
        self._current_profile_file = ctk.CTkLabel(
            info_frame,
            text="",
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=colors["text_secondary"],
            anchor="w",
        )
        self._current_profile_file.pack(anchor="w")
    
    def _build_apply_section(self, parent: ctk.CTkBaseClass) -> None:
        """Build the apply button section."""
        colors = self._theme.colors
        spacing = self._theme.get_spacing
        
        apply_frame = ctk.CTkFrame(parent, fg_color="transparent")
        apply_frame.grid(row=2, column=0, sticky="ew", pady=(spacing("md"), 0))
        apply_frame.grid_columnconfigure(0, weight=1)
        
        # Selection info
        self._selection_info = ctk.CTkLabel(
            apply_frame,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=colors["text_secondary"],
        )
        self._selection_info.grid(row=0, column=0, sticky="w", padx=spacing("sm"))
        
        # Apply button
        self._apply_btn = ctk.CTkButton(
            apply_frame,
            text="应用配置文件",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            fg_color=colors["primary"],
            hover_color=colors["primary_hover"],
            text_color=colors["primary_text"],
            corner_radius=self._theme.get_radius("md"),
            height=40,
            state="disabled",
            command=self._on_apply,
        )
        self._apply_btn.grid(row=0, column=1, padx=spacing("sm"))
        
        # Export button
        self._export_btn = ctk.CTkButton(
            apply_frame,
            text="导出列表",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color=colors["surface_alt"],
            hover_color=colors["hover_bg"],
            text_color=colors["text_primary"],
            corner_radius=self._theme.get_radius("md"),
            height=40,
            width=100,
            command=self._on_export,
        )
        self._export_btn.grid(row=0, column=2, padx=spacing("sm"))
    
    def _build_status_bar(self) -> None:
        """Build the status bar."""
        colors = self._theme.colors
        spacing = self._theme.get_spacing
        
        status_frame = ctk.CTkFrame(self, fg_color=colors["surface"], corner_radius=0, height=30)
        status_frame.grid(row=2, column=0, sticky="ew")
        status_frame.grid_columnconfigure(0, weight=1)
        
        self._status_label = ctk.CTkLabel(
            status_frame,
            text="就绪",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=colors["text_muted"],
            anchor="w",
        )
        self._status_label.grid(row=0, column=0, padx=spacing("lg"), pady=spacing("xs"))
        
        # Profile count
        self._profile_count_label = ctk.CTkLabel(
            status_frame,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=colors["text_muted"],
            anchor="e",
        )
        self._profile_count_label.grid(row=0, column=1, padx=spacing("lg"), pady=spacing("xs"))
    
    def _load_profiles(self) -> None:
        """Load ICC profiles from the system."""
        self._status_label.configure(text="正在扫描ICC配置文件...")
        self.update_idletasks()
        
        # Refresh in background
        def load():
            self._icc_manager.refresh()
            self.after(0, self._update_profile_list)
        
        thread = threading.Thread(target=load, daemon=True)
        thread.start()
    
    def _update_profile_list(self) -> None:
        """Update the profile list UI."""
        profiles = self._icc_manager.profiles
        active = self._icc_manager.active_profile
        
        self._profile_list.update_profiles(profiles, active)
        
        # Update current profile display
        if active:
            self._current_profile_label.configure(text=active.display_name)
            self._current_profile_file.configure(text=active.name)
        else:
            self._current_profile_label.configure(text="未检测到活动配置")
            self._current_profile_file.configure(text="")
        
        # Update status
        self._profile_count_label.configure(text=f"共 {len(profiles)} 个配置文件")
        self._status_label.configure(text="就绪")
        
        # Clear selection
        self._selected_profile = None
        self._apply_btn.configure(state="disabled")
        self._selection_info.configure(text="")
    
    def _on_profile_select(self, profile: ICCProfile) -> None:
        """Handle profile selection.
        
        Args:
            profile: Selected ICC profile
        """
        self._selected_profile = profile
        
        if profile.is_active:
            self._apply_btn.configure(state="disabled")
            self._selection_info.configure(text="该配置文件已在使用中")
        else:
            self._apply_btn.configure(state="normal")
            self._selection_info.configure(text=f"已选择: {profile.display_name}")
    
    def _on_apply(self) -> None:
        """Apply the selected ICC profile."""
        if not self._selected_profile:
            return
        
        # Confirm if switching
        if messagebox.askyesno(
            "确认切换",
            f"确定要切换到配置文件 {self._selected_profile.display_name} 吗？",
            icon="question",
        ):
            self._status_label.configure(text="正在应用配置文件...")
            self._apply_btn.configure(state="disabled")
            self.update_idletasks()
            
            # Apply in background
            def apply():
                success, message = self._icc_manager.set_active_profile(self._selected_profile)
                self.after(0, lambda: self._on_apply_complete(success, message))
            
            thread = threading.Thread(target=apply, daemon=True)
            thread.start()
    
    def _on_apply_complete(self, success: bool, message: str) -> None:
        """Handle apply completion.
        
        Args:
            success: Whether operation succeeded
            message: Result message
        """
        if success:
            messagebox.showinfo("成功", message)
            self._update_profile_list()
        else:
            messagebox.showerror("错误", message)
            self._apply_btn.configure(state="normal")
        
        self._status_label.configure(text="就绪")
    
    def _on_refresh(self) -> None:
        """Refresh the profile list."""
        self._load_profiles()
    
    def _on_add_profile(self) -> None:
        """Add a new ICC profile."""
        file_path = filedialog.askopenfilename(
            title="选择ICC配置文件",
            filetypes=[
                ("ICC配置文件", "*.icc *.icm"),
                ("所有文件", "*.*"),
            ],
        )
        
        if file_path:
            source = Path(file_path)
            success, message = self._icc_manager.add_profile(source)
            
            if success:
                messagebox.showinfo("成功", message)
                self._update_profile_list()
            else:
                messagebox.showerror("错误", message)
    
    def _on_settings(self) -> None:
        """Open settings dialog."""
        def on_save(settings: Dict[str, Any]):
            theme_mode = ThemeMode(settings.get("theme", "system"))
            self._theme.set_mode(theme_mode)
            self._update_theme_button()
            messagebox.showinfo("设置", "设置已保存")
        
        SettingsDialog(self, self._theme, on_save)
    
    def _toggle_theme(self) -> None:
        """Toggle between light and dark theme."""
        self._theme.toggle_theme()
        self._update_theme_button()
    
    def _update_theme_button(self) -> None:
        """Update theme toggle button icon."""
        if self._theme.current_theme == "light":
            self._theme_btn.configure(text="🌙")
        else:
            self._theme_btn.configure(text="☀️")
    
    def _on_export(self) -> None:
        """Export profile list to file."""
        file_path = filedialog.asksaveasfilename(
            title="导出配置文件列表",
            defaultextension=".txt",
            filetypes=[
                ("文本文件", "*.txt"),
                ("所有文件", "*.*"),
            ],
        )
        
        if file_path:
            success, message = self._icc_manager.export_profile_list(Path(file_path))
            
            if success:
                messagebox.showinfo("成功", message)
            else:
                messagebox.showerror("错误", message)
