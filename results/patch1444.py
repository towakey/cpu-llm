# #1444: manner+quantity composite intransitive writes (`昨日ゆっくり2時間泳いだ`/
# `昨日2時間ゆっくり泳いだ`) — write-side honest-None coverage gap (scan 992-993).
# degree words live in the quantity slot lexicon, so manner+quantity composites need two
# adjacent quantity units; the frame only allowed one. the canonical surfaces already
# exist via corrections (game1426/1431) — this closes the direct-write asymmetry
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)'''
new = '''    + r"(?P<quantity>" + EVENT_QUANTITY_CORE + r"(?:" + EVENT_QUANTITY_CORE + r")?)?(?P<action>" + "|".join(sorted(EVENT_INTRANSITIVE_ACTION_TOPICS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1444 applied")
