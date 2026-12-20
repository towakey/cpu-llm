from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    "受け取りました", "受け取った", "祝いました", "祝った", "あげました", "あげた",
'''
new='''    "受け取りました", "受け取った", "祝いました", "祝った", "あげました", "あげた",
    "連れました", "連れた", "連れて行きました", "連れて行った", "連れてきました", "連れてきた",
    "連れて行ってきました", "連れて行ってきた",
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if stem in DROP_WO_SURU_STYLE_STEMS or (positive_casual == direct and not stem.endswith("し")):
            casual_negative = stem + "なかった"
        else:
'''
new='''        if stem.endswith("てき") and positive_casual == direct:
            casual_negative = stem[:-1] + "こなかった"
        elif stem in DROP_WO_SURU_STYLE_STEMS or (positive_casual == direct and not stem.endswith("し")):
            casual_negative = stem + "なかった"
        else:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
