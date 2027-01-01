#!/usr/bin/env python3
"""v4: port Samae's hardware-validated A13 24A446 KRW fix + one-tap log export."""
import pathlib, sys

root = pathlib.Path(sys.argv[1])

def patch(rel, pairs, allow_multi=False):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old)
        if c == 0 or (not allow_multi and c != 1):
            raise SystemExit(f"{rel}: pattern count {c} for:\n{old[:180]}")
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")
    print("patched", rel)

patch("Cyanide/terminus/sources/krw/target.h", [
    ("    // Some confirmed carriers return a live program after their mapped store.\n"
     "    BOOL acceptsCompletedLoad;\n"
     "    // True only on device_has_mte() hardware",
     "    // Some confirmed carriers return a live program after their mapped store.\n"
     "    BOOL acceptsCompletedLoad;\n"
     "    // A13 redirect carriers (27.0.1 24A446 style geometry) use the generic\n"
     "    // read graph and the H12 one-map zero graph; their max-write carrier\n"
     "    // completes with a live program.\n"
     "    BOOL writeMaxCompletes;\n"
     "    // True only on device_has_mte() hardware"),
])

patch("Cyanide/terminus/sources/krw/target.m", [
    ("    // Subtype 3 on redirect planes uses ANE-direct primitives rather than\n"
     "    // the socket carrier: the socket setup ack-cache write failed on\n"
     "    // iPhone12,3/24A446 (upstream PR #64), and lara-f2's runtime likewise\n"
     "    // limits socketCompatible to legacy geometry. ANE-direct does not touch\n"
     "    // socket carrier state. Other subtypes keep their existing carrier choice.\n"
     "    configured.socketCompatible =\n"
     "        !(hwxCPUSubtype == 3 && redirectGeometry) &&\n"
     "        (addressPrefix == 0xffffff || addressPrefix == 0xfffffe) &&",
     "    // A13 redirect (iPhone 11 / iPad 9 family on 27.0.1 24A446) uses the\n"
     "    // socket carrier with the generic read graph; hardware-validated on\n"
     "    // iPhone12,1 / 24A446 (port of Samae's A13 redirect fix).\n"
     "    configured.socketCompatible =\n"
     "        (addressPrefix == 0xffffff || addressPrefix == 0xfffffe) &&"),
    ("""        case 3:
            if (!legacyGeometry && !redirectGeometry) break;
            // H12 native one-map plan on both legacy (235/236, write 91/92,
            // link 0) and redirect (237/238, write 93/94, link != 0) planes.
            // lara-f2's terminus_target.m case 3 applies the H12 one-map plan
            // to both geometries (zero_h12_template uses its own sink planes
            // 105/106). On redirect the kernel's read handler reports planes
            // 237/238, but read_h12_template only carries the legacy 235/236
            // maps. The H13 read graph supplies 237/238 and differs from H12
            // only in those plane fields and the header ANE subtype, which
            // templateNamed retargets to the live subtype. With zeroMapCount=1
            // subtype 3 writes use the H12 composed/clean-zero paths. Candidate
            // on redirect (#53): unverified on hardware, admitted via
            // Experimental (and existing A13 rows).
            // Hybrid subtype 3 remains rejected.
            configured.readCarrierKind = KRWReadCarrierNative;
            configured.transientZeroWrite = YES;
            configured.zeroMapCount = 1;
            configured.cloneArchitecture = "h12";
            read = redirectGeometry ? &kReadH13 : &kReadH12;
            zero = &kZeroH12;
            break;""",
     """        case 3:
            if (legacyGeometry) {
                configured.readCarrierKind = KRWReadCarrierNative;
                configured.transientZeroWrite = YES;
                configured.zeroMapCount = 1;
                configured.cloneArchitecture = "h12";
                read = &kReadH12;
                zero = &kZeroH12;
            } else if (redirectGeometry) {
                // A13 redirect geometry (27.0.1 24A446, e.g. iPhone 11 /
                // iPad 9): the native H12 read model is baked for 235/236, so
                // use the generic read graph over the socket carrier. H12
                // one-map zero graph, H12 compiler-clone transport and
                // max-write completion acceptance; carrier set validated on a
                // physical A13 redirect device (iPhone12,1 / 24A446).
                // Hybrid subtype 3 remains rejected.
                configured.transientZeroWrite = YES;
                configured.zeroMapCount = 1;
                zero = &kZeroH12;
                configured.cloneArchitecture = "h12";
                configured.writeMaxCompletes = YES;
            }
            break;"""),
    ("    configured.exactCallerProcedureLowPlane =\n"
     "        configured.zeroMapCount == 2 &&\n"
     "        !(hwxCPUSubtype == 5 && legacyGeometry) ? 163 : 165;\n"
     "    KRWUseTemplates(&configured, read, zero);",
     "    configured.exactCallerProcedureLowPlane =\n"
     "        configured.zeroMapCount == 2 &&\n"
     "        !(hwxCPUSubtype == 5 && legacyGeometry) ? 163 : 165;\n"
     "    // The redirected A13 consumer has shifted read-pair slots; its exact\n"
     "    // carrier reloads the caller procedure from plane 163, not 165.\n"
     "    if (hwxCPUSubtype == 3 && redirectGeometry) {\n"
     "        configured.exactCallerProcedureLowPlane = 163;\n"
     "    }\n"
     "    KRWUseTemplates(&configured, read, zero);"),
])

patch("Cyanide/terminus/sources/krw/krw_ane_write.m", [
    ("""    BOOL redirectCompleted = (_target.zeroMapCount == 2 ||
        _target.acceptsCompletedLoad) &&
        !result.exceptionRaised && result.loaded && result.programHandle != 0 &&
        result.numInputs == 7 && result.numOutputs == 1;
    const BOOL s6Completed = _target.hwxCPUSubtype == 6 &&
        _target.writeLowPlane == 93 && !result.exceptionRaised &&
        result.loaded && result.programHandle != 0 &&
        result.numInputs == 7 && result.numOutputs == 1;
    const BOOL confirmedCompleted = _target.acceptsCompletedLoad &&
        !result.exceptionRaised && result.loaded &&
        result.programHandle != 0 && !result.loadError;
    if (!redirectCompleted && !s6Completed &&
        !confirmedCompleted &&
        ![self expectedFailResult:result op:@"write64_max" error:error]) return NO;""",
     """    const BOOL completedShape = !result.exceptionRaised && result.loaded &&
        result.programHandle != 0 && result.numInputs == 7 &&
        result.numOutputs == 1 && !result.loadError;
    BOOL redirectCompleted = _target.zeroMapCount == 2 && completedShape;
    const BOOL s6Completed = _target.hwxCPUSubtype == 6 &&
        _target.writeLowPlane == 93 && completedShape;
    const BOOL a13RedirectCompleted =
        _target.writeMaxCompletes && completedShape;
    const BOOL confirmedCompleted = _target.acceptsCompletedLoad &&
        !result.exceptionRaised && result.loaded &&
        result.programHandle != 0 && !result.loadError;
    if (!redirectCompleted && !s6Completed && !a13RedirectCompleted &&
        !confirmedCompleted &&
        ![self expectedFailResult:result op:@"write64_max" error:error]) return NO;"""),
])

patch("Cyanide/tweaks/font_overwrite.m", [
    ('        case FontOWTargetChinese: return @"/System/Library/PrivateFrameworks/FontServices.framework/CorePrivate/PingFangUI.ttc";',
     '''        case FontOWTargetChinese: {
            NSString *primary = @"/System/Library/PrivateFrameworks/FontServices.framework/CorePrivate/PingFangUI.ttc";
            if (access(primary.fileSystemRepresentation, F_OK) == 0) return primary;
            NSString *alt = @"/System/Library/Fonts/Core/PingFangUI.ttc";
            if (access(alt.fileSystemRepresentation, F_OK) == 0) return alt;
            return primary;
        }'''),
])

lv = [
    ('#import "LogTextView.h"\n#import <CoreText/CoreText.h>',
     '#import "LogTextView.h"\n#import "kexploit/kernel_session.h"\n#import <CoreText/CoreText.h>\n#import <sys/stat.h>\n#import <sys/sysctl.h>'),
    ('        case LaraToolFonts:          return section == 0 ? 2 : section == 1 ? (NSInteger)self.fonts.count + 1 : FontOWTargetCount;',
     '        case LaraToolFonts:          return section == 0 ? 3 : section == 1 ? (NSInteger)self.fonts.count + 1 : FontOWTargetCount;'),
    ('''                } else {
                    c.text = @"↩︎ 一键恢复原字体";
                    c.secondaryText = @"把替换过的字体全部恢复（无需重启）";
                    c.secondaryTextProperties.color = UIColor.secondaryLabelColor;
                    c.image = [UIImage systemImageNamed:@"arrow.counterclockwise.circle.fill"];
                    c.textProperties.color = self.busy ? UIColor.secondaryLabelColor : UIColor.systemRedColor;
                }
                break;''',
     '''                } else if (indexPath.row == 1) {
                    c.text = @"↩︎ 一键恢复原字体";
                    c.secondaryText = @"把替换过的字体全部恢复（无需重启）";
                    c.secondaryTextProperties.color = UIColor.secondaryLabelColor;
                    c.image = [UIImage systemImageNamed:@"arrow.counterclockwise.circle.fill"];
                    c.textProperties.color = self.busy ? UIColor.secondaryLabelColor : UIColor.systemRedColor;
                } else {
                    c.text = @"📤 一键导出日志";
                    c.secondaryText = @"设备信息 + 内核状态 + 字体状态 + 最新日志，合成一个文件分享";
                    c.secondaryTextProperties.color = UIColor.secondaryLabelColor;
                    c.image = [UIImage systemImageNamed:@"square.and.arrow.up.circle.fill"];
                    c.textProperties.color = self.busy ? UIColor.secondaryLabelColor : UIColor.systemOrangeColor;
                }
                break;'''),
    ('''        case LaraToolFonts:
            if (indexPath.section == 0) {
                [self fontsRunAll:(indexPath.row == 0) fontPath:nil];
            } else if (indexPath.section == 1) {''',
     '''        case LaraToolFonts:
            if (indexPath.section == 0) {
                if (indexPath.row == 2) {
                    [self fontsExportLogFromView:[self.tableView cellForRowAtIndexPath:indexPath]];
                    break;
                }
                [self fontsRunAll:(indexPath.row == 0) fontPath:nil];
            } else if (indexPath.section == 1) {'''),
]
patch("Cyanide/LaraViewController.m", lv, allow_multi=False)
print("v4 base patches done")
