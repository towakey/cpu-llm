src = open('memory_server.py').read()
old = '''        # left-to-right longest-match scan: chain-fused actions (`たべてねた` parses through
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
assert src.count(old) == 1
new = '''        # suffix replacement preserves the original quantity/adjunct order inside the
        # action (`母と2メートル買った`): split/reassembly reorders them and the correction
        # machinery misaligns into double-quantity corruption (battery339/340 pins)
        _qa, _qadj, qbase = split_event_action_quantity(match.group("action"))
        if qbase and match.group("action").endswith(qbase):
            canonical_action = match.group("action")[:-len(qbase)] + HIRAGANA_DROP_WO_TO_KANJI.get(qbase, qbase)
        else:
            canonical_action = HIRAGANA_DROP_WO_TO_KANJI.get(match.group("action"), match.group("action"))
        # chain-fused actions (`たべてねた` parses through THIS frame with the whole chain as
        # its action): the non-tail verbs are always te-forms, so replace te-form entries
        # internally. conjugated godan forms (みました等) must NEVER replace internally —
        # they collide with kanji-stem+hiragana-inflection mixed verbs (読みました → 読見ました
        # corruption, battery343 month_has_book/bare_reduced_exact pins)
        for hira, kanji in sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0])):
            if hira.endswith(("て", "で")) and len(canonical_action) > len(hira):
                canonical_action = canonical_action.replace(hira, kanji)'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1584c')
