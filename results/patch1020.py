from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. negative polarity map additions after base motion negatives
old='''    "泳がなかった": "泳いだ", "泳ぎませんでした": "泳ぎました",
'''
new='''    "泳がなかった": "泳いだ", "泳ぎませんでした": "泳ぎました",
    # manner/directional te-ki negatives (`泳いでこなかった`): exact compound negative claims.
    # like object te-ki negatives they do NOT entail the plain negative (`泳がなかった`) —
    # the positive side is only the structural surrogate for the write-frame reparse
    "走ってこなかった": "走った", "走ってきませんでした": "走りました",
    "歩いてこなかった": "歩いた", "歩いてきませんでした": "歩きました",
    "泳いでこなかった": "泳いだ", "泳いできませんでした": "泳ぎました",
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 2. future action topics additions
old='''    "泳ぐ": "泳ぎ", "泳ぎます": "泳ぎ",
'''
new='''    "泳ぐ": "泳ぎ", "泳ぎます": "泳ぎ",
    # manner/directional te-ki plans (`明日泳いでくる`): exact compound surfaces. plain
    # activity queries stay separate in the yes/no matcher; cancellation can target the
    # compound surface itself
    "走ってくる": "走り", "走ってきます": "走り",
    "歩いてくる": "歩き", "歩いてきます": "歩き",
    "泳いでくる": "泳ぎ", "泳いできます": "泳ぎ",
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 3. positive query guard
old='''        event_teki_positive_forms = teki_negative_core_positive_forms(event_parts[1])
        if event_teki_positive_forms and query_bare not in event_teki_positive_forms:
            return False
'''
new='''        event_teki_positive_forms = teki_negative_core_positive_forms(event_parts[1])
        if event_teki_positive_forms and query_bare not in event_teki_positive_forms:
            return False
        # intransitive manner te-ki negatives (`泳いでこなかった`) are likewise exact:
        # they deny coming-by-that-manner, not the bare activity itself
        if event_parts[1] in ("走ってこなかった", "走ってきませんでした", "歩いてこなかった", "歩いてきませんでした", "泳いでこなかった", "泳いできませんでした"):
            return False
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 4. polarity conflict guard
old='''        negative_parts = object_event_action_parts(topic, negative_event)
        positive_parts = object_event_action_parts(topic, positive_event)
        if negative_parts and positive_parts:
            teki_positive_forms = teki_negative_core_positive_forms(negative_parts[1])
            if teki_positive_forms and positive_parts[1] not in teki_positive_forms:
                continue
'''
new='''        negative_parts = object_event_action_parts(topic, negative_event)
        positive_parts = object_event_action_parts(topic, positive_event)
        if negative_parts and positive_parts:
            teki_positive_forms = teki_negative_core_positive_forms(negative_parts[1])
            if teki_positive_forms and positive_parts[1] not in teki_positive_forms:
                continue
        negative_intransitive_parts = intransitive_event_action_parts(topic, negative_event)
        if negative_intransitive_parts and negative_intransitive_parts[1] in ("走ってこなかった", "走ってきませんでした", "歩いてこなかった", "歩いてきませんでした", "泳いでこなかった", "泳いできませんでした"):
            continue
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 5. suru negative-fragment corruption guard before topic-end-ma guard
old='''        # bare masu-form transitives (`読みました`) otherwise split as topic `読みま` + `した`;
        # a real suru noun ending in bare ま is vanishingly rare compared with that corruption
        if suru and suru.group("action") == "した" and suru.group("topic").endswith("ま"):
            suru = None
'''
new='''        # negative te-ki fragments (`泳いできませんでした`): the place pattern consumes the
        # te-form (`泳いで`) and the leftover negative auxiliary splits as topic `きませんで`
        # + action `した` — a pure verb fragment, never a suru noun. unsupported compound
        # negatives must fall honest-None instead of writing garbage behind an ack
        if suru and suru.group("action") == "した" and suru.group("topic").endswith("ませんで"):
            suru = None
        # bare masu-form transitives (`読みました`) otherwise split as topic `読みま` + `した`;
        # a real suru noun ending in bare ま is vanishingly rare compared with that corruption
        if suru and suru.group("action") == "した" and suru.group("topic").endswith("ま"):
            suru = None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
