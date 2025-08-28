# Amis Desktop

## 目标
- 将 FastAPI + fastapi-amis-admin 的 Web 应用打包为本地桌面应用（pywebview 外壳）
- 支持 macOS 与 Windows 构建
- 关注 Windows 误报缓解（签名、禁用 UPX、版本资源、哈希校验）

## 运行开发版
```bash
# 使用 pyenv 虚拟环境
pip install -r backend/requirements.txt
python main_desktop.py
```

## 打包前提
- 不支持交叉编译：请在 macOS 上构建 .app，在 Windows 上构建 .exe
- 入口脚本：`main_desktop.py`
- 图标（可选）：`assets/icon.icns`(macOS), `assets/icon.ico`(Windows)

## 一键打包脚本
脚本位置：`scripts/build_desktop.py`

### macOS 构建
```bash
PYENV_ROOT=$(pyenv root)
$PYENV_ROOT/versions/amis-desktop/bin/python scripts/build_desktop.py \
  --name AmisDesktop --onedir \
  --bundle-id com.tany.amisdesktop --icon-mac assets/icon.icns
# 产物: dist/AmisDesktop.app
```

可选签名（建议）：设置环境变量后自动签名
```bash
export MAC_CODESIGN_ID="Developer ID Application: YourCompany (TEAMID)"
# 重新执行上面的 build 命令
```

### Windows 构建（在 Windows 机器上执行）
```powershell
py -3 scripts/build_desktop.py `
  --name AmisDesktop --onedir `
  --icon-win assets/icon.ico `
  --company "Tan-Y" --product "Amis Desktop" --version "0.1.0"
# 产物: dist/AmisDesktop/AmisDesktop.exe
```

可选签名（强烈建议）：
- 环境变量：
  - `SIGNTOOL`：signtool.exe 路径（可选，默认查找 PATH）
  - `WIN_CERT_PFX`：代码签名证书 .pfx 路径
  - `WIN_CERT_PWD`：证书密码
  - `WIN_TIMESTAMP_URL`：时间戳服务（默认 `http://timestamp.sectigo.com`）

脚本会：
- 禁用 UPX（降低误报概率）
- 注入版本资源（公司/产品/版本等）
- 生成 `dist/file_info.txt`（包含 SHA256）

### 单文件模式
```bash
# 任意平台添加 --onefile（调试阶段不建议）
... --onefile
```

## .spec 构建
- 文件：`AmisDesktop.spec`
- 由 `scripts/build_desktop.py` 注入环境变量并调用 PyInstaller 使用 .spec
- 优势：可复现、可编程（平台分支）、可同时定义多个产物、固定 hiddenimports

## 误报缓解与用户指引（Windows）
- 对产物进行签名并加时间戳
- 生成并公开 SHA256（见 `dist/file_info.txt`）
- 遵循「RoboPDD 反病毒软件误报说明」的做法：
  - 向主流杀软提交样本/误报
  - 从可信渠道发布
  - 提供校验值供用户验证

## 注意事项
- 初次运行会初始化数据库表（`backend/main.py` 的 startup 钩子）
- 如需打开开发者工具，将 `webview.start(debug=False)` 临时改为 `True`
- fastapi 前端资源已本地化（包含 amis@6.8.0 的 sdk/js/css、`thirds/` 依赖、Vue、History、Font Awesome 字体、Monaco 等），均存放于 `backend/static/` 并通过 `/static` 提供；无需联网即可正常使用
