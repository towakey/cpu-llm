# apply AFTER battery429 completes — tool-use/return-home keyed conversions
src = open('memory_server.py').read()
anchor = '    content = content.replace("ほんかりた", "本を借りた")'
addition = anchor + '''
    # #1681: tool-use/return-home keyed — bare つかった was the original negative result
    # (見つかった compound collision), but object-noun+つかった keyed strings are
    # disjoint from every みつかった-class compound by construction. かえった keyed by
    # home nouns — ひきかえった does not contain うちかえった/いえかえった substrings
    for tool_hh, tool_kanji in (("ぱそこん", "パソコン"), ("すまほ", "スマホ"), ("かさ", "傘"), ("たおる", "タオル")):
        content = content.replace(tool_hh + "をつかった", tool_kanji + "を使った")
        content = content.replace(tool_hh + "つかった", tool_kanji + "を使った")
    content = content.replace("うちにかえった", "うちに帰った")
    content = content.replace("うちかえった", "うちに帰った")
    content = content.replace("いえにかえった", "家に帰った")
    content = content.replace("いえかえった", "家に帰った")
    content = content.replace("じっかにかえった", "実家に帰った")
    content = content.replace("じっかかえった", "実家に帰った")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1681 applied')
