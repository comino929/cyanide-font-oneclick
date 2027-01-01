#import <Foundation/Foundation.h>

// Adapts `source` to replace the system font `target` (single font or TTC).
// Unlike Cyanide's original adapter:
//  - it merges every character the target can draw but the source lacks from
//    the system font itself (missing characters keep the system look);
//  - it only keeps the source glyphs that the target actually maps, so the
//    output is usually no larger than the system font;
//  - if it still is, it retries with progressively smaller fallback/custom
//    coverage (and without layout tables) until it fits `target.length`.
NSData *fontmerge_adapt(NSData *target, NSData *source, NSString **errorOut, NSString **noteOut);
