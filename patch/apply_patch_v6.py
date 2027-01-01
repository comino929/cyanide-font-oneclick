#!/usr/bin/env python3
"""v6: treat iPad 9 (iPad12,1 / iPad12,2) as A13 so Cyanide uses the 39-bit A13 Legacy SpringBoard session instead of the Duo session."""
import pathlib, sys

root = pathlib.Path(sys.argv[1])

def patch(rel, pairs):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit(f"{rel}: pattern count {c} for:\n{old[:160]}")
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")
    print("patched", rel)

patch("Cyanide/kexploit/terminus_backend.m", [(
"""static bool TerminusIsA13Machine(NSString *machine)
{
    return [machine isEqualToString:@"iPhone12,1"] ||
           [machine isEqualToString:@"iPhone12,3"] ||
           [machine isEqualToString:@"iPhone12,5"] ||
           [machine isEqualToString:@"iPhone12,8"];
}""",
"""static bool TerminusIsA13Machine(NSString *machine)
{
    return [machine isEqualToString:@"iPhone12,1"] ||
           [machine isEqualToString:@"iPhone12,3"] ||
           [machine isEqualToString:@"iPhone12,5"] ||
           [machine isEqualToString:@"iPhone12,8"] ||
           [machine isEqualToString:@"iPad12,1"] ||
           [machine isEqualToString:@"iPad12,2"];
}""")])

patch("Cyanide/kexploit/terminus_a13_legacy.m", [(
"""    return strcmp(machine, "iPhone12,1") == 0 ||
           strcmp(machine, "iPhone12,3") == 0 ||
           strcmp(machine, "iPhone12,5") == 0 ||
           strcmp(machine, "iPhone12,8") == 0;""",
"""    return strcmp(machine, "iPhone12,1") == 0 ||
           strcmp(machine, "iPhone12,3") == 0 ||
           strcmp(machine, "iPhone12,5") == 0 ||
           strcmp(machine, "iPhone12,8") == 0 ||
           strcmp(machine, "iPad12,1") == 0 ||
           strcmp(machine, "iPad12,2") == 0;""")])

patch("Cyanide/terminus/sources/krw/offsets_24a94425.h", [(
"""        case KRWDuoRemoteCallTarget24A446A13:
        case KRWDuoRemoteCallTarget24A446A13Pro:
        case KRWDuoRemoteCallTarget24A446A13_8:
        /* FULL-MATRIX-A13 begin */
        case KRWDuoRemoteCallTarget24B115A13iPhone12_1:
        case KRWDuoRemoteCallTarget24B115A13iPhone12_3:
        case KRWDuoRemoteCallTarget24B115A13iPhone12_8:
        /* FULL-MATRIX-A13 end */
            return 1;""",
"""        case KRWDuoRemoteCallTarget24A446A13:
        case KRWDuoRemoteCallTarget24A446A13Pro:
        case KRWDuoRemoteCallTarget24A446A13_8:
        /* FULL-MATRIX-A13 begin */
        case KRWDuoRemoteCallTarget24B115A13iPhone12_1:
        case KRWDuoRemoteCallTarget24B115A13iPhone12_3:
        case KRWDuoRemoteCallTarget24B115A13iPhone12_8:
        /* FULL-MATRIX-A13 end */
        // iPad (9th generation), A13: 39-bit Legacy RemoteCall targets.
        case KRWDuoRemoteCallTarget24A435iPad12_1:
        case KRWDuoRemoteCallTarget24A446iPad12_1:
        case KRWDuoRemoteCallTarget24B115iPad12_1:
        case KRWDuoRemoteCallTarget24B156iPad12_1:
            return 1;""")])
print("v6 done")
