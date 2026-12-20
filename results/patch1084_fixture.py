from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1083 ずに negative-circumstance chain write。'''
new='''#1084 adjunct付きたり write。`昨日母と泳いだりした`/`昨日計測館で泳いだりした` はadjunctが
# stemとtimeの間に入るとhonest-None rejectだった。tari regexにchain frameと同じadjunct slotを
# 載せ、companion/place compound extractionが無償でcompose。`昨日朝泳いだりした`の朝は
# EVENT_TIME_PATTERN外の時間語issue(夕方/夜と同根)で残件。泳ぎ/母/計測館/確認は確立済み。
import copy as _copy1084
game1084_saved_index = _copy1084.deepcopy(dict(srv.experience_index))
game1084_saved_knowledge = _copy1084.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1084_write = post("昨日母と泳いだりした")
game1084_keys = srv.experience_index.get("泳ぎ") == ["昨日母と泳いだりした"] and srv.experience_index.get("母") == ["昨日母と泳いだりした"]
game1084_recall = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で泳いだりした")
game1084_place = srv.experience_index.get("計測館") == ["昨日計測館で泳いだりした"]
game1084_plain_kept = srv.parse_event_write("昨日泳いだりした") == ("泳ぎ", "昨日泳いだりした")
game1084_suru_kept = srv.parse_event_write("昨日確認したりした") == ("確認", "昨日確認したりした")
game1084_chain_listing_rejected = srv.parse_event_write("昨日泳いだり走ったりした") is None
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1084_saved_index)
srv.knowledge_index.update(game1084_saved_knowledge)
game1084_ok = all((
    game1084_keys, game1084_place, game1084_plain_kept, game1084_suru_kept, game1084_chain_listing_rejected,
    game1084_recall == "昨日母と泳いだりした。",
    game1084_write == "はい。",
))
print("game1084_adjunct_tari_write_ok:", game1084_ok)

#1083 ずに negative-circumstance chain write。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1083_zuni_chain_write_ok": game1083_ok,'''
new3='''    "game1084_adjunct_tari_write_ok": game1084_ok,
    "game1083_zuni_chain_write_ok": game1083_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1084 inserted')
