from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # directional te-iku completion (`パン買ってきた`/`食べてきた`): the come-back nuance is an
'''
new='''    # transport orthographic variants (`連れて来た`/`持って来る`): 来 is the same くる auxiliary
    # as the hiragana surfaces, but negative/future stems differ (こなかった/くる) — normalize
    # before the positive te-ki collapse so simple te-come keeps the same core-event contract
    text = re.sub(
        r"((?:連れ|持っ)て(?:行って)?)来(ませんでした|なかった|ない|ました|ます|た|る)",
        lambda m: m.group(1) + {
            "ませんでした": "きませんでした",
            "なかった": "こなかった",
            "ない": "こない",
            "ました": "きました",
            "ます": "きます",
            "た": "きた",
            "る": "くる",
        }[m.group(2)],
        text,
    )
    # directional te-iku completion (`パン買ってきた`/`食べてきた`): the come-back nuance is an
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
