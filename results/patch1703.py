src = open('memory_server.py').read()
anchor = '    content = content.replace("くうこうにいった", "空港に行った")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1703: absence keying — 休む object-keyed (会社/学校を休んだ), zero collision class
    content = content.replace("かいしゃやすんだ", "会社を休んだ")
    content = content.replace("かいしゃをやすんだ", "会社を休んだ")
    content = content.replace("がっこうやすんだ", "学校を休んだ")
    content = content.replace("がっこうをやすんだ", "学校を休んだ")
    content = content.replace("ばいとやすんだ", "バイトを休んだ")
    content = content.replace("ばいとをやすんだ", "バイトを休んだ")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1703 applied')
