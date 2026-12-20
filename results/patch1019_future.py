from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    "連れて行きます", "連れて行く", "連れてきます", "連れてくる", "連れて行ってきます", "連れて行ってくる",
    "持って行きます", "持って行く", "持ってきます", "持ってくる", "持って行ってきます", "持って行ってくる",
)
'''
new='''    "連れて行きます", "連れて行く", "連れてきます", "連れてくる", "連れて行ってきます", "連れて行ってくる",
    "持って行きます", "持って行く", "持ってきます", "持ってくる", "持って行ってきます", "持って行ってくる",
)
# exact directional te-ki plans for the core object verbs (`明日パン買ってくる`). unlike
# positive past these stay exact: the plan is the compound errand, while plain `買う` remains
# a separate weaker query. closed to te-stems whose core future pair is registered above
EVENT_DROP_WO_FUTURE_TEKI_TE = (
    "見て", "食べて", "飲んで", "呑んで", "吸って", "贈って", "読んで", "書いて", "作って", "買って",
    "聞いて", "使って", "洗って", "送って", "出して",
)
EVENT_DROP_WO_FUTURE_ACTIONS = EVENT_DROP_WO_FUTURE_ACTIONS + tuple(
    te + suffix for te in EVENT_DROP_WO_FUTURE_TEKI_TE for suffix in ("きます", "くる")
)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        teki_roundtrip = stem.endswith("てき")
        if teki_roundtrip:
            forms.append(stem[:-len("てき")] + "てくる")
'''
new='''        teki_roundtrip = stem.endswith("き") and stem[:-1].endswith(("て", "で"))
        if teki_roundtrip:
            forms.append(stem[:-1] + "くる")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
