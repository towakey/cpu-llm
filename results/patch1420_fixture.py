"""#1420 fixture: movement/intransitive bare companion correction replacement"""
from pathlib import Path
import re
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1420 adjunct_fix partial-chain replacement — `昨日母と計測館に行った` + `いや、父と`
# fused `父と母と計測館に行った` (both companions — いや replacement license violated,
# write-ack lying): movement destinations use に/へ outside the chain charset, full
# segmentation failed, fallback prepended. composite chains and pure intransitive pinned
import copy as _copy1420
game1420_saved_index = _copy1420.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日母と計測館に行った")
game1420_mv_ack = post("いや、父と")
game1420_mv_state = srv.experience_index.get("計測館") == ["昨日父と計測館に行った"] and srv.experience_index.get("母") is None
srv.experience_index.clear()
post("昨日母と泳いだ")
game1420_it_ack = post("いや、父と")
game1420_it_state = srv.experience_index.get("泳ぎ") == ["昨日父と泳いだ"] and srv.experience_index.get("母") is None
srv.experience_index.clear()
post("昨日母と家で計測館に行った")
game1420_comp_ack = post("いや、父と")
game1420_comp_state = srv.experience_index.get("計測館") == ["昨日父と家で計測館に行った"]
srv.experience_index.clear()
srv.experience_index.update(game1420_saved_index)
game1420_ok = all((
    game1420_mv_state and game1420_mv_ack == "はい。",
    game1420_it_state and game1420_it_ack == "はい。",
    game1420_comp_state and game1420_comp_ack == "はい。",
))
print("game1420_partial_chain_companion_replace_ok:", game1420_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
m = re.search(r'    "game1419[^"]*": game1419_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1420_partial_chain_companion_replace_ok": game1420_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture inserted")
