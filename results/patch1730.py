src = open('memory_server.py').read()
anchor = '''    # #1727: copula-form correction hh — `いや、すしだった` deleted the original without'''
assert src.count(anchor) == 1
wave = '''    # #1730: suru-noun hh — reverse parity gap: hh write stored hh surface verbatim
    # (truthful), but kanji query then missed. canonicalize noun script, structure preserved
    # (買い物した — no を insertion, matching kanji verbatim design). longer-first for 大掃除
    content = content.replace("おおそうじした", "大掃除した")
    content = content.replace("おおそうじする", "大掃除する")
    for noun_hh, noun_kanji in (
        ("かいもの", "買い物"), ("べんきょう", "勉強"), ("そうじ", "掃除"),
        ("りょこう", "旅行"), ("うんどう", "運動"), ("りょり", "料理"),
        ("せんたく", "洗濯"), ("かいけい", "会計"),
    ):
        content = content.replace(noun_hh + "した", noun_kanji + "した")
        content = content.replace(noun_hh + "をした", noun_kanji + "をした")
        content = content.replace(noun_hh + "する", noun_kanji + "する")
        content = content.replace(noun_hh + "をする", noun_kanji + "をする")
        content = content.replace(noun_hh + "しなかった", noun_kanji + "しなかった")
        content = content.replace(noun_hh + "しない", noun_kanji + "しない")
'''
src = src.replace(anchor, wave + anchor, 1)
open('memory_server.py','w').write(src)
print('patch1730 applied')
