from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1190 counter 匹 registration。'''
new='''#1191 counter batch registration。`2羽の鳥`/`2頭の犬`/`2台の車`/`2軒の店`/`2隻の船`のfusion junk key——
# 匹と同class。head extraction無退行必須。
import copy as _copy1191
game1191_saved_index = _copy1191.deepcopy(dict(srv.experience_index))
game1191_saved_knowledge = _copy1191.deepcopy(dict(srv.knowledge_index))
game1191_surfaces = {}
for game1191_input, game1191_head in (("昨日2羽の鳥を見た", "鳥"), ("昨日2頭の犬を見た", "犬"), ("昨日2台の車を見た", "車"), ("昨日2軒の店に行った", "店"), ("昨日2隻の船を見た", "船")):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1191_input)
    game1191_surfaces[game1191_input] = (sorted(k for k in srv.experience_index if not k.startswith("__")), list(srv.experience_index.get(game1191_head, [])))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1191_saved_index)
srv.knowledge_index.update(game1191_saved_knowledge)
game1191_ok = all((
    game1191_surfaces["昨日2羽の鳥を見た"] == (["鳥"], ["昨日2羽の鳥を見た"]),
    game1191_surfaces["昨日2頭の犬を見た"] == (["犬"], ["昨日2頭の犬を見た"]),
    game1191_surfaces["昨日2台の車を見た"] == (["車"], ["昨日2台の車を見た"]),
    game1191_surfaces["昨日2軒の店に行った"] == (["店"], ["昨日2軒の店に行った"]),
    game1191_surfaces["昨日2隻の船を見た"] == (["船"], ["昨日2隻の船を見た"]),
))
print("game1191_counter_batch_ok:", game1191_ok)

#1190 counter 匹 registration。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1190_hiki_counter_ok": game1190_ok,'''
new3='''    "game1191_counter_batch_ok": game1191_ok,
    "game1190_hiki_counter_ok": game1190_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1191 inserted')
