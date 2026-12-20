from pathlib import Path
p = Path('test_server_event_memory.py')
src = p.read_text()
fixture = '''# game1408: movement destination restatement rekey — `昨日計測館に行った` + `いや、図書館に行った`
# rewrote the surface but kept it filed under 計測館 (the intransitive adjunct substitution
# arm was designed for companion/place adjuncts where the key stays valid; movement topics
# ARE the destination, so the substitution vacates the key) — `図書館の経験は？` denied a
# memory that exists (query-side lying) while `計測館の経験は？` echoed a 図書館 event
import copy as _copy1408
game1408_saved_index = _copy1408.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1408_w1 = post("昨日計測館に行った")
game1408_c1 = post("いや、図書館に行った")
game1408_state = srv.experience_index.get("図書館") == ["昨日図書館に行った"] and not srv.experience_index.get("計測館")
game1408_q = post("図書館の経験は？")
game1408_q2 = post("どこに行った？")
srv.experience_index.clear()
game1408_w2 = post("昨日母と泳いだ")
game1408_c2 = post("いや、父と泳いだ")
game1408_companion = srv.experience_index.get("泳ぎ") == ["昨日父と泳いだ"]
srv.experience_index.clear()
srv.experience_index.update(game1408_saved_index)
game1408_ok = all((
    game1408_state,
    "昨日図書館に行った" in game1408_q,
    "図書館" in game1408_q2,
    game1408_companion,
))
assert isinstance(game1408_ok, bool)
print("game1408_movement_destination_rekey_ok:", game1408_ok)

game1228_ok = all(('''
old = 'game1228_ok = all(('
idx = src.find(old)
assert idx > 0
src = src[:idx] + fixture + src[idx+len(old):]
old2 = '    "game1407_surface_memoize_correction_ok": game1407_ok,'
assert old2 in src
src = src.replace(old2, old2 + '\n    "game1408_movement_destination_rekey_ok": game1408_ok,', 1)
compile(src, 'test_server_event_memory.py', 'exec')
p.write_text(src)

p2 = Path('docs/research-log.md')
src2 = p2.read_text()
old3 = '## 2026-12-20 #1407 pure-surface extraction memoization'
assert old3 in src2
entry = '''## 2026-12-20 #1408 movement destination restatement rekey——統合simulation発見のquery-side lying closure

correction-heavy統合simulationで発見: `昨日計測館に行った`+`いや、図書館に行った`はsurface書換え自体動作するが**memoryが計測館keyに残存**——`図書館の経験は？`がmemory存在下でdenial(query-side lying)、`計測館の経験は？`が図書館eventをecho(misleading)の二重corruption。原因: intransitive adjunct substitution arm(`母と`→`父と`用に設計)をmovement destinationが共有するが、companion/placeではkey不変なのに対し**movement topicはdestination自体**——copula arm(line 11454)でdocumented済みのkey vacate問題のrestatament版。pure destination adjunct(topic+に/へ一致)の場合にrekey適用——composite adjunctは保守的に対象外。

## 2026-12-20 #1407 pure-surface extraction memoization'''
src2 = src2.replace(old3, entry, 1)
p2.write_text(src2)

p3 = Path('docs/handover.md')
src3 = p3.read_text()
old4 = '- #1407:'
assert old4 in src3
src3 = src3.replace(old4, '- #1408: movement destination restatement rekey——統合simulation発見のquery-side lying closure\n' + old4, 1)
p3.write_text(src3)
print('docs applied')
