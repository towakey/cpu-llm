src = open('memory_server.py').read()
# extend the suru-noun loop with して-form keys
old = '''        content = content.replace(noun_hh + "しなかった", noun_kanji + "しなかった")
        content = content.replace(noun_hh + "しない", noun_kanji + "しない")'''
new = '''        content = content.replace(noun_hh + "しなかった", noun_kanji + "しなかった")
        content = content.replace(noun_hh + "しない", noun_kanji + "しない")
        # #1775: して-form keys — te-chain inputs (かいものしてかえった) miss the した/する
        # keys leaving the noun hh → parse None while kanji parses. noun-keyed so the
        # して suru-stem ambiguity does not apply
        content = content.replace(noun_hh + "して", noun_kanji + "して")'''
assert old in src
src = src.replace(old, new)
# およいで te-form
wave = '''    # #1775: およいで→泳いで te-form (chain input およいでかえった)
    content = content.replace("およいで", "泳いで")
'''
marker = '    # #1774: watch-noun+みて keyed conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1775 applied')
