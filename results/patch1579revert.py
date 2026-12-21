src = open('memory_server.py').read()
src = src.replace('''            topic = EVENT_TOPIC_ORTHOGRAPHY.get(topic, topic)
            # fullwidth count-first forms''', '''            # fullwidth count-first forms''')
src = src.replace('''            topic = EVENT_TOPIC_ORTHOGRAPHY.get(topic, topic)
            quantity = suru_future.groupdict().get("quantity") or ""''', '''            quantity = suru_future.groupdict().get("quantity") or ""''')
old = '''    "うんどう": "運動", "べんきょう": "勉強", "そうじ": "掃除", "せんたく": "洗濯",
    "りょこう": "旅行", "かいもの": "買い物", "しょくじ": "食事", "りょうり": "料理",
    "かんがえ": "考え",
}'''
assert src.count(old) == 1
src = src.replace(old, '}')
open('memory_server.py','w').write(src)
print('reverted1579')
