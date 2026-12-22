# apply AFTER battery426 completes — work-end phrase-keyed conversions
src = open('memory_server.py').read()
anchor = '    content = content.replace("めがさめた", "目が覚めた")'
addition = anchor + '''
    # #1674: work-end phrases — bare おわった conversion is structurally impossible per
    # the conversion safety theorem (使い終わった-class compounds share the suffix;
    # probe-confirmed junk-write regression in isolated test). noun-phrase keying is
    # the safe class: 仕事/バイト/学校+おわった never prefixes a compound stem
    content = content.replace("しごとおわった", "仕事が終わった")
    content = content.replace("しごとがおわった", "仕事が終わった")
    content = content.replace("ばいとおわった", "バイトが終わった")
    content = content.replace("ばいとがおわった", "バイトが終わった")
    content = content.replace("がっこうおわった", "学校が終わった")
    content = content.replace("がっこうがおわった", "学校が終わった")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1674 applied')
