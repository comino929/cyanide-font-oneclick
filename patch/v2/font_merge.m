//
//  font_merge.m
//  Cyanide one-tap font support (built for the Font One-Click fork).
//
//  Builds a replacement for a system font (single variable/static font or a
//  TrueType collection) from any TrueType-outline source font:
//    - characters the source has (and the system font also maps) come from the
//      source, scaled to the system font's units;
//    - characters the system font maps but the source lacks are copied from
//      the system font itself, i.e. they keep the system look;
//    - source glyphs are only kept for characters the target maps, which keeps
//      the file small; if it is still bigger than the system font, the builder
//      retries with fewer fallback/custom characters and without layout tables.
//

#import "font_merge.h"
#import <math.h>
#import <stdlib.h>

#pragma mark - Bytes

static uint16_t fm_rd16(const uint8_t *p) { return (uint16_t)(p[0] << 8 | p[1]); }
static int16_t  fm_rds16(const uint8_t *p) { return (int16_t)fm_rd16(p); }
static uint32_t fm_rd32(const uint8_t *p) { return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3]; }
static void fm_wr16(uint8_t *p, uint16_t v) { p[0] = v >> 8; p[1] = v & 0xff; }
static void fm_wr32(uint8_t *p, uint32_t v) { p[0] = v >> 24; p[1] = (v >> 16) & 0xff; p[2] = (v >> 8) & 0xff; p[3] = v & 0xff; }
static void fm_ap16(NSMutableData *d, uint16_t v) { uint8_t b[2]; fm_wr16(b, v); [d appendBytes:b length:2]; }
static void fm_ap32(NSMutableData *d, uint32_t v) { uint8_t b[4]; fm_wr32(b, v); [d appendBytes:b length:4]; }

static int16_t fm_clamp16(double v)
{
    long r = lround(v);
    return (int16_t)(r < INT16_MIN ? INT16_MIN : r > INT16_MAX ? INT16_MAX : r);
}

static void fm_scale_fields(NSMutableData *table, const size_t *offsets, size_t count, double f, BOOL unsignedFields)
{
    uint8_t *b = table.mutableBytes;
    for (size_t i = 0; i < count; i++) {
        if (offsets[i] + 2 > table.length) continue;
        if (unsignedFields) {
            long v = lround(fm_rd16(b + offsets[i]) * f);
            fm_wr16(b + offsets[i], (uint16_t)(v < 0 ? 0 : v > 0xFFFF ? 0xFFFF : v));
        } else {
            fm_wr16(b + offsets[i], (uint16_t)fm_clamp16(fm_rds16(b + offsets[i]) * f));
        }
    }
}

#pragma mark - SFNT tables

static uint32_t fm_face_count(NSData *font)
{
    const uint8_t *b = font.bytes;
    if (font.length < 12 || memcmp(b, "ttcf", 4) != 0) return 1;
    uint32_t n = fm_rd32(b + 8);
    return 12 + (size_t)n * 4 <= font.length ? n : 0;
}

static NSMutableDictionary<NSString *, NSData *> *fm_face_tables(NSData *font, uint32_t index, NSString **why)
{
    const uint8_t *b = font.bytes;
    size_t n = font.length;
    if (n < 12) { *why = @"Not a font file."; return nil; }
    size_t base = 0;
    if (memcmp(b, "ttcf", 4) == 0) {
        if (index >= fm_face_count(font)) { *why = @"Empty font collection."; return nil; }
        base = fm_rd32(b + 12 + index * 4);
    }
    if (base + 12 > n) { *why = @"Damaged font."; return nil; }
    uint32_t version = fm_rd32(b + base);
    if (memcmp(b + base, "OTTO", 4) == 0) { *why = @"This font has PostScript (CFF) outlines; only TrueType outlines can be adapted."; return nil; }
    if (version != 0x00010000 && memcmp(b + base, "true", 4) != 0) { *why = @"Not a TrueType font."; return nil; }
    uint16_t numTables = fm_rd16(b + base + 4);
    if (base + 12 + (size_t)numTables * 16 > n) { *why = @"Damaged font."; return nil; }
    NSMutableDictionary *tables = [NSMutableDictionary dictionary];
    for (uint16_t i = 0; i < numTables; i++) {
        const uint8_t *r = b + base + 12 + i * 16;
        uint32_t off = fm_rd32(r + 8), len = fm_rd32(r + 12);
        if ((size_t)off + len > n) { *why = @"Damaged font (a table runs past its end)."; return nil; }
        NSString *tag = [[NSString alloc] initWithBytes:r length:4 encoding:NSASCIIStringEncoding];
        if (tag) tables[tag] = [font subdataWithRange:NSMakeRange(off, len)];
    }
    return tables;
}

// Only the small identity tables of a later TTC face (name/fvar/...); avoids
// copying the big glyph tables of every face in a 232-face collection.
static NSDictionary<NSString *, NSData *> *fm_face_identity(NSData *font, uint32_t index, NSString **why)
{
    const uint8_t *b = font.bytes;
    size_t n = font.length;
    if (n < 12) { *why = @"Not a font file."; return nil; }
    size_t base = 0;
    if (memcmp(b, "ttcf", 4) == 0) {
        if (index >= fm_face_count(font)) { *why = @"Empty font collection."; return nil; }
        base = fm_rd32(b + 12 + index * 4);
    }
    if (base + 12 > n) { *why = @"Damaged font."; return nil; }
    uint16_t numTables = fm_rd16(b + base + 4);
    if (base + 12 + (size_t)numTables * 16 > n) { *why = @"Damaged font."; return nil; }
    NSMutableDictionary *tables = [NSMutableDictionary dictionary];
    NSArray<NSString *> *wanted = @[ @"name", @"fvar", @"avar", @"STAT", @"trak", @"meta" ];
    for (uint16_t i = 0; i < numTables; i++) {
        const uint8_t *r = b + base + 12 + i * 16;
        NSString *tag = [[NSString alloc] initWithBytes:r length:4 encoding:NSASCIIStringEncoding];
        if (!tag || ![wanted containsObject:tag]) continue;
        uint32_t off = fm_rd32(r + 8), len = fm_rd32(r + 12);
        if ((size_t)off + len > n) { *why = @"Damaged font (a table runs past its end)."; return nil; }
        tables[tag] = [font subdataWithRange:NSMakeRange(off, len)];
    }
    return tables;
}

static BOOL fm_glyph_bytes(NSDictionary<NSString *, NSData *> *t, uint32_t gid,
                           const uint8_t **pOut, size_t *lenOut, NSString **why)
{
    NSData *head = t[@"head"], *maxp = t[@"maxp"], *loca = t[@"loca"], *glyf = t[@"glyf"];
    if (head.length < 54 || maxp.length < 6 || !loca || !glyf) { *why = @"Damaged font tables."; return NO; }
    uint16_t numGlyphs = fm_rd16((const uint8_t *)maxp.bytes + 4);
    if (gid >= numGlyphs) { *why = [NSString stringWithFormat:@"Glyph %u out of range.", gid]; return NO; }
    BOOL longLoca = fm_rds16((const uint8_t *)head.bytes + 50) == 1;
    uint64_t start = 0, end = 0;
    if (longLoca) {
        if ((uint64_t)(gid + 2) * 4 > loca.length) { *why = @"The font's glyph index (loca) is too short."; return NO; }
        start = fm_rd32((const uint8_t *)loca.bytes + (size_t)gid * 4);
        end = fm_rd32((const uint8_t *)loca.bytes + (size_t)(gid + 1) * 4);
    } else {
        if ((uint64_t)(gid + 2) * 2 > loca.length) { *why = @"The font's glyph index (loca) is too short."; return NO; }
        start = (uint64_t)fm_rd16((const uint8_t *)loca.bytes + (size_t)gid * 2) * 2;
        end = (uint64_t)fm_rd16((const uint8_t *)loca.bytes + (size_t)(gid + 1) * 2) * 2;
    }
    if (end < start || end > glyf.length) { *why = @"A glyph runs past the end of the glyph table."; return NO; }
    *pOut = (const uint8_t *)glyf.bytes + start;
    *lenOut = (size_t)(end - start);
    return YES;
}

static BOOL fm_metrics(NSDictionary *t, uint32_t gid, uint32_t *advOut, int32_t *lsbOut)
{
    NSData *hhea = t[@"hhea"], *hmtx = t[@"hmtx"];
    if (hhea.length < 36 || !hmtx) return NO;
    uint16_t nMetrics = fm_rd16((const uint8_t *)hhea.bytes + 34);
    if (nMetrics == 0) return NO;
    const uint8_t *m = hmtx.bytes;
    uint32_t adv = 0; int32_t lsb = 0;
    if (gid < nMetrics) {
        size_t o = (size_t)gid * 4;
        if (o + 4 > hmtx.length) return NO;
        adv = fm_rd16(m + o); lsb = fm_rds16(m + o + 2);
    } else {
        size_t lo = (size_t)(nMetrics - 1) * 4;
        size_t o = (size_t)nMetrics * 4 + (size_t)(gid - nMetrics) * 2;
        if (lo + 2 > hmtx.length || o + 2 > hmtx.length) return NO;
        adv = fm_rd16(m + lo); lsb = fm_rds16(m + o);
    }
    if (advOut) *advOut = adv;
    if (lsbOut) *lsbOut = lsb;
    return YES;
}

#pragma mark - Glyph copying

// Re-emits one glyph with its points scaled by f, hinting instructions
// dropped, and composite component glyph numbers remapped through gidMap.
static BOOL fm_emit_glyph(NSDictionary *t, uint32_t gid, double f,
                          NSDictionary<NSNumber *, NSNumber *> *gidMap,
                          NSMutableData *outGlyf, NSString **why)
{
    const uint8_t *p = NULL; size_t len = 0;
    if (!fm_glyph_bytes(t, gid, &p, &len, why)) return NO;
    if (len == 0) return YES;
    if (len < 10) { *why = @"A glyph is damaged."; return NO; }
    int16_t contours = fm_rds16(p);
    if (contours >= 0) {
        size_t q = 10 + (size_t)contours * 2;
        if (q + 2 > len) { *why = @"A glyph is damaged."; return NO; }
        uint16_t points = contours ? fm_rd16(p + 10 + (contours - 1) * 2) + 1 : 0;
        q += 2 + fm_rd16(p + q);
        if (q > len) { *why = @"A glyph is damaged."; return NO; }
        uint8_t *flags = malloc(points ? points : 1);
        int32_t *xs = malloc(sizeof(int32_t) * (points ? points : 1));
        int32_t *ys = malloc(sizeof(int32_t) * (points ? points : 1));
        if (!flags || !xs || !ys) { free(flags); free(xs); free(ys); *why = @"Out of memory."; return NO; }
        BOOL ok = YES;
        for (uint16_t i = 0; i < points && ok; ) {
            if (q >= len) { ok = NO; break; }
            uint8_t fl = p[q++];
            flags[i++] = fl;
            if (fl & 0x08) {
                if (q >= len) { ok = NO; break; }
                for (uint8_t r = p[q++]; r && i < points; r--) flags[i++] = fl;
            }
        }
        int32_t v = 0;
        for (uint16_t i = 0; i < points && ok; i++) {
            if (flags[i] & 0x02) { if (q + 1 > len) { ok = NO; break; } v += (flags[i] & 0x10) ? p[q] : -p[q]; q += 1; }
            else if (!(flags[i] & 0x10)) { if (q + 2 > len) { ok = NO; break; } v += fm_rds16(p + q); q += 2; }
            xs[i] = v;
        }
        v = 0;
        for (uint16_t i = 0; i < points && ok; i++) {
            if (flags[i] & 0x04) { if (q + 1 > len) { ok = NO; break; } v += (flags[i] & 0x20) ? p[q] : -p[q]; q += 1; }
            else if (!(flags[i] & 0x20)) { if (q + 2 > len) { ok = NO; break; } v += fm_rds16(p + q); q += 2; }
            ys[i] = v;
        }
        if (!ok) { free(flags); free(xs); free(ys); *why = @"A glyph outline is damaged."; return NO; }
        int16_t xMin = INT16_MAX, yMin = INT16_MAX, xMax = INT16_MIN, yMax = INT16_MIN;
        for (uint16_t i = 0; i < points; i++) {
            xs[i] = fm_clamp16(xs[i] * f); ys[i] = fm_clamp16(ys[i] * f);
            if (xs[i] < xMin) xMin = (int16_t)xs[i]; if (xs[i] > xMax) xMax = (int16_t)xs[i];
            if (ys[i] < yMin) yMin = (int16_t)ys[i]; if (ys[i] > yMax) yMax = (int16_t)ys[i];
        }
        if (!points) xMin = yMin = xMax = yMax = 0;
        fm_ap16(outGlyf, (uint16_t)contours);
        fm_ap16(outGlyf, (uint16_t)xMin); fm_ap16(outGlyf, (uint16_t)yMin);
        fm_ap16(outGlyf, (uint16_t)xMax); fm_ap16(outGlyf, (uint16_t)yMax);
        [outGlyf appendBytes:p + 10 length:(size_t)contours * 2];
        fm_ap16(outGlyf, 0);                                           // no instructions
        NSMutableData *fl = [NSMutableData data], *xd = [NSMutableData data], *yd = [NSMutableData data];
        int32_t px = 0, py = 0;
        for (uint16_t i = 0; i < points; i++) {
            uint8_t nf = flags[i] & (0x01 | (i == 0 ? 0x40 : 0));
            int32_t dx = xs[i] - px, dy = ys[i] - py;
            px = xs[i]; py = ys[i];
            if (dx == 0) nf |= 0x10;
            else if (dx >= -255 && dx <= 255) { nf |= 0x02 | (dx > 0 ? 0x10 : 0); uint8_t b = (uint8_t)abs(dx); [xd appendBytes:&b length:1]; }
            else fm_ap16(xd, (uint16_t)(int16_t)dx);
            if (dy == 0) nf |= 0x20;
            else if (dy >= -255 && dy <= 255) { nf |= 0x04 | (dy > 0 ? 0x20 : 0); uint8_t b = (uint8_t)abs(dy); [yd appendBytes:&b length:1]; }
            else fm_ap16(yd, (uint16_t)(int16_t)dy);
            [fl appendBytes:&nf length:1];
        }
        [outGlyf appendData:fl]; [outGlyf appendData:xd]; [outGlyf appendData:yd];
        free(flags); free(xs); free(ys);
    } else {
        fm_ap16(outGlyf, (uint16_t)contours);
        for (int i = 0; i < 4; i++) fm_ap16(outGlyf, (uint16_t)fm_clamp16(fm_rds16(p + 2 + i * 2) * f));
        size_t q = 10;
        uint16_t flags;
        do {
            if (q + 4 > len) { *why = @"A composite glyph is damaged."; return NO; }
            flags = fm_rd16(p + q);
            uint16_t oldG = fm_rd16(p + q + 2);
            q += 4;
            uint16_t newG = oldG;
            if (gidMap) {
                NSNumber *mapped = gidMap[@(oldG)];
                if (!mapped) {
                    *why = [NSString stringWithFormat:@"Composite glyph %u needs glyph %u which was not copied.", gid, oldG];
                    return NO;
                }
                newG = (uint16_t)mapped.unsignedIntValue;
            }
            BOOL words = flags & 0x0001, xy = flags & 0x0002;
            int32_t a1, a2;
            if (words) {
                if (q + 4 > len) { *why = @"A composite glyph is damaged."; return NO; }
                a1 = xy ? fm_rds16(p + q) : fm_rd16(p + q);
                a2 = xy ? fm_rds16(p + q + 2) : fm_rd16(p + q + 2);
                q += 4;
            } else {
                if (q + 2 > len) { *why = @"A composite glyph is damaged."; return NO; }
                a1 = xy ? (int8_t)p[q] : p[q];
                a2 = xy ? (int8_t)p[q + 1] : p[q + 1];
                q += 2;
            }
            size_t transform = (flags & 0x0008) ? 2 : (flags & 0x0040) ? 4 : (flags & 0x0080) ? 8 : 0;
            if (q + transform > len) { *why = @"A composite glyph is damaged."; return NO; }
            uint16_t nf = flags & ~0x0100;                              // no instructions
            if (xy) {
                nf |= 0x0001;
                fm_ap16(outGlyf, nf); fm_ap16(outGlyf, newG);
                fm_ap16(outGlyf, (uint16_t)fm_clamp16(a1 * f));
                fm_ap16(outGlyf, (uint16_t)fm_clamp16(a2 * f));
            } else {
                fm_ap16(outGlyf, nf); fm_ap16(outGlyf, newG);
                if (words) { fm_ap16(outGlyf, (uint16_t)a1); fm_ap16(outGlyf, (uint16_t)a2); }
                else { uint8_t b[2] = { (uint8_t)a1, (uint8_t)a2 }; [outGlyf appendBytes:b length:2]; }
            }
            [outGlyf appendBytes:p + q length:transform];
            q += transform;
        } while (flags & 0x0020);
    }
    while (outGlyf.length % 4) { uint8_t z = 0; [outGlyf appendBytes:&z length:1]; }
    return YES;
}

// Adds every glyph reachable through composite components from `used`.
static BOOL fm_expand_closure(NSDictionary *t, NSMutableSet<NSNumber *> *used, NSString **why)
{
    NSMutableSet<NSNumber *> *expanded = [NSMutableSet set];
    NSMutableArray<NSNumber *> *stack = [NSMutableArray arrayWithArray:used.allObjects];
    while (stack.count) {
        NSNumber *gn = stack.lastObject; [stack removeLastObject];
        if ([expanded containsObject:gn]) continue;
        [expanded addObject:gn];
        uint32_t gid = gn.unsignedIntValue;
        const uint8_t *p = NULL; size_t len = 0;
        if (!fm_glyph_bytes(t, gid, &p, &len, why)) return NO;
        if (len < 10 || fm_rds16(p) >= 0) continue;
        size_t q = 10;
        uint16_t flags;
        do {
            if (q + 4 > len) { *why = @"A composite glyph is damaged."; return NO; }
            flags = fm_rd16(p + q);
            uint16_t comp = fm_rd16(p + q + 2);
            q += 4;
            q += (flags & 0x0001) ? 4 : 2;
            if (flags & 0x0008) q += 2;
            else if (flags & 0x0040) q += 4;
            else if (flags & 0x0080) q += 8;
            if (q > len) { *why = @"A composite glyph is damaged."; return NO; }
            NSNumber *cn = @(comp);
            if (![used containsObject:cn]) { [used addObject:cn]; [stack addObject:cn]; }
        } while (flags & 0x0020);
    }
    return YES;
}

#pragma mark - cmap

static NSDictionary<NSNumber *, NSNumber *> *fm_cmap_map(NSData *cmap)
{
    if (cmap.length < 4) return nil;
    const uint8_t *b = cmap.bytes;
    size_t n = cmap.length;
    if (fm_rd16(b) != 0) return nil;
    uint16_t numTables = fm_rd16(b + 2);
    if (4 + (size_t)numTables * 8 > n) return nil;
    const uint8_t *best = NULL; size_t bestLen = 0; int bestScore = -1;
    for (uint16_t i = 0; i < numTables; i++) {
        const uint8_t *r = b + 4 + (size_t)i * 8;
        uint16_t platform = fm_rd16(r), encoding = fm_rd16(r + 2);
        uint32_t off = fm_rd32(r + 4);
        if ((size_t)off + 4 > n) continue;
        uint16_t format = fm_rd16(b + off);
        int score = 0;
        if (platform == 3 && encoding == 10) score = 100;
        else if (platform == 0 && (encoding == 4 || encoding == 6)) score = 95;
        else if (platform == 0) score = 80;
        else if (platform == 3 && encoding == 1) score = 70;
        else if (platform == 3 && encoding == 0) score = 50;
        if (format == 12) score += 10;
        else if (format == 4) score += 5;
        else if (format == 6) score += 2;
        else if (format == 0) score += 1;
        else continue;
        uint32_t len = 0;
        if (format == 12) { if ((size_t)off + 16 <= n) len = fm_rd32(b + off + 4); }
        else if (format == 6) { if ((size_t)off + 10 <= n) len = fm_rd16(b + off + 2); }
        else if (format == 0) { if ((size_t)off + 262 <= n) len = fm_rd16(b + off + 2); }
        else { if ((size_t)off + 6 <= n) len = fm_rd16(b + off + 2); }
        if (!len || (size_t)off + len > n) len = n - off;
        if (score > bestScore) { bestScore = score; best = b + off; bestLen = len; }
    }
    if (!best) return nil;
    NSMutableDictionary<NSNumber *, NSNumber *> *map = [NSMutableDictionary dictionary];
    uint16_t format = fm_rd16(best);
    if (format == 12) {
        if (bestLen < 16) return nil;
        uint32_t nGroups = fm_rd32(best + 12);
        if (16 + (uint64_t)nGroups * 12 > bestLen) return nil;
        for (uint32_t g = 0; g < nGroups; g++) {
            const uint8_t *gr = best + 16 + (size_t)g * 12;
            uint32_t s = fm_rd32(gr), e = fm_rd32(gr + 4), sg = fm_rd32(gr + 8);
            if (e < s || e - s > 200000) continue;
            for (uint32_t cp = s; cp <= e; cp++) {
                uint32_t gid = sg + (cp - s);
                if (gid) map[@(cp)] = @(gid);
                if (cp == 0xFFFFFFFF) break;
            }
        }
    } else if (format == 4) {
        if (bestLen < 14) return nil;
        uint16_t segX2 = fm_rd16(best + 6);
        uint16_t seg = segX2 / 2;
        const uint8_t *endA = best + 14;
        const uint8_t *startA = endA + segX2 + 2;
        const uint8_t *deltaA = startA + segX2;
        const uint8_t *rangeA = deltaA + segX2;
        if ((size_t)(rangeA - best) + segX2 > bestLen) return nil;
        for (uint16_t i = 0; i < seg; i++) {
            uint16_t endC = fm_rd16(endA + i * 2), startC = fm_rd16(startA + i * 2);
            int16_t delta = fm_rds16(deltaA + i * 2);
            uint16_t ro = fm_rd16(rangeA + i * 2);
            if (startC > endC) continue;
            for (uint32_t c = startC; c <= endC; c++) {
                if (c == 0xFFFF) break;
                uint32_t gid;
                if (ro == 0) gid = (uint16_t)(c + delta);
                else {
                    const uint8_t *addr = rangeA + i * 2 + ro + (c - startC) * 2;
                    if (addr + 2 > best + bestLen) continue;
                    uint16_t g = fm_rd16(addr);
                    gid = g ? (uint16_t)(g + delta) : 0;
                }
                if (gid) map[@(c)] = @(gid);
            }
        }
    } else if (format == 6) {
        if (bestLen < 10) return nil;
        uint16_t first = fm_rd16(best + 6), cnt = fm_rd16(best + 8);
        for (uint16_t i = 0; i < cnt; i++) {
            size_t o = 10 + (size_t)i * 2;
            if (o + 2 > bestLen) break;
            uint16_t gid = fm_rd16(best + o);
            if (gid) map[@((uint32_t)first + i)] = @(gid);
        }
    } else if (format == 0) {
        if (bestLen < 262) return nil;
        for (uint16_t i = 0; i < 256; i++) {
            uint8_t gid = best[6 + i];
            if (gid) map[@(i)] = @(gid);
        }
    }
    return map;
}

static NSData *fm_build_format4(NSArray<NSNumber *> *cps, NSArray<NSNumber *> *gids, BOOL *truncatedOut)
{
    NSMutableData *ends = [NSMutableData data], *starts = [NSMutableData data];
    NSMutableData *deltas = [NSMutableData data], *offs = [NSMutableData data], *glyphArr = [NSMutableData data];
    NSUInteger segCount = 1;                                            // sentinel counts
    NSUInteger n = MIN(cps.count, gids.count);
    NSUInteger i = 0;
    while (i < n) {
        uint32_t cp = cps[i].unsignedIntValue;
        if (cp > 0xFFFE) break;
        NSUInteger j = i;
        while (j + 1 < n) {
            uint32_t nc = cps[j + 1].unsignedIntValue;
            if (nc != cps[j].unsignedIntValue + 1 || nc > 0xFFFE) break;
            j++;
        }
        NSUInteger runLen = j - i + 1;
        size_t projected = 16 + (segCount + 1) * 8 + glyphArr.length + runLen * 2;
        if (projected > 65000) { if (truncatedOut) *truncatedOut = YES; break; }
        fm_ap16(ends, (uint16_t)cps[j].unsignedIntValue);
        fm_ap16(starts, (uint16_t)cp);
        fm_ap16(deltas, 0);
        fm_ap16(offs, (uint16_t)(glyphArr.length / 2));                 // placeholder: glyph index
        for (NSUInteger k = i; k <= j; k++) fm_ap16(glyphArr, (uint16_t)gids[k].unsignedIntValue);
        segCount++;
        i = j + 1;
    }
    fm_ap16(ends, 0xFFFF); fm_ap16(starts, 0xFFFF); fm_ap16(deltas, 1); fm_ap16(offs, 0);
    uint16_t *offPtr = (uint16_t *)offs.mutableBytes;
    for (NSUInteger s = 0; s + 1 < segCount; s++) {
        uint16_t gidIdx = offPtr[s];
        offPtr[s] = (uint16_t)((segCount - s) * 2 + (size_t)gidIdx * 2);
    }
    uint16_t segX2 = (uint16_t)(segCount * 2);
    uint16_t searchRange = 1;
    while ((NSUInteger)searchRange * 2 <= segCount) searchRange *= 2;
    searchRange *= 2;
    uint16_t entrySelector = 0;
    for (uint16_t t = (uint16_t)(searchRange / 2); t > 1; t >>= 1) entrySelector++;
    uint16_t rangeShift = (uint16_t)(segX2 - searchRange);
    uint32_t length = 16 + (uint32_t)segCount * 8 + (uint32_t)glyphArr.length;
    if (length > 0xFFFF) { if (truncatedOut) *truncatedOut = YES; return nil; }
    NSMutableData *f4 = [NSMutableData data];
    fm_ap16(f4, 4); fm_ap16(f4, (uint16_t)length); fm_ap16(f4, 0);
    fm_ap16(f4, segX2); fm_ap16(f4, searchRange); fm_ap16(f4, entrySelector); fm_ap16(f4, rangeShift);
    [f4 appendData:ends]; fm_ap16(f4, 0);
    [f4 appendData:starts]; [f4 appendData:deltas]; [f4 appendData:offs]; [f4 appendData:glyphArr];
    return f4;
}

static NSData *fm_build_format12(NSArray<NSNumber *> *cps, NSArray<NSNumber *> *gids)
{
    NSMutableData *groups = [NSMutableData data];
    uint32_t nGroups = 0;
    NSUInteger n = MIN(cps.count, gids.count);
    NSUInteger i = 0;
    while (i < n) {
        uint32_t startCp = cps[i].unsignedIntValue, startGid = gids[i].unsignedIntValue;
        uint32_t endCp = startCp, endGid = startGid;
        NSUInteger j = i + 1;
        while (j < n) {
            uint32_t cp = cps[j].unsignedIntValue, gid = gids[j].unsignedIntValue;
            if (cp != endCp + 1 || gid != endGid + 1) break;
            endCp = cp; endGid = gid;
            j++;
        }
        fm_ap32(groups, startCp); fm_ap32(groups, endCp); fm_ap32(groups, startGid);
        nGroups++;
        i = j;
    }
    NSMutableData *f12 = [NSMutableData data];
    fm_ap16(f12, 12); fm_ap16(f12, 0); fm_ap32(f12, 16 + nGroups * 12); fm_ap32(f12, 0); fm_ap32(f12, nGroups);
    [f12 appendData:groups];
    return f12;
}

static NSData *fm_build_cmap(NSDictionary<NSNumber *, NSNumber *> *map)
{
    NSArray<NSNumber *> *allCps = [map.allKeys sortedArrayUsingSelector:@selector(compare:)];
    NSMutableArray<NSNumber *> *bmpCps = [NSMutableArray array], *bmpGids = [NSMutableArray array];
    NSMutableArray<NSNumber *> *allGids = [NSMutableArray arrayWithCapacity:allCps.count];
    BOOL hasNonBmp = NO;
    for (NSNumber *cpn in allCps) {
        uint32_t cp = cpn.unsignedIntValue;
        NSNumber *g = map[cpn];
        [allGids addObject:g];
        if (cp > 0xFFFF) hasNonBmp = YES;
        if (cp <= 0xFFFE) { [bmpCps addObject:cpn]; [bmpGids addObject:g]; }
    }
    BOOL truncated = NO;
    NSData *f4 = fm_build_format4(bmpCps, bmpGids, &truncated);
    if (!f4) {
        NSMutableArray *shortCps = [NSMutableArray array], *shortGids = [NSMutableArray array];
        for (NSUInteger i = 0; i < bmpCps.count; i++) {
            [shortCps addObject:bmpCps[i]]; [shortGids addObject:bmpGids[i]];
            if (shortCps.count % 512 == 0) {
                NSData *try4 = fm_build_format4(shortCps, shortGids, &truncated);
                if (!try4) { [shortCps removeLastObject]; [shortGids removeLastObject]; break; }
            }
        }
        f4 = fm_build_format4(shortCps, shortGids, &truncated);
        truncated = YES;
    }
    BOOL need12 = hasNonBmp || truncated;
    NSMutableData *out = [NSMutableData data];
    if (!need12) {
        fm_ap16(out, 0); fm_ap16(out, 1);
        fm_ap16(out, 3); fm_ap16(out, 1); fm_ap32(out, 12);
        [out appendData:f4];
        return out;
    }
    NSData *f12 = fm_build_format12(allCps, allGids);
    fm_ap16(out, 0); fm_ap16(out, 2);
    fm_ap16(out, 3); fm_ap16(out, 1); fm_ap32(out, 20);
    fm_ap16(out, 3); fm_ap16(out, 10); fm_ap32(out, 20 + (uint32_t)f4.length);
    [out appendData:f4]; [out appendData:f12];
    return out;
}

#pragma mark - Assembly

static uint32_t fm_checksum(const uint8_t *b, size_t len)
{
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i += 4) {
        uint8_t w[4] = {0};
        memcpy(w, b + i, MIN((size_t)4, len - i));
        sum += fm_rd32(w);
    }
    return sum;
}

static NSData *fm_assemble(NSDictionary<NSString *, NSData *> *tables)
{
    NSArray<NSString *> *tags = [tables.allKeys sortedArrayUsingSelector:@selector(compare:)];
    uint16_t n = (uint16_t)tags.count, entrySel = 0, range = 1;
    while (range * 2 <= n) { range *= 2; entrySel++; }
    NSMutableData *out = [NSMutableData data];
    fm_ap32(out, 0x00010000); fm_ap16(out, n); fm_ap16(out, range * 16); fm_ap16(out, entrySel); fm_ap16(out, n * 16 - range * 16);
    size_t dirAt = out.length;
    [out increaseLengthBy:(size_t)n * 16];
    size_t headAt = 0;
    for (NSUInteger i = 0; i < n; i++) {
        NSData *t = tables[tags[i]];
        size_t at = out.length;
        if ([tags[i] isEqualToString:@"head"]) headAt = at;
        [out appendData:t];
        while (out.length % 4) { uint8_t z = 0; [out appendBytes:&z length:1]; }
        uint8_t *r = (uint8_t *)out.mutableBytes + dirAt + i * 16;
        memcpy(r, tags[i].UTF8String, 4);
        fm_wr32(r + 8, (uint32_t)at); fm_wr32(r + 12, (uint32_t)t.length);
        fm_wr32(r + 4, fm_checksum((uint8_t *)out.mutableBytes + at, t.length));
    }
    if (headAt) {
        uint8_t *b = out.mutableBytes;
        fm_wr32(b + headAt + 8, 0);
        fm_wr32(b + headAt + 8, 0xB1B0AFBA - fm_checksum(b, out.length));
    }
    return out;
}

// Collection whose faces share every identical table object (pointer key), so
// the merged glyph tables are stored once.
static NSData *fm_assemble_collection(NSArray<NSDictionary<NSString *, NSData *> *> *faces)
{
    uint32_t count = (uint32_t)faces.count;
    NSMutableData *out = [NSMutableData data];
    fm_ap32(out, 0x74746366); fm_ap32(out, 0x00010000); fm_ap32(out, count);
    [out increaseLengthBy:(size_t)count * 4];
    NSMutableArray<NSArray<NSString *> *> *tagLists = [NSMutableArray array];
    NSMutableArray<NSNumber *> *dirs = [NSMutableArray array];
    for (uint32_t f = 0; f < count; f++) {
        NSArray<NSString *> *tags = [faces[f].allKeys sortedArrayUsingSelector:@selector(compare:)];
        [tagLists addObject:tags];
        uint16_t n = (uint16_t)tags.count, entrySel = 0, range = 1;
        while (range * 2 <= n) { range *= 2; entrySel++; }
        fm_wr32((uint8_t *)out.mutableBytes + 12 + f * 4, (uint32_t)out.length);
        [dirs addObject:@(out.length)];
        fm_ap32(out, 0x00010000); fm_ap16(out, n); fm_ap16(out, range * 16); fm_ap16(out, entrySel); fm_ap16(out, n * 16 - range * 16);
        [out increaseLengthBy:(size_t)n * 16];
    }
    NSMutableDictionary<NSValue *, NSNumber *> *placed = [NSMutableDictionary dictionary];
    for (uint32_t f = 0; f < count; f++) {
        NSArray<NSString *> *tags = tagLists[f];
        for (NSUInteger i = 0; i < tags.count; i++) {
            NSData *t = faces[f][tags[i]];
            NSValue *key = [NSValue valueWithPointer:(__bridge const void *)t];
            NSNumber *at = placed[key];
            if (!at) {
                at = @(out.length);
                placed[key] = at;
                [out appendData:t];
                while (out.length % 4) { uint8_t z = 0; [out appendBytes:&z length:1]; }
            }
            uint8_t *r = (uint8_t *)out.mutableBytes + dirs[f].unsignedLongValue + 12 + i * 16;
            memcpy(r, tags[i].UTF8String, 4);
            fm_wr32(r + 4, fm_checksum((const uint8_t *)out.bytes + at.unsignedLongValue, t.length));
            fm_wr32(r + 8, at.unsignedIntValue); fm_wr32(r + 12, (uint32_t)t.length);
        }
    }
    return out;
}

#pragma mark - Coverage policies

static BOOL fm_core_cp(uint32_t cp)
{
    return cp < 0x3000
        || (cp >= 0x3000 && cp <= 0x30FF)
        || (cp >= 0x3400 && cp <= 0x9FFF)
        || (cp >= 0xAC00 && cp <= 0xD7AF)
        || (cp >= 0xFF00 && cp <= 0xFFEF);
}

static BOOL fm_src_allowed(uint32_t cp, int tier)
{
    if (tier == 0) return YES;
    if (tier == 1) return fm_core_cp(cp);
    if (tier == 2) return cp < 0x100;
    return cp < 0x80;
}

static BOOL fm_fb_allowed(uint32_t cp, int tier)
{
    if (tier == 0) return YES;
    if (tier == 1) return cp <= 0xFFFF;
    if (tier == 2) return fm_core_cp(cp);
    return NO;
}

static NSData *fm_empty_gvar(NSData *fvar, uint16_t numGlyphs)
{
    if (fvar.length < 12) return nil;
    uint16_t axes = fm_rd16((const uint8_t *)fvar.bytes + 8);
    NSMutableData *gvar = [NSMutableData data];
    uint32_t dataOff = 20 + ((uint32_t)numGlyphs + 1) * 4;
    fm_ap16(gvar, 1); fm_ap16(gvar, 0); fm_ap16(gvar, axes); fm_ap16(gvar, 0);
    fm_ap32(gvar, 20); fm_ap16(gvar, numGlyphs); fm_ap16(gvar, 1); fm_ap32(gvar, dataOff);
    [gvar increaseLengthBy:((size_t)numGlyphs + 1) * 4];
    return gvar;
}

// Builds the shared glyph/metrics/cmap tables of the replacement font, mixing
// the source's glyphs with system-font fallback glyphs for missing characters.
static NSDictionary<NSString *, NSData *> *fm_build_base(NSDictionary<NSString *, NSData *> *t,
                                                          NSDictionary<NSString *, NSData *> *s,
                                                          BOOL keepLayout, int fbTier, int srcTier,
                                                          uint32_t *totalGlyphsOut,
                                                          NSString **errorOut, NSString **noteOut)
{
    NSString *why = nil;
    for (NSString *tag in @[ @"head", @"hhea", @"hmtx", @"maxp", @"glyf", @"loca", @"cmap" ]) {
        if (!s[tag]) { *errorOut = [NSString stringWithFormat:@"The font has no %@ table.", tag]; return nil; }
        if (!t[tag]) { *errorOut = [NSString stringWithFormat:@"The system font has no %@ table.", tag]; return nil; }
    }
    if (s[@"head"].length < 54 || t[@"head"].length < 54 || s[@"maxp"].length < 6 || t[@"maxp"].length < 6) {
        *errorOut = @"Damaged font header."; return nil;
    }
    NSDictionary<NSNumber *, NSNumber *> *tgtMap = fm_cmap_map(t[@"cmap"]);
    NSDictionary<NSNumber *, NSNumber *> *srcMap = fm_cmap_map(s[@"cmap"]);
    if (!tgtMap.count || !srcMap.count) { *errorOut = @"A font has no readable character map."; return nil; }
    uint16_t targetUPM = fm_rd16((const uint8_t *)t[@"head"].bytes + 18);
    uint16_t sourceUPM = fm_rd16((const uint8_t *)s[@"head"].bytes + 18);
    double f = sourceUPM ? (double)targetUPM / sourceUPM : 1;
    BOOL scale = sourceUPM && targetUPM && sourceUPM != targetUPM;
    uint16_t Ns = fm_rd16((const uint8_t *)s[@"maxp"].bytes + 4);
    uint16_t Nt = fm_rd16((const uint8_t *)t[@"maxp"].bytes + 4);
    if (!Ns || !Nt) { *errorOut = @"Damaged font (no glyphs)."; return nil; }

    NSMutableSet<NSNumber *> *usedSrc = [NSMutableSet setWithObject:@(0)];
    NSMutableDictionary<NSNumber *, NSNumber *> *outMap = [NSMutableDictionary dictionary];
    NSMutableSet<NSNumber *> *fbOldGids = [NSMutableSet set];
    NSUInteger customChars = 0, fallbackChars = 0;

    for (NSNumber *cpn in tgtMap) {
        uint32_t cp = cpn.unsignedIntValue;
        NSNumber *tg = tgtMap[cpn];
        NSNumber *sg = srcMap[cpn];
        if (sg && fm_src_allowed(cp, srcTier) && sg.unsignedIntValue > 0 && sg.unsignedIntValue < Ns) {
            outMap[cpn] = sg;
            [usedSrc addObject:sg];
            customChars++;
        } else if (fm_fb_allowed(cp, fbTier) && tg.unsignedIntValue > 0 && tg.unsignedIntValue < Nt) {
            [fbOldGids addObject:tg];
            fallbackChars++;
        }
    }
    if (!fm_expand_closure(s, usedSrc, &why)) { *errorOut = why; return nil; }
    if (!fm_expand_closure(t, fbOldGids, &why)) { *errorOut = why; return nil; }

    NSArray<NSNumber *> *fbSorted = [fbOldGids.allObjects sortedArrayUsingSelector:@selector(compare:)];
    NSMutableDictionary<NSNumber *, NSNumber *> *tgtGidMap = [NSMutableDictionary dictionary];
    for (NSUInteger i = 0; i < fbSorted.count; i++) {
        uint32_t newGid = (uint32_t)Ns + (uint32_t)i;
        if (newGid >= 0xFFFF) { *errorOut = @"Too many glyphs to merge."; return nil; }
        tgtGidMap[fbSorted[i]] = @(newGid);
    }
    for (NSNumber *cpn in tgtMap) {
        if (outMap[cpn]) continue;
        NSNumber *tg = tgtMap[cpn];
        NSNumber *newG = tgtGidMap[tg];
        if (newG) outMap[cpn] = newG;
    }
    uint32_t total = (uint32_t)Ns + (uint32_t)fbSorted.count;
    if (total >= 0xFFFF) { *errorOut = @"Too many glyphs to merge."; return nil; }

    NSMutableData *glyf = [NSMutableData data], *loca = [NSMutableData data];
    fm_ap32(loca, 0);
    for (uint32_t i = 0; i < Ns; i++) {
        if ([usedSrc containsObject:@(i)]) {
            if (!fm_emit_glyph(s, i, scale ? f : 1, nil, glyf, &why)) { *errorOut = why; return nil; }
        }
        fm_ap32(loca, (uint32_t)glyf.length);
    }
    for (NSUInteger i = 0; i < fbSorted.count; i++) {
        uint32_t oldG = fbSorted[i].unsignedIntValue;
        if (!fm_emit_glyph(t, oldG, 1, tgtGidMap, glyf, &why)) { *errorOut = why; return nil; }
        fm_ap32(loca, (uint32_t)glyf.length);
    }
    if (glyf.length == 0) { *errorOut = @"The merged font has no glyph outlines."; return nil; }

    NSMutableData *hmtx = [NSMutableData data];
    for (uint32_t i = 0; i < Ns; i++) {
        uint32_t adv = 0; int32_t lsb = 0;
        if (!fm_metrics(s, i, &adv, &lsb)) { adv = 0; lsb = 0; }
        if (scale) { adv = (uint32_t)lround(adv * f); lsb = fm_clamp16(lsb * f); }
        if (adv > 0xFFFF) adv = 0xFFFF;
        fm_ap16(hmtx, (uint16_t)adv); fm_ap16(hmtx, (uint16_t)fm_clamp16(lsb));
    }
    for (NSNumber *oldG in fbSorted) {
        uint32_t adv = 0; int32_t lsb = 0;
        if (!fm_metrics(t, oldG.unsignedIntValue, &adv, &lsb)) { adv = 0; lsb = 0; }
        if (adv > 0xFFFF) adv = 0xFFFF;
        fm_ap16(hmtx, (uint16_t)adv); fm_ap16(hmtx, (uint16_t)fm_clamp16(lsb));
    }

    NSMutableData *head = [s[@"head"] mutableCopy];
    fm_wr16((uint8_t *)head.mutableBytes + 50, 1);                     // long loca
    if (scale) {
        fm_wr16((uint8_t *)head.mutableBytes + 18, targetUPM);
        const size_t headF[] = { 36, 38, 40, 42 };
        fm_scale_fields(head, headF, 4, f, NO);
    }

    NSMutableData *hhea = [s[@"hhea"] mutableCopy];
    if (hhea.length < 36) [hhea setLength:36];
    if (scale) {
        const size_t hheaS[] = { 4, 6, 8, 12, 14, 16, 22 }, hheaU[] = { 10 };
        fm_scale_fields(hhea, hheaS, 7, f, NO);
        fm_scale_fields(hhea, hheaU, 1, f, YES);
    }
    fm_wr16((uint8_t *)hhea.mutableBytes + 34, (uint16_t)total);       // numberOfHMetrics = all

    NSMutableData *maxp = [s[@"maxp"] mutableCopy];
    if (maxp.length < 32) [maxp setLength:32];
    if (fm_rd32(maxp.bytes) == 0) fm_wr32((uint8_t *)maxp.mutableBytes, 0x00010000);
    fm_wr16((uint8_t *)maxp.mutableBytes + 4, (uint16_t)total);
    if (t[@"maxp"].length >= 32) {
        const uint8_t *tb = t[@"maxp"].bytes;
        uint8_t *mb = maxp.mutableBytes;
        for (size_t off = 6; off <= 30; off += 2) {
            if (off == 22 || off == 26) continue;                      // instruction counts
            uint16_t a = fm_rd16(mb + off), b = fm_rd16(tb + off);
            if (b > a) fm_wr16(mb + off, b);
        }
    }
    fm_wr16((uint8_t *)maxp.mutableBytes + 22, 0);
    fm_wr16((uint8_t *)maxp.mutableBytes + 26, 0);

    NSMutableData *os2 = nil;
    if (s[@"OS/2"]) {
        os2 = [s[@"OS/2"] mutableCopy];
        if (scale && os2.length >= 90) {
            const size_t os2S[] = { 2, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 68, 70, 72, 86, 88 }, os2U[] = { 74, 76 };
            fm_scale_fields(os2, os2S, sizeof(os2S) / sizeof(os2S[0]), f, NO);
            fm_scale_fields(os2, os2U, 2, f, YES);
        }
    }

    NSMutableData *post = [NSMutableData dataWithLength:32];
    if (s[@"post"].length) {
        NSUInteger copyLen = MIN((NSUInteger)32, s[@"post"].length);
        [post replaceBytesInRange:NSMakeRange(0, copyLen) withBytes:s[@"post"].bytes];
    }
    fm_wr32((uint8_t *)post.mutableBytes, 0x00030000);                  // no glyph names

    NSData *cmap = fm_build_cmap(outMap);
    if (!cmap.length) { *errorOut = @"Could not build the character map."; return nil; }

    NSMutableDictionary<NSString *, NSData *> *out = [NSMutableDictionary dictionary];
    out[@"head"] = head; out[@"hhea"] = hhea; out[@"hmtx"] = hmtx; out[@"maxp"] = maxp;
    out[@"glyf"] = glyf; out[@"loca"] = loca; out[@"cmap"] = cmap; out[@"post"] = post;
    if (os2) out[@"OS/2"] = os2;
    if (s[@"gasp"]) out[@"gasp"] = s[@"gasp"]; else if (t[@"gasp"]) out[@"gasp"] = t[@"gasp"];
    if (keepLayout) {
        for (NSString *tag in @[ @"GSUB", @"GDEF" ]) if (s[tag]) out[tag] = s[tag];
        if (!scale && s[@"GPOS"]) out[@"GPOS"] = s[@"GPOS"];
    }
    uint8_t marker[4] = { 0, 1, 0, 0 };
    out[@"CYAN"] = [NSData dataWithBytes:marker length:4];
    *totalGlyphsOut = total;
    if (noteOut) {
        *noteOut = [NSString stringWithFormat:@"%lu custom chars, %lu system-fallback chars, %u glyphs",
                    (unsigned long)customChars, (unsigned long)fallbackChars, total];
    }
    return out;
}

#pragma mark - Entry point

NSData *fontmerge_adapt(NSData *target, NSData *source, NSString **errorOut, NSString **noteOut)
{
    __autoreleasing NSString *e = nil, *n = nil;
    if (!errorOut) errorOut = &e;
    if (!noteOut) noteOut = &n;
    *errorOut = nil; *noteOut = nil;
    if (!target.length || !source.length) { *errorOut = @"Empty font data."; return nil; }
    NSString *why = nil;
    NSDictionary<NSString *, NSData *> *s = fm_face_tables(source, 0, &why);
    if (!s) { *errorOut = why ?: @"Not a TrueType font."; return nil; }
    uint32_t count = fm_face_count(target);
    if (count < 1) { *errorOut = @"System font: empty font collection."; return nil; }
    BOOL collection = memcmp(target.bytes, "ttcf", 4) == 0;
    NSDictionary<NSString *, NSData *> *t0 = fm_face_tables(target, 0, &why);
    if (!t0) { *errorOut = [@"System font: " stringByAppendingString:why ?: @"damaged."]; return nil; }

    const struct { BOOL layout; int fb; int src; } policies[] = {
        { YES, 0, 0 },
        { NO, 0, 0 },
        { NO, 1, 0 },
        { NO, 2, 0 },
        { NO, 2, 1 },
        { NO, 3, 1 },
        { NO, 2, 2 },
        { NO, 3, 3 },
    };
    NSData *best = nil;
    NSString *bestNote = nil;
    for (size_t pi = 0; pi < sizeof(policies) / sizeof(policies[0]); pi++) {
        uint32_t total = 0;
        NSString *bnote = nil, *perr = nil;
        NSDictionary<NSString *, NSData *> *base = fm_build_base(t0, s, policies[pi].layout, policies[pi].fb, policies[pi].src,
                                                                  &total, &perr, &bnote);
        if (!base) {
            if (pi == 0) { *errorOut = perr; return nil; }
            continue;
        }
        NSMutableArray<NSDictionary<NSString *, NSData *> *> *faces = [NSMutableArray array];
        NSMutableDictionary<NSNumber *, NSData *> *gvarCache = [NSMutableDictionary dictionary];
        BOOL okFaces = YES;
        for (uint32_t fi = 0; fi < count; fi++) {
            NSDictionary *tf = fi == 0 ? t0 : fm_face_identity(target, fi, &why);
            if (!tf) { okFaces = NO; why = [@"System font: " stringByAppendingString:why ?: @"damaged."]; break; }
            NSMutableDictionary<NSString *, NSData *> *face = [base mutableCopy];
            for (NSString *tag in @[ @"name", @"fvar", @"avar", @"STAT", @"trak", @"meta" ]) if (tf[tag]) face[tag] = tf[tag];
            if (face[@"fvar"]) {
                if (face[@"fvar"].length < 12) { okFaces = NO; why = @"Damaged fvar table."; break; }
                uint16_t axes = fm_rd16((const uint8_t *)face[@"fvar"].bytes + 8);
                NSData *gv = gvarCache[@(axes)];
                if (!gv) {
                    gv = fm_empty_gvar(face[@"fvar"], (uint16_t)total);
                    if (gv) gvarCache[@(axes)] = gv;
                }
                if (gv) face[@"gvar"] = gv;
            }
            [faces addObject:face];
        }
        if (!okFaces) { *errorOut = why; return nil; }
        NSData *font = collection ? fm_assemble_collection(faces) : fm_assemble(faces[0]);
        if (!font.length) continue;
        NSString *policyNote = [NSString stringWithFormat:@"%@; %@%@", bnote,
                                policies[pi].layout ? @"layout kept" : @"layout dropped",
                                (policies[pi].fb || policies[pi].src) ? @" (reduced coverage to fit)" : @""];
        if (font.length <= target.length) {
            *noteOut = policyNote;
            printf("[FONTMERGE] %s: %lu <= %lu bytes\n", policyNote.UTF8String,
                   (unsigned long)font.length, (unsigned long)target.length);
            return font;
        }
        printf("[FONTMERGE] too large: %s -> %lu > %lu\n", policyNote.UTF8String,
               (unsigned long)font.length, (unsigned long)target.length);
        if (!best || font.length < best.length) { best = font; bestNote = policyNote; }
    }
    *noteOut = bestNote;
    *errorOut = [NSString stringWithFormat:@"自动精简后仍超出系统字体大小（%lu > %lu 字节）。",
                 (unsigned long)best.length, (unsigned long)target.length];
    return nil;
}
