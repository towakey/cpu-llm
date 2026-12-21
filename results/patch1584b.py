src = open('memory_server.py').read()
old = '''        canonical_action = match.group("action")
        for _peel in range(4):
            peeled = None
            for hira, kanji in sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0])):
                if len(canonical_action) > len(hira) and canonical_action.endswith(hira):
                    peeled = canonical_action[:-len(hira)] + kanji
                    break
            if peeled is None:
                if canonical_action in HIRAGANA_DROP_WO_TO_KANJI:
                    peeled = HIRAGANA_DROP_WO_TO_KANJI[canonical_action]
                else:
                    break
            canonical_action = peeled'''
assert src.count(old) == 1
new = '''        # left-to-right longest-match scan: chain-fused actions (`たべてねた` parses through
        # THIS frame with the whole chain as its action) canonicalize every verb layer, while
        # adjunct/quantity/companion segments inside the action (`母と2メートル買った`) never
        # contain table entries and pass through untouched — order fully preserved
        canonical_action = match.group("action")
        scan_out = ""
        scan_pos = 0
        scan_table = sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0]))
        while scan_pos < len(canonical_action):
            scan_hit = None
            for hira, kanji in scan_table:
                if canonical_action.startswith(hira, scan_pos):
                    scan_hit = kanji
                    scan_pos += len(hira)
                    break
            if scan_hit is None:
                scan_hit = canonical_action[scan_pos]
                scan_pos += 1
            scan_out += scan_hit
        canonical_action = scan_out'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1584b')
