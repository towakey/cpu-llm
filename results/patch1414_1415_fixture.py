# game1414 (X-movement compound garble guard) + game1415 (vocative opener strip) fixtures
from pathlib import Path
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1414 X-movement/occurrence bare-compound garbling — `立ち寄った`→`立ちに寄った`/
# `立ち止まった`→`立ちが止まった`/`思い返した`→`思いを返した` nonsense surface write-ack
# lying. exact-concat registration only: real ni-dropped places (`駅寄った`) never
# concatenate into the registered surfaces and stay correct
game1414_ok = all((
    srv.parse_event_write("昨日立ち寄った") is None,
    srv.parse_event_write("昨日立ち寄りました") is None,
    srv.parse_event_write("昨日近寄った") is None,
    srv.parse_event_write("昨日駆け寄った") is None,
    srv.parse_event_write("昨日走り寄った") is None,
    srv.parse_event_write("昨日飛び乗った") is None,
    srv.parse_event_write("昨日立ち止まった") is None,
    srv.parse_event_write("昨日思い返した") is None,
    srv.parse_event_write("昨日駅寄った") == ("駅", "昨日駅に寄った"),
    srv.parse_event_write("昨日台所寄った") == ("台所", "昨日台所に寄った"),
    srv.parse_event_write("昨日コンビニ寄った") == ("コンビニ", "昨日コンビニに寄った"),
))
print("game1414_movement_compound_guard_ok:", game1414_ok)

#1415 vocative opener strip — `ねえ映画見た？`/`あのね映画見た？` comma-less attention
# openers fused into the topic and denied existing memories. comma variants already
# worked (game723 interjection/comma machinery); longest-first alternation keeps
# single-char noun-initial topics (映画) safe — the vocatives are all multi-char
import copy as _copy1415
game1415_saved_index = _copy1415.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日映画を見た")
game1415_q1 = post("ねえ映画見た？")
game1415_q2 = post("ねぇ映画見た？")
game1415_q3 = post("あのね映画見た？")
game1415_q4 = post("なあ映画見た？")
game1415_q5 = post("ねえねえ映画見た？")
game1415_q6 = post("あのー映画見た？")
game1415_q7 = post("えっとね映画見た？")
srv.experience_index.clear()
srv.experience_index.update(game1415_saved_index)
game1415_ok = all((
    "昨日映画を見た" in game1415_q1,
    "昨日映画を見た" in game1415_q2,
    "昨日映画を見た" in game1415_q3,
    "昨日映画を見た" in game1415_q4,
    "昨日映画を見た" in game1415_q5,
    "昨日映画を見た" in game1415_q6,
    "昨日映画を見た" in game1415_q7,
    # noun-initial safety: ね-stem nouns / あ-row topics unaffected — 映画 is the pinned probe
    srv.parse_event_write("昨日映画を見た") is not None,
))
print("game1415_vocative_opener_ok:", game1415_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
import re
m = re.search(r'    "game1413[^"]*": game1413_ok,\n', text)
assert m, "game1413 summary entry missing"
text = text[:m.end()] + '    "game1414_movement_compound_guard_ok": game1414_ok,\n    "game1415_vocative_opener_ok": game1415_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture ok")
