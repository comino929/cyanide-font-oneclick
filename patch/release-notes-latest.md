# Cyanide Font OneClick 2.0.14（v22） / 中文版 — 一键换字体

**已验证设备 / Verified devices：iPhone 13（iPhone14,5，iOS 27.2.1 build 24B156）与 iPad 9（iPad12,1 / iPad12,2，iPadOS 27.0.1 build 24A446）均验证可用。**

- 基于官方 **Cyanide-terminus 2.0.14（Beta 12，上游提交 `0fa214e`）** 移植，保留并合并官方全部更新（CC Toggles、Force 120 Hz、Clear Backgrounds、Landscape Lock、Circle Icons、Icon Layout Backup、更多机型/动态偏移支持、Duo 顺序会话与 #399 重连修复等）。
- 新增 iOS 27 **WQ Files 风格缓存清理**：通过 hotd0g 列出所有 App 的数据容器并计算 Library/Caches 与 tmp 大小，勾选后一键清理；无需内核越狱；清理前请先关闭要清理的 App（iOS 27 无法读取运行中进程列表）。
- 新增「一键替换字体」：全中文界面，一键替换全部字体 / 单项替换 / 一键恢复 / 一键导出日志；支持导入任意 TTF/OTF/TTC 字体（内置小可奶酪体），自动转换为 5 个系统目标字体包（`SFUI.ttf`、`SFUIItalic.ttf`、`SFUIMono.ttf`、`ADTNumeric.ttc`、`PingFangUI.ttc`）。
- 缺字自动用 Noto Sans SC 回退补齐；超大字体包自动瘦身以适配原系统字体大小上限。
- iOS 18+/27 苹方 `PingFangUI.ttc`（私有 `hvgl` 轮廓、32 个可变字体面）重建为标准 TrueType TTC；修复隐藏/私有字体面导致的界面中文空白、方框、只有英文变化、换后再次替换失败等问题。
- 适配 iPad 9（iPad12,1/12,2）A13 Legacy SpringBoard 路径与真实重启 SpringBoard 流程。
- 修复主屏图标文字缓存（`SBHIconManager` 的 `SBIconLabelImageCache` 预渲染图片缓存，重启前清空）；不再结束 `fontservicesd`，避免中文字体回退原版。
- 资产固定名：`Cyanide-FontOneClick.ipa`（永久不带版本号）；未签名 IPA，需自签/侧载。
- 仅支持 iOS 27.0–27.2.1；**请勿升级到 iOS 27.3+**（Apple 已修补 Terminus）。修改系统字体有风险，重启设备可恢复原版字体。

---

# Cyanide Font OneClick 2.0.14 (v22) / English — One-Tap Font Replacer

**Verified on devices: iPhone 13 (iPhone14,5, iOS 27.2.1 build 24B156) and iPad 9 (iPad12,1 / iPad12,2, iPadOS 27.0.1 build 24A446).**

- Ported onto official **Cyanide-terminus 2.0.14 (Beta 12, upstream commit `0fa214e`)** and includes all official updates (CC Toggles, Force 120 Hz, Clear Backgrounds, Landscape Lock, Circle Icons, Icon Layout Backup, more device/dynamic-offset support, Duo sequential-session and #399 reconnect fixes, etc.).
- Adds an iOS 27 **WQ Files-style Cache Cleaner**: lists app data containers through hotd0g, measures Library/Caches and tmp, and cleans the selected caches in one tap; requires no kernel exploit. Close apps before cleaning (iOS 27 exposes no running-app process list).
- **One-tap font replacement (new)**: all-Chinese UI — replace all fonts, replace individually, restore originals, export a one-tap log. Import any TTF/OTF/TTC font (小可奶酪体 bundled); automatically converted into the 5 system targets (`SFUI.ttf`, `SFUIItalic.ttf`, `SFUIMono.ttf`, `ADTNumeric.ttc`, `PingFangUI.ttc`).
- Missing glyphs automatically fall back to Noto Sans SC; oversized fonts are automatically trimmed to fit each target's original size limit.
- iOS 18+/27 `PingFangUI.ttc` (private `hvgl` outlines, 32-face variable collection) is rebuilt as a standard TrueType TTC; fixes blank Chinese, tofu boxes, Latin-only changes and the re-replace bug caused by hidden/private font faces.
- iPad 9 (iPad12,1 / iPad12,2) A13 Legacy SpringBoard path and real SpringBoard restart flow.
- Fixes Home Screen icon-label caching (`SBHIconManager`'s `SBIconLabelImageCache` pre-rendered image cache, cleared before restart); stops killing `fontservicesd` so the Chinese font no longer reverts to stock.
- Fixed asset name: `Cyanide-FontOneClick.ipa` (never version-suffixed); unsigned IPA — sign it yourself.
- iOS 27.0–27.2.1 only; **do NOT update to iOS 27.3+** (Apple patched Terminus). Modifying system fonts carries risk; rebooting restores stock fonts.
