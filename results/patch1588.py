src = open('memory_server.py').read()
old = '''    "つくえ": "机", "いす": "椅子", "まど": "窓", "かべ": "壁",
}'''
assert src.count(old) == 1
new = '''    "つくえ": "机", "いす": "椅子", "まど": "窓", "かべ": "壁",
    "えいが": "映画", "けーき": "ケーキ", "こうえん": "公園", "がっこう": "学校",
    "しごと": "仕事", "かいしゃ": "会社", "びょういん": "病院", "えき": "駅",
}'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1588')
