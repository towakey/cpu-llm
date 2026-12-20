# #1445: progressive query の-variant (`泳いでるの？`) — the ownership-preemption guard
# (progressive aspect is never a future plan) required optional か then the question
# mark; the natural の-nominalizer variant fell through to the plan matcher, which
# captured でる as a future verb and denied with plan vocabulary while habitual/
# progressive memories existed — a wrong-category misleading denial
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    if re.search(r"(?:てる|ている|てます|ています|でる|でいる|でます|でいます|してる|している)(?:か)?[?？]?$", content):
        return None'''
new = '''    if re.search(r"(?:てる|ている|てます|ています|でる|でいる|でます|でいます|してる|している)(?:の)?(?:か)?[?？]?$", content):
        return None'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1445 applied")
