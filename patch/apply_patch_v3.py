#!/usr/bin/env python3
"""v3: full Simplified-Chinese app text (font tools + force Chinese default)."""
import pathlib, sys

root = pathlib.Path(sys.argv[1])

def patch(rel, pairs, allow_multi=False):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old)
        if c == 0 or (not allow_multi and c != 1):
            raise SystemExit(f"{rel}: pattern count {c} for:\n{old[:160]}")
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")
    print("patched", rel)

fm = [
    ("    __autoreleasing NSString *e = nil, *n = nil;",
     "    __autoreleasing NSString *e = nil;\n    __autoreleasing NSString *n = nil;"),
    ("""    uint16_t *offPtr = (uint16_t *)offs.mutableBytes;
    for (NSUInteger s = 0; s + 1 < segCount; s++) {
        uint16_t gidIdx = offPtr[s];
        offPtr[s] = (uint16_t)((segCount - s) * 2 + (size_t)gidIdx * 2);
    }""",
     """    uint8_t *offB = (uint8_t *)offs.mutableBytes;
    for (NSUInteger s = 0; s + 1 < segCount; s++) {
        uint16_t gidIdx = fm_rd16(offB + s * 2);
        fm_wr16(offB + s * 2, (uint16_t)((segCount - s) * 2 + (size_t)gidIdx * 2));
    }"""),
    ('@"Not a font file."', '@"不是字体文件。"'),
    ('@"Empty font collection."', '@"字体集为空。"'),
    ('@"Damaged font."', '@"字体已损坏。"'),
    ('@"This font has PostScript (CFF) outlines; only TrueType outlines can be adapted."',
     '@"此字体使用 PostScript（CFF）轮廓，只能适配 TrueType 轮廓字体。"'),
    ('@"Not a TrueType font."', '@"不是 TrueType 字体。"'),
    ('@"Damaged font (a table runs past its end)."', '@"字体已损坏（有数据表超出文件末尾）。"'),
    ('@"Damaged font tables."', '@"字体数据表已损坏。"'),
    ('[NSString stringWithFormat:@"Glyph %u out of range.", gid]',
     '[NSString stringWithFormat:@"字形 %u 超出范围。", gid]'),
    ('@"The font\'s glyph index (loca) is too short."', '@"字体的字形索引（loca）过短。"'),
    ('@"A glyph runs past the end of the glyph table."', '@"有字形超出了字形表末尾。"'),
    ('@"A glyph is damaged."', '@"有字形已损坏。"'),
    ('@"Out of memory."', '@"内存不足。"'),
    ('@"A glyph outline is damaged."', '@"有字形轮廓已损坏。"'),
    ('@"A composite glyph is damaged."', '@"有复合字形已损坏。"'),
    ('[NSString stringWithFormat:@"Composite glyph %u needs glyph %u which was not copied.", gid, oldG]',
     '[NSString stringWithFormat:@"复合字形 %u 需要的字形 %u 未被复制。", gid, oldG]'),
    ('[NSString stringWithFormat:@"The font has no %@ table.", tag]',
     '[NSString stringWithFormat:@"此字体缺少 %@ 表。", tag]'),
    ('[NSString stringWithFormat:@"The system font has no %@ table.", tag]',
     '[NSString stringWithFormat:@"系统字体缺少 %@ 表。", tag]'),
    ('@"Damaged font header."', '@"字体头已损坏。"'),
    ('@"A font has no readable character map."', '@"有字体缺少可读的字符映射表。"'),
    ('@"Damaged font (no glyphs)."', '@"字体已损坏（没有字形）。"'),
    ('@"Too many glyphs to merge."', '@"需要合并的字形过多。"'),
    ('@"The merged font has no glyph outlines."', '@"合并后的字体没有字形轮廓。"'),
    ('@"Could not build the character map."', '@"无法生成字符映射表。"'),
    ('@"Empty font data."', '@"字体数据为空。"'),
    ('@"System font: empty font collection."', '@"系统字体：字体集为空。"'),
    ('[@"System font: " stringByAppendingString:why ?: @"damaged."]',
     '[@"系统字体：" stringByAppendingString:why ?: @"已损坏。"]'),
    ('@"Damaged fvar table."', '@"fvar 表已损坏。"'),
    ('[NSString stringWithFormat:@"%lu custom chars, %lu system-fallback chars, %u glyphs",',
     '[NSString stringWithFormat:@"%lu 个自定义字符，%lu 个系统补齐字符，共 %u 个字形",'),
    ('[NSString stringWithFormat:@"%@; %@%@", bnote,\n'
     '                                policies[pi].layout ? @"layout kept" : @"layout dropped",\n'
     '                                (policies[pi].fb || policies[pi].src) ? @" (reduced coverage to fit)" : @""];',
     '[NSString stringWithFormat:@"%@；%@%@", bnote,\n'
     '                                policies[pi].layout ? @"保留排版表" : @"已去掉排版表",\n'
     '                                (policies[pi].fb || policies[pi].src) ? @"（为适应大小已缩减覆盖范围）" : @""];'),
]
patch("Cyanide/tweaks/font_merge.m", fm, allow_multi=True)

fw = [
    ('#import <unistd.h>\n', '#import <unistd.h>\n#import <dispatch/dispatch.h>\n'),
    ('        case FontOWTargetSystem: return @"System Font";\n'
     '        case FontOWTargetItalic: return @"Italic";\n'
     '        case FontOWTargetMono:   return @"Monospaced";\n'
     '        case FontOWTargetClock:  return @"Lock Screen Clock";\n'
     '        case FontOWTargetChinese: return @"Chinese (PingFang)";',
     '        case FontOWTargetSystem: return @"系统字体";\n'
     '        case FontOWTargetItalic: return @"斜体";\n'
     '        case FontOWTargetMono:   return @"等宽字体";\n'
     '        case FontOWTargetClock:  return @"锁定屏幕时钟";\n'
     '        case FontOWTargetChinese: return @"中文（苹方）";'),
    ('@"Pick a .ttf, .otf or .ttc font."', '@"请选择 .ttf、.otf 或 .ttc 字体。"'),
    ('@"The font couldn\'t be copied."', '@"无法拷贝此字体。"'),
    ('[NSString stringWithFormat:@"%@ can\'t be read.", path.lastPathComponent]',
     '[NSString stringWithFormat:@"无法读取 %@。", path.lastPathComponent]'),
    ('[NSString stringWithFormat:@"The font is %@, larger than the system\'s %@: it has to fit.",',
     '[NSString stringWithFormat:@"字体大小为 %@，超过系统字体的 %@，无法放入。",'),
    ('@"The system font couldn\'t be mapped."', '@"无法映射系统字体。"'),
    ('@"The font file\'s object wasn\'t found in Cyanide\'s memory map."',
     '@"未能在 Cyanide 的内存映射中找到字体文件对象。"'),
    ('@"A page of the font couldn\'t be mapped writable."', '@"字体的某个内存页无法映射为可写。"'),
    ('@"The font was written, but a new reader doesn\'t see it. Restart the device to be safe."',
     '@"字体已写入，但重新读取时看不到变化。为安全起见，请重启设备。"'),
    ('@"Kernel access isn\'t active."', '@"内核访问未激活。"'),
    ('@"Backing up the original and adapting the new font."', '@"正在备份原始字体并转换新字体。"'),
    ('@"The font couldn\'t be read."', '@"无法读取此字体。"'),
    ('''            *result = [NSString stringWithFormat:@"%@ is '%@'%@ right now, not Apple's font, so it isn't backed up as the original. Restart the device, then try again.",
                       path.lastPathComponent, family ?: @"unknown", fontpatch_is_adapted(current) ? @" from Cyanide" : @""];''',
     '''            *result = [NSString stringWithFormat:@"%@ 当前是“%@”%@，不是 Apple 原字体，因此不会把它备份为原字体。请重启设备后再试。",
                       path.lastPathComponent, family ?: @"未知", fontpatch_is_adapted(current) ? @"（Cyanide 写入）" : @""];'''),
    ('[NSString stringWithFormat:@"The original couldn\'t be backed up (%@); nothing was changed.",',
     '[NSString stringWithFormat:@"无法备份原始字体（%@），未作任何更改。",'),
    ('@"The original\'s backup is missing; restart the device before replacing it again."',
     '@"找不到原始字体的备份；请先重启设备再重新替换。"'),
    ('@"The original font couldn\'t be read for adapting."', '@"无法读取原始字体用于转换。"'),
    ('''        *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                   fontow_target_title(target).lowercaseString, sourceError ?: @"unsupported font"];''',
     '''        *result = [NSString stringWithFormat:@"无法使用“%@”替换%@：%@", fontPath.lastPathComponent,
                   fontow_target_title(target), fontow_zh_message(sourceError) ?: @"不支持的字体"];'''),
    ('''            *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                       fontow_target_title(target).lowercaseString, patchError ?: @"font conversion failed"];''',
     '''            *result = [NSString stringWithFormat:@"无法使用“%@”替换%@：%@", fontPath.lastPathComponent,
                       fontow_target_title(target), fontow_zh_message(patchError) ?: @"字体转换失败"];'''),
    ('target == FontOWTargetMono ? @"This takes a few seconds."',
     'target == FontOWTargetMono ? @"这需要几秒钟。"'),
    (': @"Restarting the Lock Screen and widgets first."',
     ': @"正在重启锁定屏幕和小组件。"'),
    ('why = [why stringByAppendingString:undone ? @" Nothing was changed."',
     'why = [why stringByAppendingString:undone ? @" 未作任何更改。"'),
    (': @" Restart the device before respringing, to be safe."];',
     ': @" 为安全起见，请先重启设备再注销。"];'),
    ('''    *result = ok ? [NSString stringWithFormat:@"%@ replaced with %@%@. Respring to see it; restart or Restore to undo.",
                    fontow_target_title(target), fontPath.lastPathComponent,
                    note ? [NSString stringWithFormat:@" (%@)", note] : @""]
                 : why;''',
     '''    *result = ok ? [NSString stringWithFormat:@"%@已替换为“%@”%@。注销后即可看到效果；重启设备或点“恢复”可还原。",
                    fontow_target_title(target), fontPath.lastPathComponent,
                    note.length ? [NSString stringWithFormat:@"（%@）", note] : @""]
                 : why;'''),
    ('@"It\'s the original already."', '@"当前已经是原字体。"'),
    ('''        *result = [NSString stringWithFormat:@"The backup isn't Apple's font ('%@'). Restart the device: that always brings the original back.",
                   backupFamily ?: @"unknown"];''',
     '''        *result = [NSString stringWithFormat:@"备份不是 Apple 原字体（“%@”）。请重启设备，重启后一定会恢复原字体。",
                   backupFamily ?: @"未知"];'''),
    ('@"The backup doesn\'t match the system\'s font; restart the device to restore it."',
     '@"备份与系统字体不匹配；请重启设备来恢复原字体。"'),
    ('[NSString stringWithFormat:@"%@ restored. Respring to see it.", fontow_target_title(target)]',
     '[NSString stringWithFormat:@"%@已恢复原字体。注销后即可看到效果。", fontow_target_title(target)]'),
    ('@"%@: no font file on this iOS version"', '@"%@：此 iOS 版本没有该字体文件"'),
    ('@"%@: bundled font missing"', '@"%@：找不到内置字体"'),
    ('@"%@: replaced"', '@"%@：已替换"'),
    ('@"%@: %@", title, why ?: @"failed"', '@"%@：%@", title, why ?: @"失败"'),
    ('@"%@: not replaced"', '@"%@：未被替换，无需恢复"'),
    ('@"%@: restored"', '@"%@：已恢复"'),
    ('@"%@: %@", title, why ?: @"restore failed"', '@"%@：%@", title, why ?: @"恢复失败"'),
]
patch("Cyanide/tweaks/font_overwrite.m", fw, allow_multi=True)

p = root / "Cyanide/tweaks/font_overwrite.m"
s = p.read_text(encoding="utf-8")
anchor = "bool fontow_apply(FontOWTarget target, NSString *fontPath, FontOWProgress progress, NSString **result)"
helper = '''static NSString *fontow_zh_message(NSString *m)
{
    if (!m.length) return m;
    static NSDictionary<NSString *, NSString *> *map;
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        map = @{
            @"Not a font file.": @"不是字体文件。",
            @"Empty font collection.": @"字体集为空。",
            @"Damaged font.": @"字体已损坏。",
            @"This font has PostScript (CFF) outlines; only TrueType outlines can be adapted.": @"此字体使用 PostScript（CFF）轮廓，只能适配 TrueType 轮廓字体。",
            @"Not a TrueType font.": @"不是 TrueType 字体。",
            @"Damaged font (a table runs past its end).": @"字体已损坏（有数据表超出文件末尾）。",
            @"The font's glyph index (loca) is too short.": @"字体的字形索引（loca）过短。",
            @"A glyph runs past the end of the glyph table.": @"有字形超出了字形表末尾。",
            @"A glyph is damaged.": @"有字形已损坏。",
            @"Damaged font header.": @"字体头已损坏。",
            @"The font is empty or unreadable.": @"字体为空或无法读取。",
            @"CoreText could not read a font face from this file.": @"CoreText 无法从此文件读取字体。"
        };
    });
    return map[m] ?: m;
}

'''
if s.count(anchor) != 1:
    raise SystemExit("fontow_apply anchor missing/duplicated")
s = s.replace(anchor, helper + anchor)
p.write_text(s, encoding="utf-8")
print("inserted fontow_zh_message")

lv = [
    ('''                steps:@[ @"Connect to the Home Screen", apply ? @"Prepare the font" : @"Read the original font",
                         @"Write and check the font", @"Disconnect from the Home Screen" ]
         measuredFrom:NSNotFound detail:@"This can take up to 20 seconds."];''',
     '''                steps:@[ @"连接到主屏幕", apply ? @"准备字体" : @"读取原字体",
                         @"写入并检查字体", @"断开与主屏幕的连接" ]
         measuredFrom:NSNotFound detail:@"这可能需要 20 秒左右。"];'''),
    ('self.status = apply ? @"Replacing the font…" : @"Restoring the font…";',
     'self.status = apply ? @"正在替换字体…" : @"正在恢复字体…";'),
    ('initWithTitle:[NSString stringWithFormat:CyanideLocalized(apply ? @"Replacing: %@" : @"Restoring: %@"), name]',
     'initWithTitle:[NSString stringWithFormat:apply ? @"正在替换：%@" : @"正在恢复：%@", name]'),
    ('[sheet failWithTitle:apply ? @"The Font Wasn\'t Replaced" : @"The Font Wasn\'t Restored" message:text];',
     '[sheet failWithTitle:apply ? @"字体未替换" : @"字体未恢复" message:text];'),
    ('[sheet finishWithTitle:apply ? @"Font Replaced" : @"Original Font Restored" message:text actionTitle:@"Respring…" closeTitle:@"Later"',
     '[sheet finishWithTitle:apply ? @"字体已替换" : @"已恢复原字体" message:text actionTitle:@"注销…" closeTitle:@"稍后"'),
    ('''                settings_present_respring_prompt(weakSelf, @"Respring Now?",
                    [NSString stringWithFormat:CyanideLocalized(@"SpringBoard loads the %@ again after a respring. If it keeps crashing afterwards, force-restart the device: the original font comes back."),
                     name.lowercaseString]);''',
     '''                settings_present_respring_prompt(weakSelf, @"现在注销？",
                    [NSString stringWithFormat:@"注销后 SpringBoard 会重新加载%@。如果之后反复崩溃，请强制重启设备，原字体会自动恢复。",
                     name]);'''),
    ('[NSString stringWithFormat:CyanideLocalized(@"%@ (up to %@)"), CyanideLocalized(fontow_target_title(t)),',
     '[NSString stringWithFormat:@"%@（最大 %@）", fontow_target_title(t),'),
    ('''    [sheet addAction:[UIAlertAction actionWithTitle:@"Cancel" style:UIAlertActionStyleCancel handler:nil]];
    UITableViewCell *cell = [self.tableView cellForRowAtIndexPath:indexPath];
    sheet.popoverPresentationController.sourceView = cell ?: self.view;
    sheet.popoverPresentationController.sourceRect = cell ? cell.bounds : self.view.bounds;
    [self presentViewController:sheet animated:YES completion:nil];
}''',
     '''    [sheet addAction:[UIAlertAction actionWithTitle:@"取消" style:UIAlertActionStyleCancel handler:nil]];
    UITableViewCell *cell = [self.tableView cellForRowAtIndexPath:indexPath];
    sheet.popoverPresentationController.sourceView = cell ?: self.view;
    sheet.popoverPresentationController.sourceRect = cell ? cell.bounds : self.view.bounds;
    [self presentViewController:sheet animated:YES completion:nil];
}'''),
    ('self.status = apply ? @"Replacing all fonts…" : @"Restoring the original fonts…";',
     'self.status = apply ? @"正在替换全部字体…" : @"正在恢复原字体…";'),
    ('''                steps:@[ @"Connect to the Home Screen", apply ? @"Prepare the fonts" : @"Read the original fonts",
                         @"Write and check the fonts", @"Disconnect from the Home Screen" ]''',
     '''                steps:@[ @"连接到主屏幕", apply ? @"准备字体" : @"读取原字体",
                         @"写入并检查字体", @"断开与主屏幕的连接" ]'''),
    ('actionTitle:@"Respring…" closeTitle:@"Later"\n                        action:^(UIViewController *presenter, UIView *source) {',
     'actionTitle:@"注销…" closeTitle:@"稍后"\n                        action:^(UIViewController *presenter, UIView *source) {'),
    ('settings_present_respring_prompt(weakSelf, @"Respring Now?", @"SpringBoard 会在注销后重新加载字体。");',
     'settings_present_respring_prompt(weakSelf, @"现在注销？", @"注销后 SpringBoard 会重新加载字体。");'),
]
patch("Cyanide/LaraViewController.m", lv, allow_multi=True)

patch("Cyanide/Localization/CyanideLanguage.m", [
    ("NSString *CyanideLanguageSystemCode(void) {\n    for (NSString *preferred in [NSLocale preferredLanguages]) {",
     "NSString *CyanideLanguageSystemCode(void) {\n    // Font One-Click build: every system language uses the Simplified Chinese pack.\n    if (YES) return CyanideLanguageSimplifiedChinese;\n    for (NSString *preferred in [NSLocale preferredLanguages]) {"),
])

print("v3 done")
