#import <Foundation/Foundation.h>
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
    }
    return 0;
}
