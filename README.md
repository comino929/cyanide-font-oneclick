# Cyanide Font OneClick（Cyanide 中文字体一键替换定制版）

> 本项目不是 Cyanide 官方原版，而是基于开源项目 **kolbicz/Cyanide-terminus** 的第三方定制分支：在 iOS 27（27.0–27.2.1）环境中原版功能保持不变，额外增加「一键替换系统字体」，并针对中文/苹方字体、iPad 9 和主屏图标文字缓存做了适配与修复。

## 原版是哪里

- **基础项目**：[kolbicz/Cyanide-terminus](https://github.com/kolbicz/Cyanide-terminus)（Cyanide 2.0.14 / build 2000014，Beta 12）
  - 本项目固定使用的上游提交：`0fa214eeda6a3bfe45324e26f2b358b38c8d9b06`
  - 它是由 [kolbicz/Cyanide](https://github.com/kolbicz/Cyanide) 迁移到 Terminus 后端的 Cyanide 2.0 版本，本身是一个面向 iOS 27.0–27.2.1 的开源 tweak runner / 系统定制工具箱，**原版不包含「导入任意字体并一键替换系统字体」功能**。
- **内核利用 / 注入后端**：[Revealer-team/Terminus](https://github.com/Revealer-team/Terminus)
- 本仓库只保存把原版改造成「字体一键替换版」的 CI 脚本、补丁和发布产物；原项目及上游代码版权归原作者所有，与官方无关。
- **当前版本 v21**：已移植官方 Cyanide 2.0.14（Beta 12）更新（CC Toggles、Force 120 Hz、Clear Backgrounds、Landscape Lock、Circle Icons、Icon Layout Backup、更多机型/动态偏移支持、Duo 顺序会话与 #399 重连修复等），并保留本仓库全部字体一键替换定制功能。

## 构建方式与成品

- 每次推送后，GitHub Actions（`.github/workflows/build.yml`）会下载上面固定的 Cyanide-terminus 2.0.14 上游源码，再应用 `patch/port_v21.py` 接入的 v21 定制补丁（合并了此前 v1–v20 所有字体功能改动），最后打包发布。
- 下载地址：Releases 的 [`font-oneclick-latest`](https://github.com/comino929/cyanide-font-oneclick/releases/tag/font-oneclick-latest)
  - `Cyanide-FontOneClick.ipa`：固定文件名，永久不带版本号
  - `SHA256.txt`：对应校验值
- IPA 为**未签名包**，需自行签名/侧载；设备需能运行原版 Cyanide-Terminus。目标适配设备：iPhone 13（iOS 27.2.1 / 24B156）、iPad 9（iPadOS 27.0.1 / 24A446）。
- 注意：Cyanide/Terminus 目前只支持 iOS 27.0–27.2.1，请勿升级到 iOS 27.3 或更新系统（Apple 已修补 Terminus）。

## 相对原版修改 / 适配 / 修复了什么

### 一、新增「一键替换字体」功能

- 全中文界面：一键替换全部字体、单项替换、一键恢复原字体、一键导出日志。
- 支持导入自定义字体 TTF / OTF / TTC（同时内置「小可奶酪体」），导入后自动转换成系统需要的 5 个目标字体包并写入：
  1. 系统字体：`SFUI.ttf`
  2. 斜体：`SFUIItalic.ttf`
  3. 等宽字体：`SFUIMono.ttf`
  4. 锁定屏幕时钟：`ADTNumeric.ttc`
  5. 中文（苹方）：`PingFangUI.ttc`
- **缺字自动回退**：导入字体缺少的字符自动用 fallback 中文字体（Noto Sans SC）补齐，生僻字、扩展区字符不再空白或显示方框。
- **超大字体包自动瘦身**：自动按原系统字体文件的大小上限重建；放不下时逐级裁剪覆盖范围、优先保留常用字符与排版表，直到能写入。
- 自动备份原字体，支持一键恢复原版字体；一键导出日志（包含替换结果和诊断信息）。

### 二、iOS 18+ / 27 苹方字体与中文显示修复

- iOS 18+ 的 PingFangUI.ttc 使用 Apple 私有 `hvgl` 轮廓格式，且是 32 个字体面的可变字体集合，不能直接覆盖。本项目会把它重建为标准 TrueType TTC：
  - 保留每个字体面原始 `name` 表，保留 `fvar/avar/STAT/trak/meta/OS/2` 等表，并生成空 `gvar` 以保持变量字体兼容；
  - 32 个字体面全部用导入字体轮廓重建，并合并 fallback 中文字形。
- 保留系统字体原始名称，修复替换后 `.PingFangUITextSC-*`、`.SFUI` 等隐藏/私有字体面找不到，导致界面中文空白、方框或只有英文变化的问题。
- 给 SFUI / 斜体 / 等宽 / 时钟等非中文字体包预嵌入中文字形副本，修复部分系统界面（如 FaceTime 通话、App Store）中文不生效的问题。
- 正确识别 `.蘋方 UI-簡` 等本地化字体名，不再把原版系统字体误判成「不是 Apple 字体」。
- 修复 Toast / 中文提示乱码、CID cmap 字体判断、cmap format 0/4/6 Unicode 子表遍历、替换后再次替换失败等问题。

### 三、iPad 9（iPad12,1 / iPad12,2）与 iOS 27.0.1 适配

- 增加 iPad 12,1（Wi‑Fi）/ iPad 12,2（蜂窝）的 A13 Legacy SpringBoard 会话路径，修复 iPad 9 上替换失败、弹窗卡在「连接到主屏幕」、重启后字体重置等问题。
- 增加真正重启 SpringBoard 的流程（通过会话调用 `-[FBSystemService exitAndRelaunch:YES]`，替代只杀 Cyanide 的 WebKit overlay），并缩短重启延迟，解决只注销 Cyanide 不刷新系统字体的问题。
- 继承并移植官方 2.0.14 对 Terminus 的适配（A13 24A446 KRW 修复、动态偏移支持、Duo 会话重连、RemoteCall 持久化会话等）。

### 四、主屏图标文字与字体缓存修复（v20 起）

- iOS 26/27 主屏图标文字不是实时渲染的文字，而是 `SBHIconManager` 的 `SBIconLabelImageCache` 预渲染并落盘缓存的图片；只重启 SpringBoard 会一直复用旧图片。现在会在重启前通过 SpringBoard 会话调用 `removeAllObjects` 清空该缓存，让主屏图标文字按新字体重绘。
- 修复 v19 曾结束 `fontservicesd` 反而让 iOS 重新加载原版 `PingFangUI.ttc`、中文全部回到原字体的问题；现在保留 `fontservicesd`，不再回退。
- 增加字体解析诊断日志（可用中文字体列表、UIFontType 0–17 fallback、glyphCount、缺字回退情况）以及 `[FONTRESPRING] label cache: ...` 缓存清理日志，方便一次导出日志定位问题。

### 五、其他说明

- 字体补丁只修改内存中的系统文件缓存（只读系统卷不会被改写），重启设备即可恢复原版字体；仍建议操作前保留日志和原字体备份。
- 本项目仅供学习、研究和自用，修改系统字体有风险，请自行承担；转载请注明/保留上游原作者信息。
