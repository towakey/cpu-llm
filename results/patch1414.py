# #1414: X-movement/occurrence bare-compound garbling — `立ち寄った`→`立ちに寄った`,
# `立ち止まった`→`立ちが止まった`, `思い返した`→`思いを返した`. the ni-insertion,
# ga-insertion and drop-wo frames each reconstruct a particle the user never wrote,
# producing nonsense surfaces — write-ack lying. all three frames already consult
# DROP_WO_COMPOUND_GUARD_SET by exact concatenation, so registration is the whole fix.
# real places are unaffected: the guard is exact-concat, and no place noun is a
# masu-stem homograph of these shapes (駅/台所/近く probes stay correct).
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
anchor = '''    "話しかけました", "話しかけた", "呼びかけました", "呼びかけた", "問いかけました", "問いかけた", "問い掛けました", "問い掛けた", "働きかけました", "働きかけた", "しかけました", "しかけた", "乗りかけました", "乗りかけた",
'''
new = anchor + '''    # X-movement/occurrence bare compounds (`立ち寄った`/`駆け寄った`/`近寄った`/`飛び乗った`/
    # `立ち止まった`) — 寄った/乗った are ni-drop movement actions and 止まった an occurrence
    # action, so the bare compound captures into the frame and the surface reconstruction
    # inserts a particle the user never wrote (`立ちに寄った`/`立ちが止まった`) — garbled
    # write-ack lying. 思い返し is the missing high-frequency member of the X-返す family
    # above (`思いを返した` inversion). exact-concat guard only: real ni-dropped places
    # (`駅寄った`/`台所寄った`) never concatenate into these registered surfaces
    "立ち寄りました", "立ち寄った", "近寄りました", "近寄った", "駆け寄りました", "駆け寄った",
    "走り寄りました", "走り寄った", "歩き寄りました", "歩き寄った", "飛び寄りました", "飛び寄った",
    "這い寄りました", "這い寄った", "飛び乗りました", "飛び乗った",
    "立ち止まりました", "立ち止まった", "立ちどまりました", "立ちどまった",
    "思い返しました", "思い返した",
'''
assert anchor in text and new not in text
text = text.replace(anchor, new, 1)
p.write_text(text)
print("patch ok")
