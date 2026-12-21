src = open('memory_server.py').read()
old = '''        for hira, kanji in sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0])):
            if hira.endswith(("て", "で")) and len(canonical_action) > len(hira):
                canonical_action = canonical_action.replace(hira, kanji)'''
assert src.count(old) == 1
new = '''        for hira, kanji in sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0])):
            if hira.endswith(("て", "で")) and len(canonical_action) > len(hira):
                canonical_action = canonical_action.replace(hira, kanji)
        # chain tail verb (`食べてねた`): safe only at the te/で clause boundary — a tail
        # table entry preceded by anything else may be a kanji-stem verb's own inflection
        # (読みました is the STANDARD written form, not a chain)
        for hira, kanji in sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0])):
            if canonical_action.endswith(hira) and len(canonical_action) > len(hira):
                tail_pos = len(canonical_action) - len(hira)
                if canonical_action[tail_pos - 1] in ("て", "で"):
                    canonical_action = canonical_action[:tail_pos] + kanji
                    break'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1584d')
