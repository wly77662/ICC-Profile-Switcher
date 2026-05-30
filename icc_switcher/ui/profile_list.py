"""
Profile List Frame - ICC Profile List Widget

Displays the list of available ICC profiles with selection
and management capabilities.
"""

import customtkinter as ctk
from typing import Optional, Callable, List
from icc_switcher.icc_manager import ICCProfile
from icc_switcher.ui.theme import ThemeManager


class ProfileCard(ctk.CTkFrame):
    """Individual profile card widget."""
    
    def __init__(
        self,
        master: ctk.CTkBaseClass,
        profile: ICCProfile,
        theme: ThemeManager,
        on_select: Optional[Callable[[ICCProfile], None]] = None,
        is_selected: bool = False,
    ):
        """Initialize profile card.
        
        Args:
            master: Parent widget
            profile: ICC profile data
            theme: Theme manager instance
            on_select: Callback when profile is selected
            is_selected: Whether this card is selected
        """
        colors = theme.colors
        
        super().__init__(
            master,
            fg_color=colors["selected_bg"] if is_selected else colors["surface"],
            corner_radius=theme.get_radius("lg"),
            border_width=2 if is_selected else 1,
            border_color=colors["selected_border"] if is_selected else colors["border"],
        )
        
        self._profile = profile
        self._theme = theme
        self._on_select = on_select
        self._is_selected = is_selected
        
        self._build_ui()
        self._bind_events()
    
    def _build_ui(self) -> None:
        """Build the card UI."""
        colors = self._theme.colors
        spacing = self._theme.get_spacing
        
        # Main container
        self.grid_columnconfigure(1, weight=1)
        
        # Active indicator
        if self._profile.is_active:
            indicator = ctk.CTkLabel(
                self,
                text="●",
                text_color=colors["success"],
                font=ctk.CTkFont(size=12),
                width=20,
            )
            indicator.grid(row=0, column=0, rowspan=2, padx=(spacing("md"), 0), pady=spacing("sm"))
        
        # Profile info container
        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.grid(
            row=0,
            column=1,
            rowspan=2,
            padx=spacing("md"),
            pady=spacing("sm"),
            sticky="nsew",
        )
        info_frame.grid_columnconfigure(0, weight=1)
        
        # Profile name
        name_label = ctk.CTkLabel(
            info_frame,
            text=self._profile.display_name,
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=colors["text_primary"],
            anchor="w",
        )
        name_label.grid(row=0, column=0, sticky="w")
        
        # Active badge
        if self._profile.is_active:
            badge = ctk.CTkLabel(
                info_frame,
                text="当前使用",
                font=ctk.CTkFont(family="Segoe UI", size=10),
                text_color=colors["success"],
                fg_color=colors["success_bg"],
                corner_radius=4,
                padx=6,
                pady=2,
            )
            badge.grid(row=0, column=1, padx=(spacing("sm"), 0))
        
        # Details row
        details_frame = ctk.CTkFrame(info_frame, fg_color="transparent")
        details_frame.grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 0))
        
        # File name
        file_label = ctk.CTkLabel(
            details_frame,
            text=self._profile.name,
            font=ctk.CTkFont(family="Consolas", size=11),
            text_color=colors["text_secondary"],
            anchor="w",
        )
        file_label.pack(side="left")
        
        # Separator
        sep_label = ctk.CTkLabel(
            details_frame,
            text="  •  ",
            text_color=colors["text_muted"],
            font=ctk.CTkFont(size=11),
        )
        sep_label.pack(side="left")
        
        # File size
        size_label = ctk.CTkLabel(
            details_frame,
            text=self._profile.size_display,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=colors["text_muted"],
        )
        size_label.pack(side="left")
        
        # Location badge
        location_text = "系统" if self._profile.is_system_profile else "用户"
        location_color = colors["secondary"] if self._profile.is_system_profile else colors["warning"]
        
        location_badge = ctk.CTkLabel(
            details_frame,
            text=location_text,
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color=location_color,
            fg_color=colors["secondary_bg"] if self._profile.is_system_profile else colors["warning_bg"],
            corner_radius=4,
            padx=6,
            pady=2,
        )
        location_badge.pack(side="left", padx=(spacing("sm"), 0))
    
    def _bind_events(self) -> None:
        """Bind click events to the card."""
        def on_click(event):
            if self._on_select:
                self._on_select(self._profile)
        
        # Bind to all children
        self.bind("<Button-1>", on_click)
        for child in self.winfo_children():
            child.bind("<Button-1>", on_click)
            for grandchild in child.winfo_children():
                try:
                    grandchild.bind("<Button-1>", on_click)
                except:
                    pass
    
    def update_selected(self, is_selected: bool) -> None:
        """Update selection state.
        
        Args:
            is_selected: Whether card is selected
        """
        colors = self._theme.colors
        self._is_selected = is_selected
        
        self.configure(
            fg_color=colors["selected_bg"] if is_selected else colors["surface"],
            border_color=colors["selected_border"] if is_selected else colors["border"],
            border_width=2 if is_selected else 1,
        )


class ProfileListFrame(ctk.CTkScrollableFrame):
    """Scrollable frame displaying ICC profiles."""
    
    def __init__(
        self,
        master: ctk.CTkBaseClass,
        theme: ThemeManager,
        on_profile_select: Optional[Callable[[ICCProfile], None]] = None,
    ):
        """Initialize profile list frame.
        
        Args:
            master: Parent widget
            theme: Theme manager instance
            on_profile_select: Callback when profile is selected
        """
        colors = theme.colors
        
        super().__init__(
            master,
            fg_color=colors["background"],
            corner_radius=theme.get_radius("lg"),
            border_width=1,
            border_color=colors["border"],
        )
        
        self._theme = theme
        self._on_profile_select = on_profile_select
        self._cards: List[ProfileCard] = []
        self._selected_card: Optional[ProfileCard] = None
        
        self.grid_columnconfigure(0, weight=1)
    
    def update_profiles(self, profiles: List[ICCProfile], active_profile: Optional[ICCProfile] = None) -> None:
        """Update the profile list.
        
        Args:
            profiles: List of ICC profiles
            active_profile: Currently active profile
        """
        # Clear existing cards
        for card in self._cards:
            card.destroy()
        self._cards.clear()
        self._selected_card = None
        
        if not profiles:
            # Show empty state
            self._show_empty_state()
            return
        
        # Sort profiles: active first, then alphabetically
        sorted_profiles = sorted(
            profiles,
            key=lambda p: (not p.is_active, p.display_name.lower())
        )
        
        # Create cards
        for i, profile in enumerate(sorted_profiles):
            is_selected = active_profile is not None and profile.name == active_profile.name
            
            card = ProfileCard(
                self,
                profile=profile,
                theme=self._theme,
                on_select=self._handle_select,
                is_selected=is_selected,
            )
            card.grid(row=i, column=0, padx=self._theme.get_spacing("sm"), pady=self._theme.get_spacing("xs"), sticky="ew")
            
            self._cards.append(card)
            
            if is_selected:
                self._selected_card = card
    
    def _show_empty_state(self) -> None:
        """Show empty state when no profiles are found."""
        colors = self._theme.colors
        
        empty_frame = ctk.CTkFrame(self, fg_color="transparent")
        empty_frame.grid(row=0, column=0, pady=self._theme.get_spacing("xxl"))
        
        icon_label = ctk.CTkLabel(
            empty_frame,
            text="🎨",
            font=ctk.CTkFont(size=48),
        )
        icon_label.pack(pady=(self._theme.get_spacing("lg"), self._theme.get_spacing("sm")))
        
        title_label = ctk.CTkLabel(
            empty_frame,
            text="未找到ICC配置文件",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=colors["text_primary"],
        )
        title_label.pack()
        
        desc_label = ctk.CTkLabel(
            empty_frame,
            text="系统中没有检测到ICC颜色配置文件\n请检查系统颜色管理设置",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=colors["text_secondary"],
            justify="center",
        )
        desc_label.pack(pady=(self._theme.get_spacing("sm"), 0))
    
    def _handle_select(self, profile: ICCProfile) -> None:
        """Handle profile selection.
        
        Args:
            profile: Selected ICC profile
        """
        # Update visual selection
        for card in self._cards:
            if card._profile.name == profile.name:
                card.update_selected(True)
                self._selected_card = card
            else:
                card.update_selected(False)
        
        # Notify callback
        if self._on_profile_select:
            self._on_profile_select(profile)
    
    def select_by_name(self, name: str) -> None:
        """Select a profile by name.
        
        Args:
            name: Profile filename
        """
        for card in self._cards:
            if card._profile.name.lower() == name.lower():
                self._handle_select(card._profile)
                return
