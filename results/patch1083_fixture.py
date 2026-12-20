from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1082 ながら simultaneous-activity chain write。'''
new='''#1083 ずに negative-circumstance chain write。`昨日映画を見ずに寝た` はhonest-None rejectだった。
# main clause intransitive(寝)をprimary、negated object(映画)をcore compound keyへ。surfaceは
# non-occurrenceをassertしecho verbatimでnegativeが見えるためtruthful。`ずに`はsubordinate negative
# marker専用なのでchain parse reject variant(future/quantity/non-intransitive main)は無条件honest-None——
# general frameへ漏れると`明日映画を見ずに寝る`がplan化するcorruptionを確認済み。
# 映画/母は確立済みfixture noun、寝はEVENT_INTRANSITIVE_ACTION_TOPICS lexicon既出。
import copy as _copy1083
game1083_saved_index = _copy1083.deepcopy(dict(srv.experience_index))
game1083_saved_knowledge = _copy1083.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1083_write = post("昨日映画を見ずに寝た")
game1083_keys = srv.experience_index.get("寝") == ["昨日映画を見ずに寝た"] and srv.experience_index.get("映画") == ["昨日映画を見ずに寝た"]
game1083_recall_obj = post("映画の経験は？")
game1083_exact = post("昨日映画を見ずに寝た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
game1083_future_rejected = post("明日映画を見ずに寝る") != "はい。"
game1083_quantity_rejected = post("昨日3回映画を見ずに寝た") != "はい。"
game1083_nonintrans_rejected = post("昨日映画を見ずに音楽を聞いた") != "はい。"
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1083_saved_index)
srv.knowledge_index.update(game1083_saved_knowledge)
game1083_ok = all((
    game1083_keys, game1083_future_rejected, game1083_quantity_rejected, game1083_nonintrans_rejected,
    game1083_recall_obj == "昨日映画を見ずに寝た。",
    game1083_exact == "昨日映画を見ずに寝た。",
    game1083_write == "はい。",
))
print("game1083_zuni_chain_write_ok:", game1083_ok)

#1082 ながら simultaneous-activity chain write。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1082_nagara_chain_write_ok": game1082_ok,'''
new3='''    "game1083_zuni_chain_write_ok": game1083_ok,
    "game1082_nagara_chain_write_ok": game1082_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1083 inserted')
