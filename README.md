# Cyanide Font OneClick（Cyanide 中文字体一键替换定制版）

> 本项目不是 Cyanide 官方原版，而是基于开源项目 **kolbicz/Cyanide-terminus** 的第三方定制分支：在 iOS 27（27.0–27.2.1）环境中原版功能保持不变，额外增加「一键替换系统字体」，并针对中文/苹方字体、iPad 9 和主屏图标文字缓存做了适配与修复。
>
> **已验证设备**：**iPhone 13（iPhone14,5，iOS 27.2.1 build 24B156）** 和 **iPad 9（iPad12,1 / iPad12,2，iPadOS 27.0.1 build 24A446）**，一键替换字体功能已在这两台设备上验证可用。

## 原版是哪里

- **基础项目**：[kolbicz/Cyanide-terminus](https://github.com/kolbicz/Cyanide-terminus)（Cyanide 2.0.14 / build 2000014，Beta 12）
  - 固定上游提交：`0fa214eeda6a3bfe45324e26f2b358b38c8d9b06`
  - 由 [kolbicz/Cyanide](https://github.com/kolbicz/Cyanide) 迁移到 Terminus 后端；原版是面向 iOS 27.0–27.2.1 的开源 tweak runner / 系统定制工具箱，**原版不包含「导入任意字体并一键替换系统字体」功能**。
- **内核利用 / 注入后端**：[Revealer-team/Terminus](https://github.com/Revealer-team/Terminus)
- 本仓库保存把原版改造成「字体一键替换版」的 CI 脚本、补丁和发布产物；原项目及上游代码版权归原作者所有，与官方无关。
- **当前版本 v21**：已移植官方 Cyanide 2.0.14（Beta 12）全部更新（CC Toggles、Force 120 Hz、Clear Backgrounds、Landscape Lock、Circle Icons、Icon Layout Backup、更多机型/动态偏移支持、Duo 顺序会话与 #399 重连修复等），并保留本仓库全部字体定制功能。

## 构建与下载

- GitHub Actions 每次下载固定上游提交 `0fa214e`，经 `patch/port_v21.py` 应用 v21 定制补丁（汇总此前 v1–v20 全部字体改动）后构建发布。
- Releases [`font-oneclick-latest`](https://github.com/comino929/cyanide-font-oneclick/releases/tag/font-oneclick-latest)：`Cyanide-FontOneClick.ipa`（固定文件名，永久不带版本号）+ `SHA256.txt`。
- IPA 为**未签名包**，需自行签名/侧载。仅支持 iOS 27.0–27.2.1，请勿升级到 iOS 27.3+（Apple 已修补 Terminus）。

## 相对原版修改 / 适配 / 修复了什么

1. **一键替换字体（新增）**：全中文界面；一键替换全部字体、单项替换、一键恢复原字体、一键导出日志。支持导入 TTF/OTF/TTC 自定义字体（内置小可奶酪体），自动转换成 5 个系统目标字体包：`SFUI.ttf`、`SFUIItalic.ttf`、`SFUIMono.ttf`、`ADTNumeric.ttc`、`PingFangUI.ttc`。
2. **缺字自动回退**：导入字体缺少的字符用 fallback 中文字体（Noto Sans SC）补齐，生僻字、扩展区字符不空白、不方框。
3. **超大字体包自动瘦身**：按原系统字体大小上限自动重建；放不下时逐级裁剪覆盖范围、优先保留常用字符与排版表，直到能写入。自动备份原字体，支持一键恢复。
4. **iOS 18+/27 苹方字体修复**：将私有 `hvgl` 轮廓、32 个字体面的可变字体 `PingFangUI.ttc` 重建为标准 TrueType TTC（保留原 `name` 表、`fvar/avar/STAT/trak/meta/OS/2` 等表，生成空 `gvar` 保持变量字体兼容，32 个字体面全部用导入字体轮廓重建并合并 fallback 中文字形）。
5. **中文显示修复**：保留系统字体原始名称，修复替换后 `.PingFangUITextSC-*`、`.SFUI` 等隐藏/私有字体面找不到导致界面中文空白、方框或只有英文变化；给 SFUI/斜体/等宽/时钟预嵌入中文字形；正确识别 `.蘋方 UI-簡` 等本地化字体名；修复 Toast/中文提示乱码、CID cmap 判断、cmap format 0/4/6 遍历、替换后再次替换失败等问题。
6. **iPad 9 适配**：增加 iPad12,1（Wi‑Fi）/ iPad12,2（蜂窝）的 A13 Legacy SpringBoard 会话路径，修复替换失败、卡在「连接到主屏幕」、重启后字体重置；增加真正重启 SpringBoard 的流程（`-[FBSystemService exitAndRelaunch:YES]`）并缩短重启延迟。
7. **主屏图标文字缓存修复（v20 起）**：iOS 26/27 主屏图标文字是 `SBHIconManager` 的 `SBIconLabelImageCache` 预渲染并落盘的图片缓存；现在重启前通过 SpringBoard 会话调用 `removeAllObjects` 清空，让主屏图标文字按新字体重绘；同时不再结束 `fontservicesd`，避免 iOS 重新加载原版 PingFangUI.ttc 导致字体回退。
8. **诊断日志**：新增字体解析诊断（可用中文字体、UIFontType fallback、glyphCount、缺字回退）与 `[FONTRESPRING] label cache: ...` 缓存清理日志，一键导出一条日志即可定位问题。

> 字体补丁只修改内存中的系统文件缓存（只读系统卷不会被改写），重启设备即可恢复原版字体。本项目仅供学习、研究和自用，修改系统字体有风险，请自行承担。

---

# Cyanide Font OneClick — English

> This is **not** the official Cyanide. It is an unofficial fork based on the open-source project **kolbicz/Cyanide-terminus** for iOS 27 (27.0–27.2.1). All original features are kept intact; this fork adds a **one-tap system font replacer** and fixes/adapts Chinese (PingFang) rendering, iPad 9 support and Home Screen icon-label caching.
>
> **Verified on devices**: One-tap font replacement has been **verified working on iPhone 13 (iPhone14,5, iOS 27.2.1 build 24B156) and iPad 9 (iPad12,1 / iPad12,2, iPadOS 27.0.1 build 24A446)**.

## Where the original comes from

- **Base project**: [kolbicz/Cyanide-terminus](https://github.com/kolbicz/Cyanide-terminus) (Cyanide 2.0.14 / build 2000014, Beta 12)
  - Pinned upstream commit: `0fa214eeda6a3bfe45324e26f2b358b38c8d9b06`
  - It is the Terminus-backed Cyanide 2.0 fork of [kolbicz/Cyanide](https://github.com/kolbicz/Cyanide): an open-source tweak runner / system customization toolkit for iOS 27.0–27.2.1. **Upstream does not include importing arbitrary fonts and replacing the system font in one tap.**
- **Kernel exploit / injection backend**: [Revealer-team/Terminus](https://github.com/Revealer-team/Terminus)
- This repository only holds the CI scripts, patches and release artifacts that turn upstream into the font one-click edition. All original code and copyrights belong to the upstream authors; this project is not affiliated with them.
- **Current version v21**: ports all official Cyanide 2.0.14 (Beta 12) changes (CC Toggles, Force 120 Hz, Clear Backgrounds, Landscape Lock, Circle Icons, Icon Layout Backup, more device/dynamic offset support, Duo sequential-session and #399 reconnect fixes, etc.) while keeping every font customization from this fork.

## Build and downloads

- GitHub Actions downloads the pinned upstream commit `0fa214e`, applies the combined v21 customization patch via `patch/port_v21.py` (all font changes from v1–v20 on top of 2.0.14), then builds and publishes.
- Release [`font-oneclick-latest`](https://github.com/comino929/cyanide-font-oneclick/releases/tag/font-oneclick-latest): `Cyanide-FontOneClick.ipa` (fixed asset name, never version-suffixed) + `SHA256.txt`.
- The IPA is **unsigned** — sign it yourself before sideloading. iOS 27.0–27.2.1 only; do **not** update to iOS 27.3+ (Apple patched Terminus).

## What is modified / adapted / fixed compared with upstream

1. **One-tap font replacement (new)**: all-Chinese UI; replace all fonts in one tap, replace individually, restore originals in one tap, export a one-tap log. Import TTF/OTF/TTC custom fonts (bundled 小可奶酪体 included). The font is automatically converted into the 5 system targets: `SFUI.ttf`, `SFUIItalic.ttf`, `SFUIMono.ttf`, `ADTNumeric.ttc`, `PingFangUI.ttc`.
2. **Automatic missing-glyph fallback**: characters missing from the imported font are filled from the fallback Chinese font (Noto Sans SC), so rare/extended CJK characters never show blank or tofu boxes.
3. **Automatic size fitting**: fonts are rebuilt within each target's original byte size; if still too large, coverage is trimmed step by step (common characters and layout tables first) until it fits. Originals are backed up automatically and one-tap restore is supported.
4. **PingFang fixes for iOS 18+/27**: the private `hvgl`-outline, 32-face variable `PingFangUI.ttc` is rebuilt as a standard TrueType TTC (each face's original `name` table and `fvar/avar/STAT/trak/meta/OS/2` tables are preserved, an empty `gvar` is generated for variable-font compatibility, and all 32 faces are rebuilt from the imported outlines plus merged fallback Chinese glyphs).
5. **Chinese rendering fixes**: original system font names are preserved, fixing missing `.PingFangUITextSC-*` / `.SFUI` hidden faces that caused blank Chinese, tofu boxes or only Latin changing; Chinese glyph copies are embedded into SFUI / Italic / Mono / Clock fonts; localized names like `.蘋方 UI-簡` are recognized; toast/log mojibake, CID cmap detection, cmap format 0/4/6 traversal and the "cannot replace twice" bug are fixed.
6. **iPad 9 adaptation**: adds the A13 Legacy SpringBoard session path for iPad12,1 (Wi‑Fi) / iPad12,2 (Cellular), fixing replacement failures, hanging at "connecting to Home Screen" and font reverting after restart; a real SpringBoard restart (`-[FBSystemService exitAndRelaunch:YES]`) replaces the kill-only WebKit overlay and the restart delay is shortened.
7. **Home Screen icon-label cache fix (since v20)**: on iOS 26/27, icon labels are pre-rendered images saved by `SBHIconManager`'s `SBIconLabelImageCache`; before respringing, this fork calls `removeAllObjects` on that cache from inside the SpringBoard session so labels are redrawn with the new font. It also no longer kills `fontservicesd`, which previously made iOS reload the original `PingFangUI.ttc` and reverted the Chinese font.
8. **Diagnostics**: font-resolution diagnostics (available Chinese fonts, UIFontType fallbacks, glyph counts, missing-glyph fallback) and `[FONTRESPRING] label cache: ...` cleanup logs are included, so one exported log is enough to troubleshoot.

> Font patches only modify the in-memory file cache of the read-only system volume; rebooting restores the stock fonts. This project is for learning, research and personal use only — modifying system fonts carries risk, use at your own risk.
