# game1416 (katakana/lap counter registration + 強 approximant) + game1417 (eval boundary) fixtures
from pathlib import Path
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1416 unregistered counter fusion — `2セット泳いだ`→`2セットを泳いだ` nonsense inversion
# (unreachable key + garbled surface). 2丁 proved the count-unit registration path composes
# truthfully; セット/ラウンド/周回/ゲーム join the master quantity core. 強 approximant joins
# the duration strip (same quantity-anchored class as 弱). 周 bare excluded (週間 backtrack),
# レーン/ターン/ピース marginal-artificial residual
game1416_ok = all((
    srv.parse_event_write("昨日2セット泳いだ") == ("泳ぎ", "昨日2セット泳いだ"),
    srv.parse_event_write("昨日2ラウンド泳いだ") == ("泳ぎ", "昨日2ラウンド泳いだ"),
    srv.parse_event_write("昨日3周回走った") == ("走り", "昨日3周回走った"),
    srv.parse_event_write("昨日2ゲーム泳いだ") == ("泳ぎ", "昨日2ゲーム泳いだ"),
    srv.parse_event_write("昨日2時間強泳いだ") == ("泳ぎ", "昨日2時間泳いだ"),
    # pre-existing shapes unaffected
    srv.parse_event_write("昨日2丁泳いだ") == ("泳ぎ", "昨日2丁泳いだ"),
    srv.parse_event_write("昨日2時間弱泳いだ") == ("泳ぎ", "昨日2時間泳いだ"),
    srv.parse_event_write("昨日3回泳いだ") == ("泳ぎ", "昨日3回泳いだ"),
))
print("game1416_counter_registration_ok:", game1416_ok)

#1417 eval-adjective boundary fusion — `昨日の散歩気持ちよかった` keyed under junk compound
# `散歩気持ち` (write-ack lying by unreachable key). compound eval registration splits the
# topic correctly; simple evals (映画/泳ぎ keys) pinned unaffected
import copy as _copy1417
game1417_saved_index = _copy1417.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1417_w1 = post("昨日の散歩気持ちよかった")
game1417_s1 = srv.experience_index.get("散歩") == ["昨日の散歩気持ちよかった"]
srv.experience_index.clear()
game1417_w2 = post("昨日の仕事大変だった")
game1417_s2 = srv.experience_index.get("仕事") == ["昨日の仕事大変だった"]
srv.experience_index.clear()
game1417_w3 = post("昨日の試合すごかった")
game1417_s3 = srv.experience_index.get("試合") == ["昨日の試合すごかった"]
srv.experience_index.clear()
srv.experience_index.update(game1417_saved_index)
game1417_ok = all((
    game1417_s1 and game1417_s2 and game1417_s3,
    game1417_w1 == "はい。" and game1417_w2 == "はい。" and game1417_w3 == "はい。",
    srv.parse_event_write("昨日の散歩気持ちよかった") == ("散歩", "昨日の散歩気持ちよかった"),
    srv.parse_event_write("昨日の仕事大変だった") == ("仕事", "昨日の仕事大変だった"),
    srv.parse_event_write("昨日の映画面白かった") == ("映画", "昨日の映画面白かった"),
    srv.parse_event_write("昨日の泳ぎ楽しかった") == ("泳ぎ", "昨日の泳ぎ楽しかった"),
))
print("game1417_eval_boundary_ok:", game1417_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
import re
m = re.search(r'    "game1415[^"]*": game1415_ok,\n', text)
assert m, "game1415 summary entry missing"
text = text[:m.end()] + '    "game1416_counter_registration_ok": game1416_ok,\n    "game1417_eval_boundary_ok": game1417_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture ok")
