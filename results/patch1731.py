src = open('memory_server.py').read()
anchor = '''    # #1730: suru-noun hh — reverse parity gap: hh write stored hh surface verbatim'''
assert src.count(anchor) == 1
wave = '''    # #1731: countdown hh — `しょうがつまであと何にち？` honest-unknown while kanji
    # `正月まであと何日？` answers. keyed on まで/あと so bare nouns are unaffected
    for ev_hh, ev_kanji in (("しょうがつ", "正月"), ("くりすます", "クリスマス"), ("おおみそか", "大晦日"), ("たんじょうび", "誕生日")):
        content = content.replace(ev_hh + "まで", ev_kanji + "まで")
    content = content.replace("あと何にち", "あと何日")
    content = content.replace("あとなんにち", "あと何日")
'''
src = src.replace(anchor, wave + anchor, 1)
open('memory_server.py','w').write(src)
print('patch1731 applied')
