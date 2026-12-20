# #1460: negative manner query false denial — `昨日じっくり泳がなかった` write +
# `昨日泳がなかった？` query denied (scan 1056/1059), and even the VERBATIM query
# `昨日じっくり泳がなかった？` fell to neural fallback. parse_negative_casual_event_query
# has person/aspect strips but no manner strip — mirror the positive path.
# apply ONLY after battery completes
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    probe = re.sub(r"まだ|全然|ぜんぜん|全く|まったく", "", probe)'''
new = '''    probe = re.sub(r"まだ|全然|ぜんぜん|全く|まったく", "", probe)
    # manner adjuncts (#1460): `昨日じっくり泳がなかった？` — the negative path stripped
    # person/aspect adjuncts but not manner, so both the verbatim query and the bare
    # query missed manner-carrying negative memories (false denial lying class —
    # companion-carrying negatives already matched via subset leniency). the manner
    # adjunct is pure nuance in the verbatim surface, same contract as the positive path
    for _mq in sorted(set(EVENT_MANNER_PREFIX_WORDS) | {"ゆっくり", "たくさん", "いっぱい", "ちゃんと", "しっかり", "もっと", "ずっと", "よく", "まず", "めっちゃ", "超", "早く", "遅く", "一瞬"}, key=len, reverse=True):
        probe = re.sub(re.escape(_mq) + r"(?=[^？]{0,15}(?:なかった|ませんでした|てない|ていない)$)", "", probe)'''
assert text.count(old) == 1
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1460 applied")
