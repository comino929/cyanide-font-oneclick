#import <Foundation/Foundation.h>
#import <CoreText/CoreText.h>
#import "font_merge.h"

int main(int argc, char **argv)
{
    @autoreleasepool {
        if (argc < 4) {
            fprintf(stderr, "usage: %s <target.ttf|ttc> <source.ttf> <out>\n", argv[0]);
            return 2;
        }
        NSData *target = [NSData dataWithContentsOfFile:@(argv[1])];
        NSData *source = [NSData dataWithContentsOfFile:@(argv[2])];
        if (!target.length || !source.length) {
            fprintf(stderr, "could not read target or source font\n");
            return 2;
        }
        NSString *err = nil, *note = nil;
        NSData *out = fontmerge_adapt(target, source, &err, &note);
        if (!out) {
            fprintf(stderr, "FAIL: %s\n", err.UTF8String ?: "unknown error");
            return 1;
        }
        printf("OK target=%lu source=%lu out=%lu\nnote=%s\n",
               (unsigned long)target.length, (unsigned long)source.length, (unsigned long)out.length,
               note.UTF8String ?: "");
        if (![out writeToFile:@(argv[3]) atomically:YES]) {
            fprintf(stderr, "could not write %s\n", argv[3]);
            return 3;
        }
        // CoreText must actually accept the merged file as a font; fontTools
        // alone does not catch name/table issues that make iOS ignore it.
        NSURL *url = [NSURL fileURLWithPath:@(argv[3])];
        CFArrayRef descriptors = CTFontManagerCreateFontDescriptorsFromURL((__bridge CFURLRef)url);
        CFIndex count = descriptors ? CFArrayGetCount(descriptors) : 0;
        if (count < 1) {
            if (descriptors) CFRelease(descriptors);
            fprintf(stderr, "FAIL: CoreText could not load merged font (%ld descriptors)\n", (long)count);
            return 4;
        }
        CTFontDescriptorRef desc = (CTFontDescriptorRef)CFArrayGetValueAtIndex(descriptors, 0);
        CTFontRef font = CTFontCreateWithFontDescriptor(desc, 12.0, NULL);
        if (!font) {
            CFRelease(descriptors);
            fprintf(stderr, "FAIL: CoreText could not create font from merged font\n");
            return 5;
        }
        CFStringRef family = CTFontCopyFamilyName(font);
        printf("CORETEXT OK descriptors=%ld family=%s\n", (long)count,
               family ? [(__bridge NSString *)family UTF8String] : "?");
        if (family) CFRelease(family);
        CFRelease(font);
        CFRelease(descriptors);
    }
    return 0;
}
