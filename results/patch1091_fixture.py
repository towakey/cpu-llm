from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1090 negative nagara chain write。'''
new='''#1091 adjunct substitution correction。`昨日母に手紙を送った`後の`いや、父に手紙を送った`が
# independent write化し訂正対象memoryが生存するcorrection-ack without effect(scan 8でrecipient/
# place/companion全般と確認)を、同object+同actionでadjunctのみ異なる訂正inputをadjunct_replaceとして
# surface rewriteするように。両adjunct非空かつquantity不含に限定——empty/quantified側は意味変更で
# substitutionでない。canonical surfaceのaction segment先頭のold adjunctはstrip必須(連結bug修正)。
# 母/父/手紙/友達/計測館/家は確立済み。
import copy as _copy1091
game1091_saved_index = _copy1091.deepcopy(dict(srv.experience_index))
game1091_saved_knowledge = _copy1091.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に手紙を送った")
game1091_corr = post("いや、父に手紙を送った")
game1091_recip = srv.experience_index.get("手紙") == ["昨日手紙を父に送った"] and srv.experience_index.get("父") == ["昨日手紙を父に送った"] and "母" not in srv.experience_index
game1091_exact = post("昨日父に手紙を送った？")
game1091_recall = post("父の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で映画を見た")
post("いや、家で映画を見た")
game1091_place = srv.experience_index.get("映画") == ["昨日映画を家で見た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と映画を見た")
post("いや、友達と映画を見た")
game1091_companion = srv.experience_index.get("映画") == ["昨日映画を友達と見た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日2時間映画を見た")
post("いや、3時間映画を見た")
game1091_qty_guard = srv.experience_index.get("映画") == ["昨日映画を3時間見た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に手紙を送った")
post("いや、父に手紙を渡した")
game1091_action_guard = srv.experience_index.get("手紙") == ["昨日手紙を母に送った", "手紙を父に渡した"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1091_saved_index)
srv.knowledge_index.update(game1091_saved_knowledge)
game1091_ok = all((
    game1091_recip, game1091_place, game1091_companion, game1091_qty_guard, game1091_action_guard,
    game1091_exact == "昨日手紙を父に送った。",
    game1091_recall == "昨日手紙を父に送った。",
    game1091_corr == "はい。",
))
print("game1091_adjunct_substitution_correction_ok:", game1091_ok)

#1090 negative nagara chain write。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1090_negative_nagara_write_ok": game1090_ok,'''
new3='''    "game1091_adjunct_substitution_correction_ok": game1091_ok,
    "game1090_negative_nagara_write_ok": game1090_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1091 inserted')
