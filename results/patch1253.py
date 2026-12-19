from pathlib import Path
p = Path('memory_server.py')
s = p.read_text()

# 1. composite registration for 見逃/寝過ご — the suru frame captures them with non-word
# fragment keys (`見逃`/`寝過ご`) unreachable by natural queries (write-ack lying)
anchor = '    "乗り逃しました", "乗り逃した", "読み逃しました", "読み逃した",\n)'
assert s.count(anchor) == 1
addition = (
    '    "乗り逃しました", "乗り逃した", "読み逃しました", "読み逃した",\n'
    '    # 見逃す/寝過ごす fragment-key capture: the suru frame keys non-word `見逃`/`寝過ご`\n'
    '    # (missing the し/ごし continuative) — unreachable by `見逃しの経験は？` while acking.\n'
    '    # composite registration hard-rejects the bare compound; object forms\n'
    '    # (`大事な場面見逃した` → correct object coverage) never concatenate, unaffected\n'
    '    "見逃しました", "見逃した", "寝過ごしました", "寝過ごした",\n)'
)
s = s.replace(anchor, addition, 1)

# 2. occurrence guard for 出遅れ/道迷う — `出遅れた` splits into nonsense `出が遅れた`
# (the exit was late?!), `道迷った` into `道が迷った` (the road wandered?!). both verb
# shapes (ru-verb 遅れる, u-verb 迷う) miss the godan stem+った/りました pattern —
# explicit surfaces in the union below
old_set = '''    for surface in (stem + "った", stem + "りました", stem + "ってない", stem + "っていない")
)'''
assert s.count(old_set) == 1
new_set = '''    for surface in (stem + "った", stem + "りました", stem + "ってない", stem + "っていない")
) | frozenset((
    # 出遅れる (missed the departure timing — high frequency travel verb): the occurrence
    # split `出が遅れた` is nonsense — 出 is the verb stem, never the late subject. ru-verb
    # shape (`遅れた`) does not fit the godan stem+った pattern above — explicit surfaces
    "出遅れた", "出遅れました", "出遅れてない", "出遅れていない",
    "道迷った", "道迷いました", "道迷ってない", "道迷っていない",
))'''
s = s.replace(old_set, new_set, 1)

p.write_text(s)
compile(s, 'x', 'exec')
print('1253 applied')
