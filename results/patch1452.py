# #1452: wh+progressive preemption (`どこで泳いでる？`) — the future wh-scan regex
# captures any る-ending verb, including progressive contractions (`泳いでる` ends in
# る), routing progressive questions to future-plan denial vocabulary while habitual/
# progressive memories exist — same wrong-category misleading family as #1445.
# te/de+る endings are progressive shapes — dictionary forms never end in them
# (marginal overexclusion: ichidan 立てる-type verbs, accepted tradeoff)
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    if whf and whf.group("verb") not in ("する", "やる", "ある", "いる", "行く"):
        return "__scan_all_future_wh__" + whf.group("verb"), True'''
new = '''    if whf and whf.group("verb") not in ("する", "やる", "ある", "いる", "行く") and not re.search(r"(?:てる|でる|ている|でいる|てます|でます|ています|でいます)$", whf.group("verb")):
        return "__scan_all_future_wh__" + whf.group("verb"), True'''
assert old in text, "anchor missing"
assert text.count(old) == 1
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1452 applied")
