#!/usr/bin/env python3
"""v4b: add the one-tap log export implementation to the Fonts screen."""
import pathlib, sys

root = pathlib.Path(sys.argv[1])
p = root / "Cyanide/LaraViewController.m"
s = p.read_text(encoding="utf-8")
anchor = "- (void)fontsRun:(BOOL)apply target:(FontOWTarget)target font:(NSString *)fontPath\n{"
if s.count(anchor) != 1:
    raise SystemExit("fontsRun anchor missing")
block = r'''#pragma mark - Font tools: one-tap log export

static NSString *fontlog_tail_text(NSString *path, NSUInteger maxBytes)
{
    NSFileHandle *fh = [NSFileHandle fileHandleForReadingAtPath:path];
    if (!fh) return nil;
    @try {
        unsigned long long size = [fh seekToEndOfFile];
        if (size > maxBytes) [fh seekToFileOffset:size - maxBytes];
        NSData *data = [fh readDataToEndOfFile];
        [fh closeFile];
        return [[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding]
            ?: [[NSString alloc] initWithData:data encoding:NSISOLatin1StringEncoding];
    } @catch (__unused NSException *e) {
        [fh closeFile];
        return nil;
    }
}

- (void)fontsExportLogFromView:(UIView *)sourceView
{
    log_live_flush();
    log_session_flush();

    NSMutableString *out = [NSMutableString string];
    NSDateFormatter *df = [NSDateFormatter new];
    df.locale = [NSLocale localeWithLocaleIdentifier:@"en_US_POSIX"];
    df.dateFormat = @"yyyy-MM-dd HH:mm:ss Z";
    NSDateFormatter *stampDF = [NSDateFormatter new];
    stampDF.locale = [NSLocale localeWithLocaleIdentifier:@"en_US_POSIX"];
    stampDF.dateFormat = @"yyyyMMdd-HHmmss";
    NSDate *now = NSDate.date;
    [out appendFormat:@"===== Cyanide 一键改字体 日志导出 =====\n导出时间: %@\n", [df stringFromDate:now]];

    NSDictionary *info = NSBundle.mainBundle.infoDictionary;
    const char *stamp = cyanide_build_stamp();
    [out appendFormat:@"App: Cyanide %@ (%@)  构建: %s\n",
        info[@"CFBundleShortVersionString"] ?: @"?", info[@"CFBundleVersion"] ?: @"?", stamp ?: "unknown"];

    char machine[128] = {0}, hwmodel[128] = {0}, osbuild[128] = {0}, kernver[1024] = {0};
    size_t len = sizeof(machine);
    sysctlbyname("hw.machine", machine, &len, NULL, 0);
    len = sizeof(hwmodel);
    sysctlbyname("hw.model", hwmodel, &len, NULL, 0);
    len = sizeof(osbuild);
    sysctlbyname("kern.osversion", osbuild, &len, NULL, 0);
    len = sizeof(kernver);
    sysctlbyname("kern.version", kernver, &len, NULL, 0);
    UIDevice *dev = UIDevice.currentDevice;
    [out appendFormat:@"设备: %s (%s)\n系统: %@ %@  build %s\n内核: %s\n",
        machine, hwmodel, dev.systemName, dev.systemVersion, osbuild, kernver];
    [out appendFormat:@"内核会话: ready=%d active=%d\n",
        kernel_session_ready() ? 1 : 0, kernel_session_active() ? 1 : 0];

    [out appendString:@"\n----- 字体目标 -----\n"];
    for (FontOWTarget t = 0; t < FontOWTargetCount; t++) {
        NSString *path = fontow_target_path(t);
        struct stat st;
        BOOL exists = path && stat(path.fileSystemRepresentation, &st) == 0;
        BOOL readable = path && access(path.fileSystemRepresentation, R_OK) == 0;
        [out appendFormat:@"%@: exists=%d readable=%d size=%llu replaced=%d\n  %@\n",
            fontow_target_title(t), exists ? 1 : 0, readable ? 1 : 0,
            fontow_target_size(t), fontow_is_replaced(t) ? 1 : 0, path ?: @"(null)"];
    }

    [out appendString:@"\n----- 已导入字体 -----\n"];
    NSArray<NSString *> *fonts = fontow_imported_fonts();
    if (!fonts.count) [out appendString:@"（无）\n"];
    for (NSString *f in fonts) {
        NSNumber *size = [[NSFileManager.defaultManager attributesOfItemAtPath:f error:nil] objectForKey:NSFileSize];
        [out appendFormat:@"%@（%lld 字节）\n", f.lastPathComponent, size.longLongValue];
    }
    NSString *bundled = [NSBundle.mainBundle pathForResource:@"xiaoke-nailao" ofType:@"ttf"];
    NSNumber *bundledSize = bundled ? [[NSFileManager.defaultManager attributesOfItemAtPath:bundled error:nil] objectForKey:NSFileSize] : nil;
    [out appendFormat:@"内置小可奶酪体: %@（%lld 字节）\n", bundled ? @"存在" : @"缺失", bundledSize.longLongValue];

    BOOL anyLog = NO;
    NSString *docs = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject;
    for (NSString *name in @[ @"live.log", @"live.log.1" ]) {
        NSString *path = [docs stringByAppendingPathComponent:name];
        NSString *text = fontlog_tail_text(path, [name isEqualToString:@"live.log.1"] ? 512 * 1024 : 1536 * 1024);
        if (text.length) {
            anyLog = YES;
            [out appendFormat:@"\n===== %@（末尾部分）=====\n%@\n", name, text];
        }
    }
    NSString *chain = log_most_recent_session_path();
    NSString *chainText = chain ? fontlog_tail_text(chain, 1536 * 1024) : nil;
    if (chainText.length) {
        anyLog = YES;
        [out appendFormat:@"\n===== %@（末尾部分）=====\n%@\n", chain.lastPathComponent, chainText];
    }
    if (!anyLog) [out appendString:@"\n（尚无日志文件）\n"];
    [out appendString:@"\n===== 日志结束 =====\n"];

    NSString *dir = [NSTemporaryDirectory() stringByAppendingPathComponent:@"FontLogExport"];
    NSFileManager *fm = NSFileManager.defaultManager;
    [fm removeItemAtPath:dir error:nil];
    [fm createDirectoryAtPath:dir withIntermediateDirectories:YES attributes:nil error:nil];
    NSString *file = [dir stringByAppendingPathComponent:
        [NSString stringWithFormat:@"Cyanide-FontLog-%@.log", [stampDF stringFromDate:now]]];
    NSError *err = nil;
    BOOL ok = [[out dataUsingEncoding:NSUTF8StringEncoding] writeToFile:file options:NSDataWritingAtomic error:&err];
    if (!ok) {
        UIAlertController *ac = [UIAlertController alertControllerWithTitle:@"导出失败"
            message:err.localizedDescription ?: @"无法写入日志文件" preferredStyle:UIAlertControllerStyleAlert];
        [ac addAction:[UIAlertAction actionWithTitle:@"好" style:UIAlertActionStyleDefault handler:nil]];
        [self presentViewController:ac animated:YES completion:nil];
        return;
    }
    log_user("[FONTLOG] exported log to %s\n", file.UTF8String);

    UIActivityViewController *vc = [[UIActivityViewController alloc] initWithActivityItems:@[[NSURL fileURLWithPath:file]]
                                                                     applicationActivities:nil];
    UIPopoverPresentationController *popover = vc.popoverPresentationController;
    if (popover) {
        UIView *anchor = sourceView ?: self.view;
        popover.sourceView = anchor;
        popover.sourceRect = anchor.bounds;
    }
    [self presentViewController:vc animated:YES completion:nil];
}

'''
s = s.replace(anchor, block + anchor)
p.write_text(s, encoding="utf-8")
print("v4b done")
