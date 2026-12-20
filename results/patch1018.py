from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # godan っ-te movement stems do not polite-inflect by simple suffix replacement
    # (`入ってきました` -> `入りました`, not impossible `入っました`)
    text = re.sub(r"入ってきました(?=。|$)", "入りました", text)
    text = re.sub(r"帰ってきました(?=。|$)", "帰りました", text)
    text = re.sub(r"持ってきました(?=。|$)", "持ちました", text)
    text = re.sub(r"(?<!行っ)てきました(?=。|$)", "ました", text)
'''
new='''    # godan っ-te movement stems do not polite-inflect by simple suffix replacement
    # (`入ってきました` -> `入りました`, not impossible `入っました`)
    text = re.sub(r"入ってきました(?=。|$)", "入りました", text)
    text = re.sub(r"帰ってきました(?=。|$)", "帰りました", text)
    text = re.sub(r"持ってきました(?=。|$)", "持ちました", text)
    # godan sound-change te-ki polite (`買って/読んで/書いて/泳いで/話してきました`) cannot
    # polite-inflect mechanically: the te-form loses the dictionary-final consonant. collapse
    # to the unambiguous casual past instead (`買った/読んだ/書いた/泳いだ/話した`) — same
    # nuance-loss contract as casual てきた. `行ってきました` stays movement-owned round-trip
    text = re.sub(r"(?<!行)ってきました(?=。|$)", "った", text)
    text = re.sub(r"んできました(?=。|$)", "んだ", text)
    text = re.sub(r"いてきました(?=。|$)", "いた", text)
    text = re.sub(r"いできました(?=。|$)", "いだ", text)
    text = re.sub(r"してきました(?=。|$)", "した", text)
    text = re.sub(r"(?<!行っ)てきました(?=。|$)", "ました", text)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
