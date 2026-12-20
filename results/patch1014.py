from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    "連れました", "連れた", "連れて行きました", "連れて行った", "連れてきました", "連れてきた",
    "連れて行ってきました", "連れて行ってきた",
'''
new='''    "連れました", "連れた", "連れて行きました", "連れて行った", "連れてきました", "連れてきた",
    "連れて行ってきました", "連れて行ってきた",
    "持ちました", "持った", "持って行きました", "持って行った", "持ってきました", "持ってきた",
    "持って行ってきました", "持って行ってきた",
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    # godan っ-te movement stems do not polite-inflect by simple suffix replacement
    # (`入ってきました` -> `入りました`, not impossible `入っました`)
    text = re.sub(r"入ってきました(?=。|$)", "入りました", text)
    text = re.sub(r"帰ってきました(?=。|$)", "帰りました", text)
'''
new='''    # godan っ-te movement stems do not polite-inflect by simple suffix replacement
    # (`入ってきました` -> `入りました`, not impossible `入っました`)
    text = re.sub(r"入ってきました(?=。|$)", "入りました", text)
    text = re.sub(r"帰ってきました(?=。|$)", "帰りました", text)
    text = re.sub(r"持ってきました(?=。|$)", "持ちました", text)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''def transport_compound_chain_parts(parts):
    return bool(parts and parts[2] == "連れて" and parts[1] in ("行った", "行きました", "行かなかった", "行きませんでした"))
'''
new='''def transport_compound_chain_parts(parts):
    return bool(parts and parts[2] in ("連れて", "持って") and parts[1] in ("行った", "行きました", "行かなかった", "行きませんでした"))
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    return bool(action.startswith("連れ") and topic.endswith("病院"))
'''
new='''    return bool((action.startswith("連れ") or action.startswith("持って")) and topic.endswith("病院"))
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
