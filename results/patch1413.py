# #1413: try-form てみた/でみた strip — same entailment contract as てきた/ておいた:
# the trial nuance is an adjunct; the core action did occur. closes write honest-None
# gap (intransitive/movement) + correction pairing corruption (aspect surface blocked
# action matching) + query exact-form denial — all through one normalization.
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
anchor = '''    text = re.sub(r"んできた(?=。|$)", "んだ", text)
'''
new = anchor + '''    # try-form てみた/でみた (`読んでみた`/`泳いでみた`): the trial nuance does not matter
    # to day-level memory — the action did occur (same entailment contract as てきた/
    # ておいた). voiced で-variants need the same sound-change collapse as んできた;
    # generic てみた→た lands right for っ/い/し-stems and ichidan alike because the
    # te-stem remnant carries the consonant. negative/future/conditional forms stay
    # untouched: `みなかった`/`みる`/`みたら` do not entail the plain event
    text = re.sub(r"んでみました(?=。|$)", "んだ", text)
    text = re.sub(r"いでみました(?=。|$)", "いだ", text)
    text = re.sub(r"んでみた(?=。|$)", "んだ", text)
    text = re.sub(r"いでみた(?=。|$)", "いだ", text)
    text = re.sub(r"てみました(?=。|$)", "ました", text)
    text = re.sub(r"てみた(?=。|$)", "た", text)
'''
assert anchor in text and new not in text
text = text.replace(anchor, new, 1)
p.write_text(text)
print("patch ok")
