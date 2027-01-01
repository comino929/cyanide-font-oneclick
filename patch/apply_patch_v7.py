#!/usr/bin/env python3
"""v7: replace iOS 18+ hvgl-only PingFangUI.ttc with a normal TTC built from the
custom font (same face names), and write a dedicated one-click log file that the
log export includes even when live.log is missing."""
import pathlib, sys

root = pathlib.Path(sys.argv[1])


def patch(rel, pairs):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit(f"{rel}: pattern count {c} for:\n{old[:240]}")
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")
    print("patched", rel)


# ---------------------------------------------------------------- font_patcher
patch("Cyanide/tweaks/font_patcher.m", [(
"""BOOL fontpatch_is_adapted(NSData *font)
{
    NSString *why = nil;
    return fp_tables(font, &why)[kFPMarkerTag] != nil;
}""",
"""// Reads one table of face 0 without requiring TrueType outlines (iOS 18+
// PingFangUI.ttc stores its outlines in Apple's private 'hvgl' table, but its
// name/table directory is still a normal sfnt directory).
static NSData *fp_face_table_any(NSData *font, const char *tag, NSString **why)
{
    const uint8_t *b = font.bytes;
    size_t n = font.length;
    if (n < 12) { if (why) *why = @"Not a font file."; return nil; }
    size_t base = 0;
    if (memcmp(b, "ttcf", 4) == 0) {
        uint32_t faces = rd32(b + 8);
        if (faces && 12 + (size_t)faces * 4 <= n) base = rd32(b + 12);
        else { if (why) *why = @"Empty font collection."; return nil; }
    }
    if (base + 12 > n) { if (why) *why = @"Damaged font."; return nil; }
    uint16_t numTables = rd16(b + base + 4);
    if (base + 12 + (size_t)numTables * 16 > n) { if (why) *why = @"Damaged font."; return nil; }
    for (uint16_t i = 0; i < numTables; i++) {
        const uint8_t *r = b + base + 12 + i * 16;
        if (memcmp(r, tag, 4) != 0) continue;
        uint32_t off = rd32(r + 8), len = rd32(r + 12);
        if ((size_t)off + len > n) { if (why) *why = @"Damaged font (a table runs past its end)."; return nil; }
        return [font subdataWithRange:NSMakeRange(off, len)];
    }
    return nil;
}

BOOL fontpatch_is_adapted(NSData *font)
{
    return fp_face_table_any(font, [kFPMarkerTag UTF8String], NULL) != nil;
}"""), (
"""NSString *fontpatch_family_name(NSData *font)
{
    NSString *why = nil;
    NSData *name = fp_tables(font, &why)[@"name"];
    if (name.length < 6) return nil;""",
"""NSString *fontpatch_family_name(NSData *font)
{
    NSData *name = fp_face_table_any(font, "name", NULL);
    if (name.length < 6) return nil;""")])

# ------------------------------------------------------------------ font_merge
opaque_helpers = r'''
#pragma mark - Opaque system collections (iOS 18+ private hvgl outlines)

// True when face 0 has readable glyf/loca outlines. Returns its face count
// through faceCountOut even when the outlines live in another table.
static BOOL fm_first_face_has_glyf(NSData *font, uint32_t *faceCountOut)
{
    const uint8_t *b = font.bytes;
    size_t n = font.length;
    if (n < 12) return NO;
    size_t base = 0;
    uint32_t count = 1;
    if (memcmp(b, "ttcf", 4) == 0) {
        count = fm_rd32(b + 8);
        if (!count || 12 + (size_t)count * 4 > n) return NO;
        base = fm_rd32(b + 12);
    }
    if (base + 12 > n) return NO;
    uint16_t numTables = fm_rd16(b + base + 4);
    if (base + 12 + (size_t)numTables * 16 > n) return NO;
    BOOL hasGlyf = NO, hasLoca = NO;
    for (uint16_t i = 0; i < numTables; i++) {
        const uint8_t *r = b + base + 12 + i * 16;
        if (memcmp(r, "glyf", 4) == 0) hasGlyf = YES;
        else if (memcmp(r, "loca", 4) == 0) hasLoca = YES;
    }
    if (faceCountOut) *faceCountOut = count;
    return hasGlyf && hasLoca;
}

// iOS 18+ PingFangUI.ttc stores its outlines in Apple's private 'hvgl' table;
// there are no glyf outlines to copy fallback glyphs from. Rebuild a standard
// TrueType collection from the custom font (shared tables stored once), using
// each original face's name table so CoreText resolves the same weights/styles.
static NSData *fm_adapt_opaque_target(NSData *target, NSDictionary<NSString *, NSData *> *s,
                                      uint32_t count, NSString **errorOut, NSString **noteOut)
{
    if (!count) { *errorOut = @"System font: empty font collection."; return nil; }
    NSString *why = nil;
    NSMutableDictionary<NSString *, NSData *> *base = [s mutableCopy];
    uint8_t marker[4] = { 0, 1, 0, 0 };
    base[@"CYAN"] = [NSData dataWithBytes:marker length:4];
    NSMutableArray<NSDictionary<NSString *, NSData *> *> *faces = [NSMutableArray array];
    for (uint32_t fi = 0; fi < count; fi++) {
        NSDictionary<NSString *, NSData *> *tf = fm_face_identity(target, fi, &why);
        NSData *name = tf[@"name"];
        if (!name.length) {
            *errorOut = [NSString stringWithFormat:@"System font: face %u has no name table.", fi];
            return nil;
        }
        NSMutableDictionary<NSString *, NSData *> *face = [base mutableCopy];
        face[@"name"] = name;
        [faces addObject:face];
    }
    BOOL collection = target.length >= 4 && memcmp(target.bytes, "ttcf", 4) == 0;
    NSData *font = collection ? fm_assemble_collection(faces) : fm_assemble(faces[0]);
    if (!font.length) { *errorOut = @"Could not assemble the replacement font."; return nil; }
    if (font.length > target.length) {
        *errorOut = [NSString stringWithFormat:@"字体太大（%lu > %lu 字节）。",
                     (unsigned long)font.length, (unsigned long)target.length];
        return nil;
    }
    if (noteOut) {
        *noteOut = [NSString stringWithFormat:@"按系统 %u 个字体面重建（原字体为私有轮廓格式）", count];
    }
    printf("[FONTMERGE] opaque target: %u faces -> %lu <= %lu bytes\n", count,
           (unsigned long)font.length, (unsigned long)target.length);
    return font;
}

#pragma mark - Entry point
'''
patch("Cyanide/tweaks/font_merge.m", [(
"""#pragma mark - Entry point

NSData *fontmerge_adapt(NSData *target, NSData *source, NSString **errorOut, NSString **noteOut)""",
opaque_helpers + """
NSData *fontmerge_adapt(NSData *target, NSData *source, NSString **errorOut, NSString **noteOut)"""), (
"""    NSString *why = nil;
    NSDictionary<NSString *, NSData *> *s = fm_face_tables(source, 0, &why);
    if (!s) { *errorOut = why ?: @"Not a TrueType font."; return nil; }
    uint32_t count = fm_face_count(target);
    if (count < 1) { *errorOut = @"System font: empty font collection."; return nil; }
    BOOL collection = memcmp(target.bytes, "ttcf", 4) == 0;""",
"""    NSString *why = nil;
    NSDictionary<NSString *, NSData *> *s = fm_face_tables(source, 0, &why);
    if (!s) { *errorOut = why ?: @"Not a TrueType font."; return nil; }
    uint32_t count = fm_face_count(target);
    if (count < 1) { *errorOut = @"System font: empty font collection."; return nil; }
    uint32_t firstFaceCount = 0;
    if (!fm_first_face_has_glyf(target, &firstFaceCount)) {
        return fm_adapt_opaque_target(target, s, count, errorOut, noteOut);
    }
    BOOL collection = memcmp(target.bytes, "ttcf", 4) == 0;""")])

# --------------------------------------------------------------- font_overwrite
patch("Cyanide/tweaks/font_overwrite.m", [(
"""#import <unistd.h>""",
"""#import <unistd.h>
#import <stdarg.h>"""), (
"""static NSString *fontow_dir(NSString *sub)
{
    NSString *docs = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject;
    NSString *dir = [docs stringByAppendingPathComponent:sub];
    [NSFileManager.defaultManager createDirectoryAtPath:dir withIntermediateDirectories:YES attributes:nil error:nil];
    return dir;
}""",
"""static NSString *fontow_dir(NSString *sub)
{
    NSString *docs = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject;
    NSString *dir = [docs stringByAppendingPathComponent:sub];
    [NSFileManager.defaultManager createDirectoryAtPath:dir withIntermediateDirectories:YES attributes:nil error:nil];
    return dir;
}

// Dedicated text log for the one-click font tool. Kept in Documents/Fonts so
// the export row can always include it, even when Cyanide's live.log is empty.
static void fontow_log(NSString *format, ...)
{
    va_list ap;
    va_start(ap, format);
    NSString *msg = [[NSString alloc] initWithFormat:format arguments:ap];
    va_end(ap);
    if (!msg) return;
    printf("[FONTOW] %s\n", msg.UTF8String);
    @try {
        NSString *dir = fontow_dir(@"Fonts");
        NSString *path = [dir stringByAppendingPathComponent:@"oneclick.log"];
        NSFileManager *fm = NSFileManager.defaultManager;
        NSNumber *size = [[fm attributesOfItemAtPath:path error:nil] objectForKey:NSFileSize];
        if (size.unsignedLongLongValue > 512ULL * 1024) {
            NSString *old = [dir stringByAppendingPathComponent:@"oneclick.log.1"];
            [fm removeItemAtPath:old error:nil];
            [fm moveItemAtPath:path toPath:old error:nil];
        }
        NSDateFormatter *df = [NSDateFormatter new];
        df.locale = [NSLocale localeWithLocaleIdentifier:@"en_US_POSIX"];
        df.dateFormat = @"yyyy-MM-dd HH:mm:ss";
        NSData *data = [[NSString stringWithFormat:@"%@ %@\n", [df stringFromDate:NSDate.date], msg]
                        dataUsingEncoding:NSUTF8StringEncoding];
        if (![fm fileExistsAtPath:path]) {
            [data writeToFile:path atomically:YES];
        } else {
            NSFileHandle *fh = [NSFileHandle fileHandleForWritingAtPath:path];
            if (fh) { [fh seekToEndOfFile]; [fh writeData:data]; [fh closeFile]; }
        }
    } @catch (__unused NSException *e) {}
}"""), (
"""bool fontow_apply(FontOWTarget target, NSString *fontPath, FontOWProgress progress, NSString **result)
{
    __autoreleasing NSString *dummy = nil;
    if (!result) result = &dummy;
    if (!kernel_session_ready()) { *result = @"Kernel access isn't active."; return false; }
    if (progress) progress(FontOWPhasePrepare, @"Backing up the original and adapting the new font.");
    NSString *path = fontow_target_path(target);
    NSData *font = [NSData dataWithContentsOfFile:fontPath options:NSDataReadingMappedIfSafe error:nil];
    if (!path || !font.length) { *result = @"The font couldn't be read."; return false; }""",
"""bool fontow_apply(FontOWTarget target, NSString *fontPath, FontOWProgress progress, NSString **result)
{
    __autoreleasing NSString *dummy = nil;
    if (!result) result = &dummy;
    fontow_log(@"开始替换 %@，源 %@，目标 %llu 字节", fontow_target_title(target),
               fontPath.lastPathComponent ?: @"?", fontow_target_size(target));
    if (!kernel_session_ready()) {
        *result = @"Kernel access isn't active.";
        fontow_log(@"失败: %@", *result);
        return false;
    }
    if (progress) progress(FontOWPhasePrepare, @"Backing up the original and adapting the new font.");
    NSString *path = fontow_target_path(target);
    NSData *font = [NSData dataWithContentsOfFile:fontPath options:NSDataReadingMappedIfSafe error:nil];
    if (!path || !font.length) {
        *result = @"The font couldn't be read.";
        fontow_log(@"失败: %@", *result);
        return false;
    }"""), (
"""        NSString *family = fontpatch_family_name(current);
        printf("[FONTOW] %s is now '%s'\n", path.UTF8String, (family ?: @"?").UTF8String);
        if (!fontow_is_apple_font(current, family)) {
            *result = [NSString stringWithFormat:@"%@ is '%@'%@ right now, not Apple's font, so it isn't backed up as the original. Restart the device, then try again.",
                       path.lastPathComponent, family ?: @"unknown", fontpatch_is_adapted(current) ? @" from Cyanide" : @""];
            log_user("[FONTOW] %s\n", (*result).UTF8String);
            return false;
        }""",
"""        NSString *family = fontpatch_family_name(current);
        fontow_log(@"目标当前字体名: %@，已替换标记=%d", family ?: @"(未知)", fontpatch_is_adapted(current) ? 1 : 0);
        if (!fontow_is_apple_font(current, family)) {
            *result = [NSString stringWithFormat:@"%@ is '%@'%@ right now, not Apple's font, so it isn't backed up as the original. Restart the device, then try again.",
                       path.lastPathComponent, family ?: @"unknown", fontpatch_is_adapted(current) ? @" from Cyanide" : @""];
            fontow_log(@"失败: %@", *result);
            log_user("[FONTOW] %s\n", (*result).UTF8String);
            return false;
        }"""), (
"""        if (![NSFileManager.defaultManager copyItemAtPath:path toPath:backup error:&err]) {
            *result = [NSString stringWithFormat:@"The original couldn't be backed up (%@); nothing was changed.",
                       err.localizedDescription];
            return false;
        }""",
"""        if (![NSFileManager.defaultManager copyItemAtPath:path toPath:backup error:&err]) {
            *result = [NSString stringWithFormat:@"The original couldn't be backed up (%@); nothing was changed.",
                       err.localizedDescription];
            fontow_log(@"失败: %@", *result);
            return false;
        }
        fontow_log(@"已备份原字体到 %@", backup.lastPathComponent);"""), (
"""    if (!originalForPatch) {
        *result = @"The original font couldn't be read for adapting.";
        log_user("[FONTOW] %s\n", (*result).UTF8String);
        return false;
    }
    NSString *sourceError = nil;
    if (!fontpatch_source_usable(originalForPatch, font, &sourceError)) {
        *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                   fontow_target_title(target).lowercaseString, sourceError ?: @"unsupported font"];
        log_user("[FONTOW] %s\n", (*result).UTF8String);
        return false;
    }""",
"""    if (!originalForPatch) {
        *result = @"The original font couldn't be read for adapting.";
        fontow_log(@"失败: %@", *result);
        log_user("[FONTOW] %s\n", (*result).UTF8String);
        return false;
    }
    NSString *sourceError = nil;
    if (!fontpatch_source_usable(originalForPatch, font, &sourceError)) {
        *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                   fontow_target_title(target).lowercaseString, sourceError ?: @"unsupported font"];
        fontow_log(@"失败: %@", *result);
        log_user("[FONTOW] %s\n", (*result).UTF8String);
        return false;
    }"""), (
"""        if (!adapted) {
            *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                       fontow_target_title(target).lowercaseString, patchError ?: @"font conversion failed"];
            log_user("[FONTOW] %s\n", (*result).UTF8String);
            return false;
        }
        font = adapted;
        printf("[FONTOW] merged font: %s\n", note.UTF8String ?: "");""",
"""        if (!adapted) {
            *result = [NSString stringWithFormat:@"%@ can't be used as the %@: %@", fontPath.lastPathComponent,
                       fontow_target_title(target).lowercaseString, patchError ?: @"font conversion failed"];
            fontow_log(@"转换失败: %@", patchError ?: @"未知错误");
            fontow_log(@"失败: %@", *result);
            log_user("[FONTOW] %s\n", (*result).UTF8String);
            return false;
        }
        font = adapted;
        fontow_log(@"字体转换完成: %@（%lu 字节，原字体 %lu 字节）", note ?: @"",
                   (unsigned long)adapted.length, (unsigned long)originalForPatch.length);"""), (
"""    if (ok) {
        fontow_set_replaced(target, true);""",
"""    fontow_log(@"写入 %@: %@", path.lastPathComponent, ok ? @"成功" : (why ?: @"失败"));
    if (ok) {
        fontow_set_replaced(target, true);"""), (
"""    *result = ok ? [NSString stringWithFormat:@"%@ replaced with %@%@. Respring to see it; restart or Restore to undo.",
                    fontow_target_title(target), fontPath.lastPathComponent,
                    note ? [NSString stringWithFormat:@" (%@)", note] : @""]
                 : why;
    log_user("[FONTOW] %s\n", (*result).UTF8String);
    return ok;""",
"""    *result = ok ? [NSString stringWithFormat:@"%@ replaced with %@%@. Respring to see it; restart or Restore to undo.",
                    fontow_target_title(target), fontPath.lastPathComponent,
                    note ? [NSString stringWithFormat:@" (%@)", note] : @""]
                 : why;
    fontow_log(@"结束 %@: %@", fontow_target_title(target), ok ? @"成功" : (*result ?: @"失败"));
    log_user("[FONTOW] %s\n", (*result).UTF8String);
    return ok;"""), (
"""    NSMutableArray<NSString *> *lines = [NSMutableArray array];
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
    if (summaryOut) *summaryOut = [lines componentsJoinedByString:@"\n"];
    return done;""",
"""    NSMutableArray<NSString *> *lines = [NSMutableArray array];
    NSInteger done = 0;
    fontow_log(@"===== 一键修改开始：%@ =====", fontPath.lastPathComponent ?: @"内置小可奶酪体");
    for (FontOWTarget t = 0; t < FontOWTargetCount; t++) {
        NSString *title = fontow_target_title(t);
        if (!fontow_target_size(t)) {
            [lines addObject:[NSString stringWithFormat:@"%@: no font file on this iOS version", title]];
            fontow_log(@"%@: 此系统版本没有该字体文件", title);
            continue;
        }
        NSString *src = fontPath ?: fontow_bundle_font(t);
        if (!src) {
            [lines addObject:[NSString stringWithFormat:@"%@: bundled font missing", title]];
            fontow_log(@"%@: 内置字体缺失", title);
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
    fontow_log(@"===== 一键修改结束：成功 %ld 个 =====", (long)done);
    if (summaryOut) *summaryOut = [lines componentsJoinedByString:@"\n"];
    return done;"""), (
"""bool fontow_restore(FontOWTarget target, FontOWProgress progress, NSString **result)
{
    __autoreleasing NSString *dummy = nil;
    if (!result) result = &dummy;
    if (!fontow_is_replaced(target)) { *result = @"It's the original already."; return true; }""",
"""bool fontow_restore(FontOWTarget target, FontOWProgress progress, NSString **result)
{
    __autoreleasing NSString *dummy = nil;
    if (!result) result = &dummy;
    fontow_log(@"开始恢复 %@", fontow_target_title(target));
    if (!fontow_is_replaced(target)) { *result = @"It's the original already."; return true; }"""), (
"""    *result = ok ? [NSString stringWithFormat:@"%@ restored. Respring to see it.", fontow_target_title(target)] : why;
    log_user("[FONTOW] %s\n", (*result).UTF8String);
    return ok;""",
"""    *result = ok ? [NSString stringWithFormat:@"%@ restored. Respring to see it.", fontow_target_title(target)] : why;
    fontow_log(@"恢复 %@: %@", fontow_target_title(target), ok ? @"成功" : (*result ?: @"失败"));
    log_user("[FONTOW] %s\n", (*result).UTF8String);
    return ok;""")])

# ------------------------------------------------------------- LaraViewController
patch("Cyanide/LaraViewController.m", [(
"""    BOOL anyLog = NO;
    NSString *docs = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject;
    for (NSString *name in @[ @"live.log", @"live.log.1" ]) {""",
"""    BOOL anyLog = NO;
    NSString *docs = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject;
    for (NSString *name in @[ @"Fonts/oneclick.log.1", @"Fonts/oneclick.log" ]) {
        NSString *path = [docs stringByAppendingPathComponent:name];
        NSString *text = fontlog_tail_text(path, 512 * 1024);
        if (text.length) {
            anyLog = YES;
            [out appendFormat:@"\n===== %@（末尾部分）=====\n%@\n", name, text];
        }
    }
    for (NSString *name in @[ @"live.log", @"live.log.1" ]) {""")])

print("v7 done")
