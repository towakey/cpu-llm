from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1202 frequency adverb steal。`昨日ときどき泳いだ`のnonsense surface`ときどきを泳いだ`+
# `ときどき映画`junk key corruption——初版strip化はfrequency_leads_rejected pin(game921/1158)の
# deliberate rejection設計に矛盾しrevert。ときどきをfrequency rejection familyに追加し
# sibling(よく/たまに/時々)と同じhonest-Noneへ整合。
import copy as _copy1202
game1202_saved_index = _copy1202.deepcopy(dict(srv.experience_index))
game1202_saved_knowledge = _copy1202.deepcopy(dict(srv.knowledge_index))
game1202_results = []
for game1202_w in (
    "昨日ときどき泳いだ",
    "昨日ときどき映画を見た",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1202_w)
    game1202_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1202_saved_index)
srv.knowledge_index.update(game1202_saved_knowledge)
game1202_ok = all((
    game1202_results[0] == {},
    game1202_results[1] == {},
))
print("game1202_frequency_adverb_ok:", game1202_ok)

'''
marker='#1200 composite/decimal duration。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1200_composite_decimal_duration_ok": game1200_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1202_frequency_adverb_ok": game1202_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1202 inserted')
