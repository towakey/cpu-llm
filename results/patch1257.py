from pathlib import Path
p = Path('memory_server.py')
s = p.read_text()
anchor = '''for redo_topic, redo_stem in (("読み", "読み"), ("聞き", "聞き")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[redo_stem + "返した"] = redo_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[redo_stem + "返しました"] = redo_topic
'''
assert s.count(anchor) == 1
addition = anchor + '''# す-verb fragment-key coverage (`昨日過ごした`/`昨日引っ越した`): the suru-capture keys
# non-word fragments `過ご`/`引っ越` (missing the continuative し) — unreachable even by
# `過ごしの経験は？` while acking (write-ack lying, same class as #1247/#1253). time-spending
# 過ごす is very high frequency in objectless use (`家で過ごした`/`母と過ごした` — adjunct
# variants compose free). intransitive registration keys the continuative stem like
# 落ち込み/寝つき — the unstated-object semantics is exactly time/moving itself
for su_topic, su_stem in (("過ごし", "過ご"), ("引っ越し", "引っ越")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[su_stem + "した"] = su_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[su_stem + "しました"] = su_topic
'''
s = s.replace(anchor, addition, 1)
p.write_text(s)
compile(s, 'x', 'exec')
print('1257 applied')
