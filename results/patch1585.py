src = open('memory_server.py').read()
old = '''        "もり": "森", "ほし": "星", "おかし": "お菓子", "たまご": "卵", "ぱん": "パン",
    }'''
assert src.count(old) == 1
new = '''        "もり": "森", "ほし": "星", "おかし": "お菓子", "たまご": "卵", "ぱん": "パン",
        "うた": "歌", "でんわ": "電話", "てがみ": "手紙", "くつ": "靴", "くすり": "薬",
        "つくえ": "机", "いす": "椅子", "まど": "窓", "かべ": "壁",
    }'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1585')
