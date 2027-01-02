# Cyanide Font OneClick（Cyanide 中文字体一键替换定制版）

> 本项目不是 Cyanide 官方原版，而是基于开源项目 **kolbicz/Cyanide-terminus** 的第三方定制分支：在 iOS 27（27.0–27.2.1）环境中原版功能保持不变，额外增加「一键替换系统字体」和 WQ Files 风格「App 缓存清理」，并针对中文/苹方字体、iPad 9 和主屏图标文字缓存做了适配与修复。
>
> **已验证设备**：**iPhone 13（iPhone14,5，iOS 27.2.1 build 24B156）** 和 **iPad 9（iPad12,1 / iPad12,2，iPadOS 27.0.1 build 24A446）**，一键替换字体功能已在这两台设备上验证可用。

## 原版是哪里

- **基础项目**：[kolbicz/Cyanide-terminus](https://github.com/kolbicz/Cyanide-terminus)（Cyanide 2.0.14 / build 2000014，Beta 12）
  - 固定上游提交：`0fa214eeda6a3bfe45324e26f2b358b38c8d9b06`
  - 由 [kolbicz/Cyanide](https://github.com/kolbicz/Cyanide) 迁移到 Terminus 后端；原版是面向 iOS 27.0–27.2.1 的开源 tweak runner / 系统定制工具箱，**原版不包含「导入任意字体并一键替换系统字体」功能**。
- **内核利用 / 注入后端**：[Revealer-team/Terminus](https://github.com/Revealer-team/Terminus)
- **缓存清理参考**：[kolbicz/WQFiles](https://github.com/kolbicz/WQFiles)（hotd0g 文件访问与 WQ Files 缓存清理流程）
- 本仓库保存把原版改造成「字体一键替换 + 缓存清理版」的 CI 脚本、补丁和发布产物；原项目及上游代码版权归原作者所有，与官方无关。
- **当前版本 v22**：移植官方 Cyanide 2.0.14（Beta 12）全部更新，并新增 iOS 27 App 缓存清理；保留本仓库全部字体定制功能。

## 构建与下载

- GitHub Actions 每次下载固定上游提交 `0fa214e`，经 `patch/port_v21.py`、`patch/port_v22.py` 应用 v22 定制补丁后构建发布。
- Releases [`font-oneclick-latest`](https://github.com/comino929/cyanide-font-oneclick/releases/tag/font-oneclick-latest)：`Cyanide-FontOneClick.ipa`（固定文件名，永久不带版本号）+ `SHA256.txt`。
- IPA 为**未签名包**，需自行签名/侧载。仅支持 iOS 27.0–27.2.1，请勿升级到 iOS 27.3+（Apple 已修补 Terminus）。

## 相对原版修改 / 适配 / 修复了什么

1. **一键替换字体（新增）**：全中文界面；一键替换全部字体、单项替换、一键恢复原字体、一键导出日志。支持导入 TTF/OTF/TTC 自定义字体（内置小可奶酪体），自动转换成 5 个系统目标字体包：`SFUI.ttf`、`SFUIItalic.ttf`、`SFUIMono.ttf`、`ADTNumeric.ttc`、`PingFangUI.ttc`。
2. **缺字自动回退 & 超大字体包自动瘦身**：缺字用 Noto Sans SC 回退补齐；超大字体包按原系统上限逐级裁剪并保留排版表；自动备份原字体，支持一键恢复。
3. **iOS 18+/27 苹方字体修复**：将私有 `hvgl` 轮廓、32 个字体面的 `PingFangUI.ttc` 重建为标准 TrueType TTC，保留原 `name`/`fvar`/`avar`/`STAT`/`trak`/`meta`/`OS/2` 等表，生成空 `gvar` 保持变量字体兼容；修复隐藏/私有字体面导致的界面中文空白、方框、只有英文变化、换后再次替换失败等问题。
4. **中文显示修复**：给 SFUI/斜体/等宽/时钟预嵌入中文字形副本；正确识别 `.蘋方 UI-簡` 等本地化字体名；修复 Toast/中文提示乱码、CID cmap 判断、cmap format 0/4/6 遍历、替换后再次替换失败。
5. **iPad 9 适配**：增加 iPad12,1（Wi‑Fi）/ iPad12,2（蜂窝）的 A13 Legacy SpringBoard 会话路径，修复替换失败、卡在「连接到主屏幕」、重启后字体重置；增加真正重启 SpringBoard 流程并缩短延迟。
6. **主屏图标文字缓存修复（v20 起）**：重启前通过 SpringBoard 会话清空 `SBHIconManager` 的 `SBIconLabelImageCache` 预渲染图片缓存；不再结束 `fontservicesd`，避免中文字体回退原版。
7. **iOS 27 缓存清理（v22 新增，WQ Files 风格）**：Settings 的「缓存清理 / Cache Cleaner」不再只清理崩溃日志；通过 hotd0g（或 Terminus root tokens 兜底）列出每个 App 的数据容器，计算 `Library/Caches` 与 `tmp` 大小，支持搜索、多选/全选后删除缓存内容（不动 Documents、设置和登录数据），并显示 App 图标与 LaunchServices 显示名；iOS 27 无法读取运行中进程列表，清理前会提示先关闭要清理的 App；同时保留 CrashReporter 日志清理。
8. **诊断日志**：字体解析诊断（可用中文字体、UIFontType fallback、glyphCount、缺字回退）与 `[FONTRESPRING] label cache: ...` 缓存清理日志，一键导出一条日志即可定位问题。

> 字体补丁只修改内存中的系统文件缓存（只读系统卷不会被改写），重启设备即可恢复原版字体。本项目仅供学习、研究和自用，修改系统字体/清理缓存有风险，请自行承担。

---

# Cyanide Font OneClick — English

> This is **not** the official Cyanide. It is an unofficial fork based on the open-source project **kolbicz/Cyanide-terminus** for iOS 27 (27.0–27.2.1). Original features stay intact; this fork adds a **one-tap system font replacer** and a **WQ Files-style app cache cleaner**, and fixes/adapts Chinese (PingFang) rendering, iPad 9 support and Home Screen icon-label caching.
>
> **Verified on devices**: One-tap font replacement has been **verified working on iPhone 13 (iPhone14,5, iOS 27.2.1 build 24B156) and iPad 9 (iPad12,1 / iPad12,2, iPadOS 27.0.1 build 24A446)**.

## Where the original comes from

- **Base project**: [kolbicz/Cyanide-terminus](https://github.com/kolbicz/Cyanide-terminus) (Cyanide 2.0.14 / build 2000014, Beta 12), pinned upstream commit `0fa214eeda6a3bfe45324e26f2b358b38c8d9b06`
  - Terminus-backed Cyanide 2.0 fork of [kolbicz/Cyanide](https://github.com/kolbicz/Cyanide); upstream does **not** include importing arbitrary fonts and replacing system fonts in one tap.
- **Kernel exploit / injection backend**: [Revealer-team/Terminus](https://github.com/Revealer-team/Terminus)
- **Cache cleaner reference**: [kolbicz/WQFiles](https://github.com/kolbicz/WQFiles) (hotd0g file access and WQ Files cache-cleaning flow)
- This repository only holds the CI scripts, patches and release artifacts; all original code and copyrights belong to the upstream authors. Not affiliated with them.
- **Current version v22**: ports all official Cyanide 2.0.14 (Beta 12) changes, adds iOS 27 app cache cleaning, and keeps every font customization.

## Build and downloads

- GitHub Actions downloads pinned upstream commit `0fa214e`, applies the v22 customization patch via `patch/port_v21.py` and `patch/port_v22.py`, then builds and publishes.
- Release [`font-oneclick-latest`](https://github.com/comino929/cyanide-font-oneclick/releases/tag/font-oneclick-latest): `Cyanide-FontOneClick.ipa` (fixed asset name, never version-suffixed) + `SHA256.txt`.
- Unsigned IPA — sign it yourself. iOS 27.0–27.2.1 only; do **not** update to iOS 27.3+ (Apple patched Terminus).

## What is modified / adapted / fixed compared with upstream

1. **One-tap font replacement (new)**: all-Chinese UI — replace all fonts, replace individually, restore originals, export a one-tap log. Import TTF/OTF/TTC fonts (小可奶酪体 bundled); auto-converted into the 5 system targets: `SFUI.ttf`, `SFUIItalic.ttf`, `SFUIMono.ttf`, `ADTNumeric.ttc`, `PingFangUI.ttc`.
2. **Missing-glyph fallback & automatic size fitting**: missing glyphs fall back to Noto Sans SC; oversized fonts are trimmed step by step while preserving layout tables; originals are backed up and one-tap restore is supported.
3. **PingFang fixes for iOS 18+/27**: rebuilds the private `hvgl`-outline, 32-face variable `PingFangUI.ttc` as a standard TrueType TTC (keeps original `name`/`fvar`/`avar`/`STAT`/`trak`/`meta`/`OS/2` tables, empty `gvar` for variable-font compatibility); fixes blank Chinese, tofu boxes, Latin-only changes and the re-replace bug caused by hidden/private faces.
4. **Chinese rendering fixes**: embeds Chinese glyph copies into SFUI / Italic / Mono / Clock fonts; recognizes localized names like `.蘋方 UI-簡`; fixes toast/log mojibake, CID cmap detection, cmap format 0/4/6 traversal.
5. **iPad 9 adaptation**: adds the A13 Legacy SpringBoard session path for iPad12,1 (Wi‑Fi) / iPad12,2 (Cellular), fixing replacement failures, hanging at "connecting to Home Screen" and font reverting after restart; adds a real SpringBoard restart flow with a shorter delay.
6. **Home Screen icon-label cache fix (since v20)**: clears `SBHIconManager`'s `SBIconLabelImageCache` before restart; stops killing `fontservicesd` so the Chinese font no longer reverts to stock.
7. **iOS 27 cache cleaner (new in v22, WQ Files-style)**: the Settings "Cache Cleaner" no longer only cleans crash logs. It lists every app data container through hotd0g (with Terminus root-token fallback), measures `Library/Caches` and `tmp`, supports search, multi-select/select-all and deletes cache contents (documents, settings and logins are untouched), showing app icons and LaunchServices display names. iOS 27 has no running-app list, so it warns to close apps before cleaning; CrashReporter log cleaning is kept.
8. **Diagnostics**: font-resolution diagnostics (available Chinese fonts, UIFontType fallbacks, glyph counts, missing-glyph fallback) and `[FONTRESPRING] label cache: ...` logs for one-tap troubleshooting.

> Font patches only modify the in-memory file cache of the read-only system volume; rebooting restores stock fonts. For learning, research and personal use only — modifying system fonts or cleaning caches carries risk; use at your own risk.
