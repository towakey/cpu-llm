src = open('memory_server.py').read()
anchor = '    content = content.replace("ばいとをやすんだ", "バイトを休んだ")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1709: yasumu plan/past parity — kanji 会社を休む予定 parses, hh didn't. keyed on
    # workplace nouns; やすむよてい/やすんだ collide with no negative/compound forms (enumerated)
    for rest_hh, rest_kanji in (("かいしゃ", "会社"), ("がっこう", "学校"), ("ばいと", "バイト"), ("しごと", "仕事")):
        content = content.replace(rest_hh + "やすむよてい", rest_kanji + "を休む予定")
        content = content.replace(rest_hh + "をやすむよてい", rest_kanji + "を休む予定")
    content = content.replace("しごとやすんだ", "仕事を休んだ")
    content = content.replace("しごとをやすんだ", "仕事を休んだ")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1709 applied')
