# #1417: eval-adjective boundary fusion — `昨日の散歩気持ちよかった` keys under junk
# compound `散歩気持ち` (unreachable by any natural query — write-ack lying). the frame
# splits topic+adjective by lexicon suffix match; compound evals (気持ちよかった/大変だった)
# are absent, so the shorter suffix (よかった) matches and fuses the modifier into the
# topic. longest-form registration only — alternation order irrelevant since only the
# full compound matches its own length
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = 'EVAL_ADJ_LEXICON = r"面白かった|'
new = 'EVAL_ADJ_LEXICON = r"気持ちよかった|気持ち良かった|気持ち悪かった|大変だった|すごかった|めんどくさかった|めんどかった|おもしろかった|面白かった|'
assert old in text and new not in text
text = text.replace(old, new, 1)
p.write_text(text)
print("patch ok")
