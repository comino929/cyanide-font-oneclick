#!/usr/bin/env python3
"""v2: custom-font import -> automatic conversion of every font target."""
import pathlib, sys

root = pathlib.Path(sys.argv[1])

def patch(rel, pairs):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        if s.count(old) != 1:
            raise SystemExit(f"{rel}: pattern count {s.count(old)} for:\n{old[:200]}")
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")
    print("patched", rel)

patch("Cyanide/tweaks/font_overwrite.h", [
    (
        "NSInteger fontow_apply_all(NSString **summaryOut);\n",
        "NSInteger fontow_apply_all(NSString **summaryOut);\n"
        "NSInteger fontow_apply_all_with_font(NSString *fontPath, NSString **summaryOut);\n",
    ),
])

OLD_ADAPT = '''    NSString *note = nil;
    if (target == FontOWTargetChinese) {
        // PingFangUI.ttc is already built as the replacement collection for
        // this target: write it as is, without SF variable-font adaptation.
        note = @"provided PingFang collection";
    } else {
    NSData *originalForPatch = [NSData dataWithContentsOfFile:backup options:NSDataReadingMappedIfSafe error:nil];
    NSString *sourceError = nil;
    if (originalForPatch && !fontpatch_source_usable(originalForPatch, font, &sourceError)) {
        *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                   fontow_target_title(target).lowercaseString, sourceError];
        log_user("[FONTOW] %s\\n", (*result).UTF8String);
        return false;
    }
    if (originalForPatch && fontpatch_needed(originalForPatch, font)) {
        NSString *patchError = nil;
        NSData *adapted = fontpatch_adapt(originalForPatch, font, &patchError, &note);
        if (!adapted) {
            *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                       fontow_target_title(target).lowercaseString, patchError];
            log_user("[FONTOW] %s\\n", (*result).UTF8String);
            return false;
        }
        font = adapted;
    }

    }
'''

NEW_ADAPT = '''    NSString *note = nil;
    NSData *originalForPatch = [NSData dataWithContentsOfFile:backup options:NSDataReadingMappedIfSafe error:nil];
    if (!originalForPatch) {
        *result = @"The original font couldn't be read for adapting.";
        log_user("[FONTOW] %s\\n", (*result).UTF8String);
        return false;
    }
    NSString *sourceError = nil;
    if (!fontpatch_source_usable(originalForPatch, font, &sourceError)) {
        *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                   fontow_target_title(target).lowercaseString, sourceError ?: @"unsupported font"];
        log_user("[FONTOW] %s\\n", (*result).UTF8String);
        return false;
    }
    {
        // Merge the source with system-font fallback glyphs, then fit the
        // system font's size (font_merge.m).
        NSString *patchError = nil;
        NSData *adapted = fontmerge_adapt(originalForPatch, font, &patchError, &note);
        if (!adapted) {
            *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                       fontow_target_title(target).lowercaseString, patchError ?: @"font conversion failed"];
            log_user("[FONTOW] %s\\n", (*result).UTF8String);
            return false;
        }
        font = adapted;
        printf("[FONTOW] merged font: %s\\n", note.UTF8String ?: "");
    }
'''

OLD_ALL = '''static NSString *fontow_bundle_font(FontOWTarget target)
{
    if (target == FontOWTargetChinese)
        return [[NSBundle mainBundle] pathForResource:@"PingFangUI" ofType:@"ttc"];
    return [[NSBundle mainBundle] pathForResource:@"xiaoke-nailao" ofType:@"ttf"];
}

NSInteger fontow_apply_all(NSString **summaryOut)
{
    NSMutableArray<NSString *> *lines = [NSMutableArray array];
    NSInteger done = 0;
    for (FontOWTarget t = 0; t < FontOWTargetCount; t++) {
        NSString *title = fontow_target_title(t);
        if (!fontow_target_size(t)) {
            [lines addObject:[NSString stringWithFormat:@"%@: no font file on this iOS version", title]];
            continue;
        }
        NSString *src = fontow_bundle_font(t);
        if (!src) {
            [lines addObject:[NSString stringWithFormat:@"%@: bundled font missing", title]];
            continue;
        }
        NSString *why = nil;
        bool ok = fontow_apply(t, src, NULL, &why);
        if (ok) {
            done++;
            [lines addObject:[NSString stringWithFormat:@"%@: replaced", title]];
        } else {
            [lines addObject:[NSString stringWithFormat:@"%@: %@", title, why ?: @"failed"]];
        }
    }
    if (summaryOut) *summaryOut = [lines componentsJoinedByString:@"\\n"];
    return done;
}
'''

NEW_ALL = '''static NSString *fontow_bundle_font(FontOWTarget target)
{
    (void)target;
    return [[NSBundle mainBundle] pathForResource:@"xiaoke-nailao" ofType:@"ttf"];
}

NSInteger fontow_apply_all_with_font(NSString *fontPath, NSString **summaryOut)
{
    NSMutableArray<NSString *> *lines = [NSMutableArray array];
    NSInteger done = 0;
    for (FontOWTarget t = 0; t < FontOWTargetCount; t++) {
        NSString *title = fontow_target_title(t);
        if (!fontow_target_size(t)) {
            [lines addObject:[NSString stringWithFormat:@"%@: no font file on this iOS version", title]];
            continue;
        }
        NSString *src = fontPath ?: fontow_bundle_font(t);
        if (!src) {
            [lines addObject:[NSString stringWithFormat:@"%@: bundled font missing", title]];
            continue;
        }
        NSString *why = nil;
        bool ok = fontow_apply(t, src, NULL, &why);
        if (ok) {
            done++;
            [lines addObject:[NSString stringWithFormat:@"%@: replaced", title]];
        } else {
            [lines addObject:[NSString stringWithFormat:@"%@: %@", title, why ?: @"failed"]];
        }
    }
    if (summaryOut) *summaryOut = [lines componentsJoinedByString:@"\\n"];
    return done;
}

NSInteger fontow_apply_all(NSString **summaryOut)
{
    return fontow_apply_all_with_font(nil, summaryOut);
}
'''

patch("Cyanide/tweaks/font_overwrite.m", [
    ('#import "font_patcher.h"\n', '#import "font_patcher.h"\n#import "font_merge.h"\n'),
    (OLD_ADAPT, NEW_ADAPT),
    (OLD_ALL, NEW_ALL),
])

patch("Cyanide/LaraViewController.m", [
    (
        "        message:[NSString stringWithFormat:@\"%@. Replace which system font? It has to be the same size or smaller.\",\n"
        "                 [NSByteCountFormatter stringFromByteCount:(long long)fontSize countStyle:NSByteCountFormatterCountStyleFile]]\n",
        "        message:[NSString stringWithFormat:@\"%@ · 自动转换后替换；缺字自动用系统字体补齐，过大自动精简。\",\n"
        "                 [NSByteCountFormatter stringFromByteCount:(long long)fontSize countStyle:NSByteCountFormatterCountStyleFile]]\n",
    ),
    (
        "    __weak typeof(self) weakSelf = self;\n    for (FontOWTarget t = 0; t < FontOWTargetCount; t++) {\n",
        "    __weak typeof(self) weakSelf = self;\n"
        "    UIAlertAction *all = [UIAlertAction actionWithTitle:@\"⚡️ 一键替换全部字体（自动转换）\" style:UIAlertActionStyleDefault handler:^(UIAlertAction *x) {\n"
        "        [weakSelf fontsRunAll:YES fontPath:fontPath];\n"
        "    }];\n"
        "    [sheet addAction:all];\n"
        "    for (FontOWTarget t = 0; t < FontOWTargetCount; t++) {\n",
    ),
    (
        "        a.enabled = fontSize <= max;\n",
        "        a.enabled = YES;   // converted and fitted to the target size on the device\n",
    ),
    (
        "- (void)fontsRunAll:(BOOL)apply\n{",
        "- (void)fontsRunAll:(BOOL)apply fontPath:(NSString *)fontPath\n{",
    ),
    (
        "        settings_tool_needs_exploit(me, me.tableView, @\"One-Tap Font\", ^{ [weakSelf fontsRunAll:apply]; });",
        "        settings_tool_needs_exploit(me, me.tableView, @\"One-Tap Font\", ^{ [weakSelf fontsRunAll:apply fontPath:fontPath]; });",
    ),
    (
        "    ToolProgressViewController *sheet = [[ToolProgressViewController alloc]\n"
        "        initWithTitle:apply ? @\"一键替换全部字体\" : @\"一键恢复原字体\"\n"
        "                 icon:[UIImage systemImageNamed:apply ? @\"textformat\" : @\"arrow.counterclockwise\"]\n"
        "                steps:@[ @\"Connect to the Home Screen\", apply ? @\"Prepare the fonts\" : @\"Read the original fonts\",\n"
        "                         @\"Write and check the fonts\", @\"Disconnect from the Home Screen\" ]\n"
        "         measuredFrom:NSNotFound\n"
        "               detail:apply ? @\"系统字体 · 斜体 · 等宽 · 锁屏时钟 · 中文（苹方），可能要一分钟左右。\" : @\"依次恢复之前替换过的字体。\"];",
        "    NSString *fontName = fontPath.lastPathComponent.stringByDeletingPathExtension;\n"
        "    NSString *sheetTitle = apply\n"
        "        ? (fontName.length ? [NSString stringWithFormat:@\"一键替换全部字体（%@）\", fontName] : @\"一键替换全部字体（小可奶酪体）\")\n"
        "        : @\"一键恢复原字体\";\n"
        "    ToolProgressViewController *sheet = [[ToolProgressViewController alloc]\n"
        "        initWithTitle:sheetTitle\n"
        "                 icon:[UIImage systemImageNamed:apply ? @\"textformat\" : @\"arrow.counterclockwise\"]\n"
        "                steps:@[ @\"Connect to the Home Screen\", apply ? @\"Prepare the fonts\" : @\"Read the original fonts\",\n"
        "                         @\"Write and check the fonts\", @\"Disconnect from the Home Screen\" ]\n"
        "         measuredFrom:NSNotFound\n"
        "               detail:apply ? @\"自动生成系统字体/斜体/等宽/锁屏时钟/中文各字体包：缺字用系统字体补齐，过大自动精简，可能要 1–2 分钟。\" : @\"依次恢复之前替换过的字体。\"];",
    ),
    (
        "        done = apply ? fontow_apply_all(&outcome) : fontow_restore_all(&outcome);",
        "        done = apply ? fontow_apply_all_with_font(fontPath, &outcome) : fontow_restore_all(&outcome);",
    ),
    (
        "                [self fontsRunAll:(indexPath.row == 0)];",
        "                [self fontsRunAll:(indexPath.row == 0) fontPath:nil];",
    ),
])

print("v2 done")
