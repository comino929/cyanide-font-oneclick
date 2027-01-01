#!/usr/bin/env python3
"""Apply the one-tap font patch on top of Cyanide-terminus beta-11."""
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
        "    FontOWTargetClock,      // the Lock Screen clock's styles\n    FontOWTargetCount,\n};",
        "    FontOWTargetClock,      // the Lock Screen clock's styles\n"
        "    FontOWTargetChinese,    // PingFangUI.ttc: the Chinese (PingFang) system font\n"
        "    FontOWTargetCount,\n};",
    ),
    (
        "bool fontow_restore(FontOWTarget target, FontOWProgress progress, NSString **result);\n",
        "bool fontow_restore(FontOWTarget target, FontOWProgress progress, NSString **result);\n\n"
        "// One-tap: the bundled fonts (xiaoke-nailao.ttf for the SF targets,\n"
        "// PingFangUI.ttc for Chinese). Returns how many targets were changed.\n"
        "NSInteger fontow_apply_all(NSString **summaryOut);\n"
        "NSInteger fontow_restore_all(NSString **summaryOut);\n",
    ),
])

OVERWRITE_ALL = r'''
#pragma mark - One-tap

static NSString *fontow_bundle_font(FontOWTarget target)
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
    if (summaryOut) *summaryOut = [lines componentsJoinedByString:@"\n"];
    return done;
}

NSInteger fontow_restore_all(NSString **summaryOut)
{
    NSMutableArray<NSString *> *lines = [NSMutableArray array];
    NSInteger done = 0;
    for (FontOWTarget t = 0; t < FontOWTargetCount; t++) {
        NSString *title = fontow_target_title(t);
        if (!fontow_is_replaced(t)) {
            [lines addObject:[NSString stringWithFormat:@"%@: not replaced", title]];
            continue;
        }
        NSString *why = nil;
        bool ok = fontow_restore(t, NULL, &why);
        if (ok) {
            done++;
            [lines addObject:[NSString stringWithFormat:@"%@: restored", title]];
        } else {
            [lines addObject:[NSString stringWithFormat:@"%@: %@", title, why ?: @"restore failed"]];
        }
    }
    if (summaryOut) *summaryOut = [lines componentsJoinedByString:@"\n"];
    return done;
}
'''

patch("Cyanide/tweaks/font_overwrite.m", [
    (
        '        case FontOWTargetClock:  return @"Lock Screen Clock";\n        default:                 return @"?";',
        '        case FontOWTargetClock:  return @"Lock Screen Clock";\n'
        '        case FontOWTargetChinese: return @"Chinese (PingFang)";\n'
        '        default:                 return @"?";',
    ),
    (
        '        case FontOWTargetClock:  return @"/System/Library/Fonts/Core/ADTNumeric.ttc";\n        default:                 return nil;',
        '        case FontOWTargetClock:  return @"/System/Library/Fonts/Core/ADTNumeric.ttc";\n'
        '        case FontOWTargetChinese: return @"/System/Library/PrivateFrameworks/FontServices.framework/CorePrivate/PingFangUI.ttc";\n'
        '        default:                 return nil;',
    ),
    (
        '    bool apple = [f hasPrefix:@"SF"] || [f hasPrefix:@"San Francisco"] || [f hasPrefix:@"ADT"] || [f hasPrefix:@"New York"];',
        '    bool apple = [f hasPrefix:@"SF"] || [f hasPrefix:@"San Francisco"] || [f hasPrefix:@"ADT"] || [f hasPrefix:@"New York"] || [f hasPrefix:@"PingFang"];',
    ),
    (
        "    NSString *note = nil;\n    NSData *originalForPatch = [NSData dataWithContentsOfFile:backup options:NSDataReadingMappedIfSafe error:nil];",
        "    NSString *note = nil;\n"
        "    if (target == FontOWTargetChinese) {\n"
        "        // PingFangUI.ttc is already built as the replacement collection for\n"
        "        // this target: write it as is, without SF variable-font adaptation.\n"
        "        note = @\"provided PingFang collection\";\n"
        "    } else {\n"
        "    NSData *originalForPatch = [NSData dataWithContentsOfFile:backup options:NSDataReadingMappedIfSafe error:nil];",
    ),
    (
        "    NSString *why = nil;\n    size_t stopped = 0;\n    if (progress) progress(FontOWPhaseWrite, path.lastPathComponent);",
        "    }\n"
        "    NSString *why = nil;\n    size_t stopped = 0;\n    if (progress) progress(FontOWPhaseWrite, path.lastPathComponent);",
    ),
    (
        "    *result = ok ? [NSString stringWithFormat:@\"%@ restored. Respring to see it.\", fontow_target_title(target)] : why;\n"
        "    log_user(\"[FONTOW] %s\\n\", (*result).UTF8String);\n"
        "    return ok;\n}\n",
        "    *result = ok ? [NSString stringWithFormat:@\"%@ restored. Respring to see it.\", fontow_target_title(target)] : why;\n"
        "    log_user(\"[FONTOW] %s\\n\", (*result).UTF8String);\n"
        "    return ok;\n}\n" + OVERWRITE_ALL,
    ),
])

FONTS_RUN_ALL = r'''
- (void)fontsRunAll:(BOOL)apply
{
    if (self.busy) return;
    __weak typeof(self) weakSelf = self;
    void (^askForAccess)(void) = ^{
        typeof(self) me = weakSelf;
        if (!me) return;
        me.problem = kSettingsNoKernelAccessHint;
        [me.tableView reloadData];
        settings_tool_needs_exploit(me, me.tableView, @"One-Tap Font", ^{ [weakSelf fontsRunAll:apply]; });
    };
    if (file_access_applies() && !settings_kernel_access_available()) { askForAccess(); return; }
    self.busy = YES;
    self.status = apply ? @"Replacing all fonts…" : @"Restoring the original fonts…";
    [self.tableView reloadData];
    ToolProgressViewController *sheet = [[ToolProgressViewController alloc]
        initWithTitle:apply ? @"一键替换全部字体" : @"一键恢复原字体"
                 icon:[UIImage systemImageNamed:apply ? @"textformat" : @"arrow.counterclockwise"]
                steps:@[ @"Connect to the Home Screen", apply ? @"Prepare the fonts" : @"Read the original fonts",
                         @"Write and check the fonts", @"Disconnect from the Home Screen" ]
         measuredFrom:NSNotFound
               detail:apply ? @"系统字体 · 斜体 · 等宽 · 锁屏时钟 · 中文（苹方），可能要一分钟左右。" : @"依次恢复之前替换过的字体。"];
    [self presentViewController:sheet animated:YES completion:nil];
    __block NSString *outcome = nil;
    __block NSInteger done = 0;
    settings_springboard_tool_async("One-Tap Font", ^BOOL{
        done = apply ? fontow_apply_all(&outcome) : fontow_restore_all(&outcome);
        return done > 0;
    }, ^(BOOL ok, NSString *message) {
        typeof(self) me = weakSelf;
        if (!me) return;
        me.busy = NO;
        if ([message isEqualToString:kSettingsFullExploitRequiredMessage]) {
            [sheet dismissViewControllerAnimated:YES completion:askForAccess];
            return;
        }
        NSString *text = outcome ?: (ok ? nil : message ?: @"失败了，请查看日志。");
        if (done > 0) {
            me.status = text;
            me.problem = nil;
        } else {
            me.problem = text;
        }
        [me.tableView reloadData];
        if (done == 0) {
            [sheet failWithTitle:apply ? @"字体没有替换" : @"没有可恢复的字体" message:text];
            return;
        }
        NSString *title = [NSString stringWithFormat:(apply ? @"已替换 %ld 项字体" : @"已恢复 %ld 项字体"), (long)done];
        NSString *note = apply ? @"点 Respring 后 SpringBoard 和 App 会加载新字体；重启设备会自动恢复原字体。"
                               : @"点 Respring 后恢复原字体生效。";
        [sheet finishWithTitle:title message:[NSString stringWithFormat:@"%@\n\n%@", text, note]
                   actionTitle:@"Respring…" closeTitle:@"Later"
                        action:^(UIViewController *presenter, UIView *source) {
            [presenter dismissViewControllerAnimated:YES completion:^{
                if (!weakSelf) return;
                settings_present_respring_prompt(weakSelf, @"Respring Now?", @"SpringBoard 会在注销后重新加载字体。");
            }];
        }];
    });
}
'''

patch("Cyanide/LaraViewController.m", [
    (
        "    if (self.tool == LaraToolFonts) return 2;   // your fonts, system fonts",
        "    if (self.tool == LaraToolFonts) return 3;   // one-tap, your fonts, system fonts",
    ),
    (
        "    return self.tool == LaraToolFonts && indexPath.section == 0 && indexPath.row < (NSInteger)self.fonts.count;",
        "    return self.tool == LaraToolFonts && indexPath.section == 1 && indexPath.row < (NSInteger)self.fonts.count;",
    ),
    (
        "        case LaraToolFonts:          return section == 0 ? (NSInteger)self.fonts.count + 1 : FontOWTargetCount;",
        "        case LaraToolFonts:          return section == 0 ? 2 : section == 1 ? (NSInteger)self.fonts.count + 1 : FontOWTargetCount;",
    ),
    (
        '    if (self.tool == LaraToolFonts) return CyanideLocalized(section == 0 ? @"Your Fonts" : @"System Fonts");',
        '    if (self.tool == LaraToolFonts) {\n'
        '        if (section == 0) return @"一键修改";\n'
        '        return CyanideLocalized(section == 1 ? @"Your Fonts" : @"System Fonts");\n'
        '    }',
    ),
    (
        '        case LaraToolFonts: {\n'
        '            if (indexPath.section == 0 && indexPath.row == (NSInteger)self.fonts.count) {\n'
        '                c.text = CyanideLocalized(@"Import Font…");\n'
        '                c.image = [UIImage systemImageNamed:@"plus.circle.fill"];\n'
        '                c.textProperties.color = self.busy ? UIColor.secondaryLabelColor : UIColor.systemBlueColor;\n'
        '                break;\n'
        '            }\n'
        '            if (indexPath.section == 0) {',
        '        case LaraToolFonts: {\n'
        '            if (indexPath.section == 0) {\n'
        '                if (indexPath.row == 0) {\n'
        '                    c.text = @"⚡️ 一键替换全部字体（小可奶酪体）";\n'
        '                    c.secondaryText = @"系统字体 · 斜体 · 等宽 · 锁屏时钟 · 中文（苹方）";\n'
        '                    c.secondaryTextProperties.color = UIColor.secondaryLabelColor;\n'
        '                    c.image = [UIImage systemImageNamed:@"bolt.circle.fill"];\n'
        '                    c.textProperties.color = self.busy ? UIColor.secondaryLabelColor : UIColor.systemBlueColor;\n'
        '                } else {\n'
        '                    c.text = @"↩︎ 一键恢复原字体";\n'
        '                    c.secondaryText = @"把替换过的字体全部恢复（无需重启）";\n'
        '                    c.secondaryTextProperties.color = UIColor.secondaryLabelColor;\n'
        '                    c.image = [UIImage systemImageNamed:@"arrow.counterclockwise.circle.fill"];\n'
        '                    c.textProperties.color = self.busy ? UIColor.secondaryLabelColor : UIColor.systemRedColor;\n'
        '                }\n'
        '                break;\n'
        '            }\n'
        '            if (indexPath.section == 1 && indexPath.row == (NSInteger)self.fonts.count) {\n'
        '                c.text = CyanideLocalized(@"Import Font…");\n'
        '                c.image = [UIImage systemImageNamed:@"plus.circle.fill"];\n'
        '                c.textProperties.color = self.busy ? UIColor.secondaryLabelColor : UIColor.systemBlueColor;\n'
        '                break;\n'
        '            }\n'
        '            if (indexPath.section == 1) {',
    ),
    (
        '        case LaraToolFonts:\n'
        '            if (indexPath.section == 0) {\n'
        '                if (indexPath.row == (NSInteger)self.fonts.count) [self fontsImport];\n'
        '                else [self fontsChooseTargetFor:self.fonts[indexPath.row] at:indexPath];\n'
        '            } else if (fontow_is_replaced((FontOWTarget)indexPath.row)) {\n'
        '                [self fontsRun:NO target:(FontOWTarget)indexPath.row font:nil];\n'
        '            }\n'
        '            break;',
        '        case LaraToolFonts:\n'
        '            if (indexPath.section == 0) {\n'
        '                [self fontsRunAll:(indexPath.row == 0)];\n'
        '            } else if (indexPath.section == 1) {\n'
        '                if (indexPath.row == (NSInteger)self.fonts.count) [self fontsImport];\n'
        '                else [self fontsChooseTargetFor:self.fonts[indexPath.row] at:indexPath];\n'
        '            } else if (fontow_is_replaced((FontOWTarget)indexPath.row)) {\n'
        '                [self fontsRun:NO target:(FontOWTarget)indexPath.row font:nil];\n'
        '            }\n'
        '            break;',
    ),
    (
        "// Apps signed with get-task-allow; needs the filesystem sandbox lifted.\n- (void)listJITApps",
        FONTS_RUN_ALL + "\n// Apps signed with get-task-allow; needs the filesystem sandbox lifted.\n- (void)listJITApps",
    ),
])

print("done")
