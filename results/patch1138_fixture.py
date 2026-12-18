from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1137 mixed-polarity chain inverse guard。'''
new='''#1138 chain count訂正routing。`映画を3回見て本を読んだ`+`いや、映画を5回見た`で
# occurrence_count_event_partsがchainを`見て本を読んだ`にmisparse(#1129と同根leniency)し訂正が
# 独立write化——count queryが両surfaceを矛盾echo(scan 30-A)。chain writeはEVENT_COUNT_KEY metadataを
# 記録済みでquery re-renderも機能——routingのみのgap。chain-first照合でmetadata更新に正しくrouting。
# 映画/本/雑誌/卵は確立済み。
import copy as _copy1138
game1138_saved_index = _copy1138.deepcopy(dict(srv.experience_index))
game1138_saved_knowledge = _copy1138.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を3回見て本を読んだ")
game1138_corr = post("いや、映画を5回見た")
game1138_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1138_counts = dict(srv.experience_index.get("__counts__", {}))
game1138_countq = post("何回映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を3回見て本を読んだ")
game1138_mismatch = post("いや、雑誌を5回読んだ")
game1138_mismatch_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1138_saved_index)
srv.knowledge_index.update(game1138_saved_knowledge)
game1138_ok = all((
    game1138_corr == "はい。",
    game1138_keys == {"映画": ["昨日映画を3回見て本を読んだ"], "本": ["昨日映画を3回見て本を読んだ"]},
    game1138_counts == {"昨日映画を3回見て本を読んだ": 5},
    "5回見て" in game1138_countq and "3回見て" not in game1138_countq,
    game1138_mismatch_keys == {"映画": ["昨日映画を3回見て本を読んだ"], "本": ["昨日映画を3回見て本を読んだ"], "雑誌": ["雑誌を5回読んだ"]},
))
print("game1138_chain_count_correction_routing_ok:", game1138_ok)

#1137 mixed-polarity chain inverse guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1137_mixed_polarity_chain_inverse_guard_ok": game1137_ok,'''
new3='''    "game1138_chain_count_correction_routing_ok": game1138_ok,
    "game1137_mixed_polarity_chain_inverse_guard_ok": game1137_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1138 inserted')
