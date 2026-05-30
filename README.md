# ICC 配置文件切换器

一个用于管理 Windows 系统 ICC 颜色配置文件的桌面应用程序。

## 功能特性

- 🎨 **浏览配置文件** - 自动扫描系统中所有已安装的 ICC 配置文件
- 🔄 **一键切换** - 选择并立即应用 ICC 配置文件
- 📊 **当前状态** - 显示当前系统生效的 ICC 配置文件
- ➕ **添加配置文件** - 导入新的 ICC 配置文件到系统
- 🗑️ **删除配置文件** - 移除不需要的配置文件
- 🌙 **深色模式** - 支持亮色/暗色主题切换
- 📤 **导出列表** - 将配置文件列表导出为文本文件

## 系统要求

- Windows 10/11
- Python 3.8 或更高版本

## 安装

### 方式一：直接运行（推荐）

1. 确保已安装 Python 3.8+
2. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
3. 运行应用：
   ```bash
   python run.py
   ```

### 方式二：使用 pip 安装

```bash
pip install .
icc-switcher
```

### 方式三：构建独立可执行文件

```bash
pip install pyinstaller
python build.py
```

构建完成后，可执行文件将位于 `dist/ICC Profile Switcher.exe`

## 使用说明

### 主界面

启动应用后，您将看到：

1. **标题栏** - 显示应用名称和版本
2. **当前配置文件** - 显示当前系统使用的 ICC 配置文件
3. **配置文件列表** - 列出所有可用的 ICC 配置文件
4. **操作按钮** - 刷新、添加、设置等操作

### 切换配置文件

1. 在配置文件列表中点击选择目标配置文件
2. 点击底部的"应用配置文件"按钮
3. 确认切换操作
4. 等待系统应用新配置

### 添加配置文件

1. 点击标题栏的"➕ 添加"按钮
2. 在文件选择对话框中选择 ICC/ICM 文件
3. 文件将被复制到系统颜色目录

### 删除配置文件

1. 在配置文件列表中选择要删除的配置文件
2. 右键点击或使用删除功能
3. 确认删除操作

> **注意**: 无法删除当前正在使用的配置文件

### 导出列表

1. 点击"导出列表"按钮
2. 选择保存位置
3. 配置文件列表将保存为文本文件

## 配置文件位置

系统 ICC 配置文件通常存储在以下位置：

- **系统目录**: `C:\Windows\System32\spool\drivers\color`
- **用户目录**: `%LOCALAPPDATA%\Microsoft\Windows\Color`

## 技术架构

- **Python 3.8+** - 核心语言
- **CustomTkinter** - 现代化 UI 框架
- **Windows API** - 系统级 ICC 配置文件管理
- **ctypes** - 调用 Windows 原生 API

### 核心模块

- `icc_switcher/icc_manager.py` - ICC 配置文件管理核心
- `icc_switcher/app.py` - 主应用程序类
- `icc_switcher/ui/` - UI 组件

## 开发

### 项目结构

```
icc-switcher/
├── icc_switcher/
│   ├── __init__.py
│   ├── main.py
│   ├── app.py
│   ├── icc_manager.py
│   └── ui/
│       ├── __init__.py
│       ├── theme.py
│       ├── profile_list.py
│       └── settings_dialog.py
├── run.py
├── build.py
├── setup.py
├── requirements.txt
└── README.md
```

### 运行开发版本

```bash
# 安装开发依赖
pip install -r requirements.txt

# 运行应用
python run.py
```

### 构建发布版本

```bash
# 安装 PyInstaller
pip install pyinstaller

# 构建可执行文件
python build.py
```

## 常见问题

### Q: 为什么需要管理员权限？

A: 修改系统 ICC 配置文件需要写入系统目录和注册表，这些操作需要管理员权限。

### Q: 切换配置文件后没有生效？

A: 尝试以下步骤：
1. 注销并重新登录 Windows
2. 重启应用程序
3. 检查颜色管理设置（控制面板 > 颜色管理）

### Q: 如何恢复默认配置？

A: 在配置文件列表中选择系统默认配置文件（通常是 sRGB）并应用。

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
