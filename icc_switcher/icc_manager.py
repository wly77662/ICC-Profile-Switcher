"""
ICC Profile Manager - Windows ICC Profile Operations

This module provides functionality to:
- Scan system ICC profiles from standard directories
- Retrieve current active ICC profile
- Set ICC profile as system default with immediate screen response
- Manage ICC profile files (add/delete)
"""

import os
import sys
import ctypes
import ctypes.wintypes
import logging
import shutil
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime


logger = logging.getLogger(__name__)


# Windows API constants
DEVICE_NAME_LEN = 32
MAX_PATH = 260
HWND_BROADCAST = 0xFFFF
WM_SETTINGCHANGE = 0x001A
WM_SYSCOLORCHANGE = 0x0015
SMTO_ABORTIFHUNG = 0x0002
DISPLAY_DEVICE_ATTACHED_TO_DESKTOP = 0x0001
DISPLAY_DEVICE_PRIMARY_DEVICE = 0x0004
CLASS_MONITOR = 0x01


# Windows API structures
class DISPLAY_DEVICE(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.wintypes.DWORD),
        ("DeviceName", ctypes.c_wchar * DEVICE_NAME_LEN),
        ("DeviceString", ctypes.c_wchar * 128),
        ("StateFlags", ctypes.wintypes.DWORD),
        ("DeviceID", ctypes.c_wchar * 128),
        ("DeviceKey", ctypes.c_wchar * 128),
    ]


class DEVMODEW(ctypes.Structure):
    _fields_ = [
        ("dmDeviceName", ctypes.c_wchar * 32),
        ("dmSpecVersion", ctypes.wintypes.WORD),
        ("dmDriverVersion", ctypes.wintypes.WORD),
        ("dmSize", ctypes.wintypes.WORD),
        ("dmDriverExtra", ctypes.wintypes.WORD),
        ("dmFields", ctypes.wintypes.DWORD),
        ("dmPositionX", ctypes.wintypes.LONG),
        ("dmPositionY", ctypes.wintypes.LONG),
        ("dmDisplayOrientation", ctypes.wintypes.DWORD),
        ("dmDisplayFixedOutput", ctypes.wintypes.DWORD),
        ("dmColor", ctypes.wintypes.SHORT),
        ("dmDuplex", ctypes.wintypes.SHORT),
        ("dmYResolution", ctypes.wintypes.SHORT),
        ("dmTTOption", ctypes.wintypes.SHORT),
        ("dmCollate", ctypes.wintypes.SHORT),
        ("dmFormName", ctypes.c_wchar * 32),
        ("dmLogPixels", ctypes.wintypes.WORD),
        ("dmBitsPerPel", ctypes.wintypes.DWORD),
        ("dmPelsWidth", ctypes.wintypes.DWORD),
        ("dmPelsHeight", ctypes.wintypes.DWORD),
        ("dmDisplayFlags", ctypes.wintypes.DWORD),
        ("dmDisplayFrequency", ctypes.wintypes.DWORD),
        ("dmICMMethod", ctypes.wintypes.DWORD),
        ("dmICMIntent", ctypes.wintypes.DWORD),
        ("dmMediaType", ctypes.wintypes.DWORD),
        ("dmDitherType", ctypes.wintypes.DWORD),
        ("dmReserved1", ctypes.wintypes.DWORD),
        ("dmReserved2", ctypes.wintypes.DWORD),
        ("dmPanningWidth", ctypes.wintypes.DWORD),
        ("dmPanningHeight", ctypes.wintypes.DWORD),
    ]


@dataclass
class ICCProfile:
    """Represents an ICC color profile."""

    name: str
    file_path: Path
    file_size: int = 0
    last_modified: datetime = field(default_factory=datetime.now)
    is_system_profile: bool = False
    is_active: bool = False

    @property
    def display_name(self) -> str:
        """Get display-friendly name for the profile."""
        return self.name.replace(".icc", "").replace(".icm", "").replace("_", " ")

    @property
    def file_extension(self) -> str:
        """Get file extension."""
        return self.file_path.suffix.lower()

    @property
    def size_display(self) -> str:
        """Get human-readable file size."""
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        else:
            return f"{self.file_size / (1024 * 1024):.1f} MB"


class ICCManager:
    """Manages ICC color profiles on Windows systems."""

    SYSTEM_PROFILE_DIR = Path(os.environ.get("SYSTEMROOT", "C:\\Windows")) / "System32" / "spool" / "drivers" / "color"
    USER_PROFILE_DIR = Path.home() / "AppData" / "Local" / "Microsoft" / "Windows" / "Color"

    ICC_EXTENSIONS = {".icc", ".icm", ".cdmp", ".camp", ".gmmp"}

    def __init__(self):
        """Initialize the ICC Manager."""
        self._profiles: List[ICCProfile] = []
        self._active_profile: Optional[ICCProfile] = None
        self._load_dlls()
        self.refresh()

    def _load_dlls(self) -> None:
        """Load Windows DLLs for color management."""
        try:
            self._mscms = ctypes.WinDLL("mscms")
            logger.info("Successfully loaded mscms.dll")

            # Set up function signatures
            self._mscms.WcsSetUsePerUserProfiles.argtypes = [ctypes.c_wchar_p, ctypes.wintypes.DWORD, ctypes.wintypes.BOOL]
            self._mscms.WcsSetUsePerUserProfiles.restype = ctypes.wintypes.BOOL

            self._mscms.SetStandardColorSpaceProfileW.argtypes = [ctypes.c_wchar_p, ctypes.wintypes.DWORD, ctypes.c_wchar_p]
            self._mscms.SetStandardColorSpaceProfileW.restype = ctypes.wintypes.BOOL

            self._mscms.AssociateColorProfileWithDeviceW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_wchar_p]
            self._mscms.AssociateColorProfileWithDeviceW.restype = ctypes.wintypes.BOOL

            self._mscms.InstallColorProfileW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
            self._mscms.InstallColorProfileW.restype = ctypes.wintypes.BOOL

            self._mscms.WcsGetDefaultColorProfile.argtypes = [
                ctypes.wintypes.DWORD, ctypes.c_wchar_p, ctypes.wintypes.DWORD,
                ctypes.wintypes.DWORD, ctypes.wintypes.DWORD, ctypes.c_wchar_p,
                ctypes.POINTER(ctypes.wintypes.DWORD),
            ]
            self._mscms.WcsGetDefaultColorProfile.restype = ctypes.wintypes.BOOL

        except Exception as e:
            logger.error("Failed to load mscms.dll: %s", str(e))
            self._mscms = None

        try:
            self._user32 = ctypes.windll.user32
            self._user32.ChangeDisplaySettingsW.argtypes = [ctypes.POINTER(DEVMODEW), ctypes.wintypes.DWORD]
            self._user32.ChangeDisplaySettingsW.restype = ctypes.wintypes.LONG
            self._user32.EnumDisplayDevicesW.argtypes = [ctypes.c_wchar_p, ctypes.wintypes.DWORD,
                                                           ctypes.POINTER(DISPLAY_DEVICE), ctypes.wintypes.DWORD]
            self._user32.EnumDisplayDevicesW.restype = ctypes.wintypes.BOOL
        except Exception as e:
            logger.error("Failed to load user32 functions: %s", str(e))
            self._user32 = None

    def _get_display_device_names(self) -> List[str]:
        """Get list of display device names (e.g. DISPLAY1)."""
        devices = []
        dd = DISPLAY_DEVICE()
        dd.cb = ctypes.sizeof(DISPLAY_DEVICE)

        i = 0
        while self._user32.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
            if dd.StateFlags & (DISPLAY_DEVICE_ATTACHED_TO_DESKTOP | DISPLAY_DEVICE_PRIMARY_DEVICE):
                devices.append(dd.DeviceName)
                logger.info("Found display: %s - %s", dd.DeviceName, dd.DeviceString)
            i += 1

        return devices

    def _get_display_device_ids(self) -> List[str]:
        """Get list of display device IDs from registry format."""
        ids = []
        dd = DISPLAY_DEVICE()
        dd.cb = ctypes.sizeof(DISPLAY_DEVICE)

        i = 0
        while self._user32.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
            if dd.StateFlags & (DISPLAY_DEVICE_ATTACHED_TO_DESKTOP | DISPLAY_DEVICE_PRIMARY_DEVICE):
                ids.append(dd.DeviceID)
            i += 1

        if not ids:
            # Fallback: try registry
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                     r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ICM\ProfileAssociations\Display")
                index = 0
                while True:
                    try:
                        ids.append(winreg.EnumKey(key, index))
                        index += 1
                    except OSError:
                        break
                winreg.CloseKey(key)
            except Exception:
                pass

        return ids

    def refresh(self) -> None:
        """Refresh the list of available ICC profiles."""
        self._profiles = []
        self._scan_directory(self.SYSTEM_PROFILE_DIR, is_system=True)
        self._scan_directory(self.USER_PROFILE_DIR, is_system=False)
        self._detect_active_profile()
        logger.info("Found %d ICC profiles", len(self._profiles))

    def _scan_directory(self, directory: Path, is_system: bool = False) -> None:
        if not directory.exists():
            logger.debug("Directory does not exist: %s", directory)
            return
        try:
            for file_path in directory.iterdir():
                if file_path.is_file() and file_path.suffix.lower() in self.ICC_EXTENSIONS:
                    try:
                        stat = file_path.stat()
                        profile = ICCProfile(
                            name=file_path.name,
                            file_path=file_path,
                            file_size=stat.st_size,
                            last_modified=datetime.fromtimestamp(stat.st_mtime),
                            is_system_profile=is_system,
                        )
                        self._profiles.append(profile)
                    except (OSError, PermissionError) as e:
                        logger.warning("Cannot access profile %s: %s", file_path, str(e))
        except (OSError, PermissionError) as e:
            logger.error("Cannot scan directory %s: %s", directory, str(e))

    def _detect_active_profile(self) -> None:
        self._active_profile = None
        try:
            active_name = self._get_current_profile_from_registry()
            if active_name:
                for profile in self._profiles:
                    if profile.name.lower() == active_name.lower():
                        profile.is_active = True
                        self._active_profile = profile
                        logger.info("Active profile detected: %s", profile.name)
                        return
        except Exception as e:
            logger.error("Error detecting active profile: %s", str(e))

    def _get_current_profile_from_registry(self) -> Optional[str]:
        try:
            import winreg
            # Check HKCU first (per-user overrides HKLM)
            key_path = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ICM\ProfileAssociations\Display"
            device_ids = self._get_display_device_ids()

            for hive in [winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE]:
                try:
                    key = winreg.OpenKey(hive, key_path)
                    for device_id in device_ids:
                        if device_id:
                            try:
                                subkey = winreg.OpenKey(key, device_id)
                                value, _ = winreg.QueryValueEx(subkey, "ICMProfile")
                                winreg.CloseKey(subkey)
                                winreg.CloseKey(key)
                                return value
                            except (FileNotFoundError, OSError):
                                pass
                    # If no specific device ID, try enumerating
                    i = 0
                    while True:
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                            subkey = winreg.OpenKey(key, subkey_name)
                            try:
                                value, _ = winreg.QueryValueEx(subkey, "ICMProfile")
                                winreg.CloseKey(subkey)
                                winreg.CloseKey(key)
                                return value
                            except FileNotFoundError:
                                winreg.CloseKey(subkey)
                            i += 1
                        except OSError:
                            break
                    winreg.CloseKey(key)
                except FileNotFoundError:
                    continue

        except ImportError:
            logger.warning("winreg module not available")
        except Exception as e:
            logger.debug("Registry read error: %s", str(e))

        return None

    @property
    def profiles(self) -> List[ICCProfile]:
        return self._profiles.copy()

    @property
    def active_profile(self) -> Optional[ICCProfile]:
        return self._active_profile

    def get_profile_by_name(self, name: str) -> Optional[ICCProfile]:
        for profile in self._profiles:
            if profile.name.lower() == name.lower():
                return profile
        return None

    # ─── CORE: Apply ICC and make screen respond ───────────────────────────

    def set_active_profile(self, profile: ICCProfile) -> Tuple[bool, str]:
        """Set ICC profile as active with immediate screen response.

        Complete Windows 11 color management workflow:
        1. Register ICC in HKCU RegisteredProfiles (no admin needed)
        2. Copy file to system color directory
        3. Write per-device registry association (Enabled=1 + ICMProfile)
        4. Use WcsSetDefaultColorProfile API
        5. DwmFlush + broadcast to reload
        """
        if not profile.file_path.exists():
            return False, f"配置文件不存在: {profile.file_path}"

        try:
            # Step 1: Copy to system directory
            system_path = self.SYSTEM_PROFILE_DIR / profile.name
            if not system_path.exists():
                shutil.copy2(profile.file_path, system_path)
            profile_path_str = str(system_path)

            # Step 2: Register profile (CRITICAL — without this, Windows ignores it)
            self._register_profile(profile_path_str)

            # Step 3: Write registry association per display
            self._write_registry_association(profile.name, profile_path_str)

            # Step 4: Apply via WCS API
            self._try_apply_via_api(profile_path_str)

            # Step 5: Force DWM reload
            self._force_display_refresh()

            # Update internal state
            for p in self._profiles:
                p.is_active = False
            profile.is_active = True
            self._active_profile = profile

            logger.info("Successfully switched to: %s", profile.name)
            return True, f"已切换到: {profile.display_name} (屏幕已刷新)"

        except Exception as e:
            logger.exception("Error setting active profile: %s", str(e))
            return False, f"切换失败: {str(e)}"

    def _register_profile(self, profile_path: str) -> None:
        """Register ICC profile with Windows Color Management.

        Writes to HKCU RegisteredProfiles so the color system can find it.
        Also tries InstallColorProfileW (writes to HKLM if admin).
        """
        try:
            # 1. Register in HKCU (doesn't need admin)
            import winreg
            reg_path = r"Software\Microsoft\Windows NT\CurrentVersion\ICM\RegisteredProfiles"
            try:
                key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, reg_path)
                # Use file path as value name
                winreg.SetValueEx(key, profile_path, 0, winreg.REG_SZ, "")
                winreg.CloseKey(key)
                logger.info("Registered in HKCU: %s", profile_path)
            except Exception as e:
                logger.debug("HKCU register error: %s", str(e))

            # 2. Also try HKLM via InstallColorProfileW (needs admin)
            if self._mscms:
                try:
                    self._mscms.InstallColorProfileW(None, profile_path)
                    logger.info("InstallColorProfileW called")
                except:
                    pass

        except ImportError:
            pass

    def _write_registry_association(self, profile_name: str, profile_path: str) -> bool:
        """Write ICC profile association to registry (HKCU, no admin needed).

        Windows 11 stores per-display ICC in:
        HKCU -> ... -> ICM -> ProfileAssociations -> Display -> {deviceID} -> ICMProfile
        HKCU -> ... -> ICM -> ProfileAssociations -> Display -> {deviceID} -> Enabled = 1

        The device ID like PCI\VEN_10DE&... is split into registry subkey levels.
        """
        try:
            import winreg
            base_key = r"Software\Microsoft\Windows NT\CurrentVersion\ICM"
            display_key = base_key + r"\ProfileAssociations\Display"
            device_ids = self._get_display_device_ids()

            if not device_ids:
                return False

            # Ensure UsePerUserProfiles = 1 at base level
            try:
                icm_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, base_key, 0,
                                          winreg.KEY_SET_VALUE | winreg.KEY_READ)
            except FileNotFoundError:
                icm_key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, base_key)
            winreg.SetValueEx(icm_key, "UsePerUserProfiles", 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(icm_key)

            any_ok = False
            for device_id in device_ids:
                # Build registry path from device ID parts (split by backslash)
                current = display_key
                parts = device_id.split("\\")
                for part in parts:
                    current += "\\" + part
                    try:
                        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, current, 0, winreg.KEY_READ)
                        winreg.CloseKey(k)
                    except FileNotFoundError:
                        winreg.CreateKey(winreg.HKEY_CURRENT_USER, current)

                # Write ICMProfile and Enabled at the deepest level
                dk = winreg.OpenKey(winreg.HKEY_CURRENT_USER, current, 0,
                                      winreg.KEY_SET_VALUE | winreg.KEY_READ)
                winreg.SetValueEx(dk, "ICMProfile", 0, winreg.REG_SZ, profile_name)
                winreg.SetValueEx(dk, "Enabled", 0, winreg.REG_DWORD, 1)
                winreg.CloseKey(dk)
                logger.info("Registry: HKCU\\%s => %s (Enabled=1)", current, profile_name)
                any_ok = True

            return any_ok

        except ImportError:
            return False
        except Exception as e:
            logger.error("Registry write failed: %s", str(e))
            return False

    def _try_apply_via_api(self, profile_path: str) -> None:
        """Apply ICC profile via WCS (Windows Color System) API.

        WcsSetDefaultColorProfile sets the system-level default ICC
        for the current user, which the DWM compositor will use.
        """
        if not self._mscms:
            return

        try:
            # Set up WcsSetDefaultColorProfile signature
            self._mscms.WcsSetDefaultColorProfile.argtypes = [
                ctypes.wintypes.DWORD, ctypes.c_wchar_p, ctypes.wintypes.DWORD,
                ctypes.wintypes.DWORD, ctypes.wintypes.DWORD, ctypes.c_wchar_p,
            ]
            self._mscms.WcsSetDefaultColorProfile.restype = ctypes.wintypes.BOOL

            WCS_PROFILE_MANAGEMENT_SCOPE_CURRENT_USER = 1
            CPT_ICC = 1
            INTENT_PERCEPTUAL = 0

            for dev_name in self._get_display_device_names():
                # Enable per-user profiles first (non-critical)
                self._mscms.WcsSetUsePerUserProfiles(dev_name, CLASS_MONITOR, True)

                # Install profile
                self._mscms.InstallColorProfileW(None, profile_path)

                # Set default color profile for this display
                result = self._mscms.WcsSetDefaultColorProfile(
                    WCS_PROFILE_MANAGEMENT_SCOPE_CURRENT_USER,
                    dev_name,
                    CPT_ICC,
                    0,  # CPST_NONE
                    INTENT_PERCEPTUAL,
                    profile_path,
                )
                logger.info("WcsSetDefaultColorProfile(%s) -> %s", dev_name, bool(result))

                # Also associate via the older API
                self._mscms.AssociateColorProfileWithDeviceW(None, profile_path, dev_name)

        except Exception as e:
            logger.error("WCS API error: %s", str(e))

    def _force_display_refresh(self) -> None:
        """Force DWM and all windows to re-read the color profile.

        After WcsSetDefaultColorProfile, the GPU driver has the new ICC.
        We need to notify the Desktop Window Manager (DWM) and all apps
        to re-read and apply the new color transform.
        """
        # 1. DWM refresh — the compositor needs to re-composite with new ICC
        try:
            dwmapi = ctypes.windll.dwmapi
            dwmapi.DwmFlush()
            logger.info("DwmFlush called")
        except Exception as e:
            logger.debug("DwmFlush error: %s", str(e))

        # 2. Broadcast color change to all windows
        msgs = [
            (WM_SETTINGCHANGE, 0),
            (WM_SYSCOLORCHANGE, 0),
        ]
        for msg, lparam in msgs:
            try:
                ctypes.windll.user32.SendMessageTimeoutW(
                    HWND_BROADCAST, msg, 0, lparam,
                    SMTO_ABORTIFHUNG, 5000, None,
                )
            except Exception:
                pass
        logger.info("Color change broadcast sent to all windows")

        # 3. Update system palette
        try:
            gdi32 = ctypes.windll.gdi32
            hdc = gdi32.GetDC(None)
            gdi32.UpdateColors(hdc)
            gdi32.ReleaseDC(None, hdc)
        except Exception:
            pass

    def _broadcast_color_change(self) -> None:
        """Broadcast color change to all windows."""
        try:
            for msg, lparam in [(WM_SETTINGCHANGE, "WindowsColors"),
                                 (WM_SYSCOLORCHANGE, 0)]:
                ctypes.windll.user32.SendMessageTimeoutW(
                    HWND_BROADCAST, msg, 0, lparam,
                    SMTO_ABORTIFHUNG, 5000, None,
                )
            logger.info("Color change notifications broadcasted")
        except Exception as e:
            logger.debug("Broadcast error: %s", str(e))

    # ─── File management ───────────────────────────────────────────────────

    def add_profile(self, source_path: Path, copy_to_system: bool = True) -> Tuple[bool, str]:
        if not source_path.exists():
            return False, f"源文件不存在: {source_path}"
        if source_path.suffix.lower() not in self.ICC_EXTENSIONS:
            return False, f"不支持的文件格式: {source_path.suffix}"
        try:
            target_dir = self.SYSTEM_PROFILE_DIR if copy_to_system else self.USER_PROFILE_DIR
            target_path = target_dir / source_path.name
            if target_path.exists():
                return False, f"配置文件已存在: {source_path.name}"
            target_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, target_path)
            logger.info("Added profile: %s", target_path)
            self.refresh()
            return True, f"已添加: {source_path.name}"
        except PermissionError:
            return False, "权限不足，请以管理员身份运行"
        except Exception as e:
            return False, f"添加失败: {str(e)}"

    def delete_profile(self, profile: ICCProfile) -> Tuple[bool, str]:
        if profile.is_active:
            return False, "无法删除当前正在使用的配置文件"
        try:
            if profile.file_path.exists():
                profile.file_path.unlink()
                logger.info("Deleted profile: %s", profile.file_path)
                self.refresh()
                return True, f"已删除: {profile.display_name}"
            return False, "文件不存在"
        except PermissionError:
            return False, "权限不足，请以管理员身份运行"
        except Exception as e:
            return False, f"删除失败: {str(e)}"

    def export_profile_list(self, output_path: Path) -> Tuple[bool, str]:
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write("ICC 配置文件列表\n" + "=" * 50 + "\n\n")
                f.write(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                if self._active_profile:
                    f.write(f"当前活动: {self._active_profile.name}\n\n")
                f.write("可用配置文件:\n" + "-" * 50 + "\n")
                for i, p in enumerate(self._profiles, 1):
                    status = " [活动]" if p.is_active else ""
                    loc = "系统" if p.is_system_profile else "用户"
                    f.write(f"{i}. {p.display_name}{status}\n")
                    f.write(f"   文件: {p.name} | 大小: {p.size_display} | 位置: {loc}\n")
                    f.write(f"   修改: {p.last_modified.strftime('%Y-%m-%d %H:%M')}\n\n")
            return True, f"已导出: {output_path}"
        except Exception as e:
            return False, f"导出失败: {str(e)}"
