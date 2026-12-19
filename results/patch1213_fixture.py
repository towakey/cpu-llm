from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1213 ku-adverb steal batch。`楽しく泳いだ`→junk key`楽しく`+nonsense surface`楽しくを泳いだ`、
# `楽しく映画を見た`→fused junk key`楽しく映画`——未登録く-adverbがobject frameにstealされる
# write-ack lying corruption。早く/速く/強く等はquantity core登録済みでtruthfulのため、
# 感情/様態く-adverb batch(楽しく/嬉しく/悲しく/寂しく/苦しく/悔しく/怖く/忙しく/寒く/暑く/
# 弱く/長く/短く/深く/浅く/高く/優しく/厳しく/暖かく/温かく/涼しく/一瞬)をlexicon拡張で
# verbatim truthful coverage化。`1日中`digit variantはpinned strip(kanji一日中)にparity追加。
# negative sideはmanner scope拒否設計(manner_adverb_negative_rejected pin)に統一——未登録
# adverbはdrop-wo stealでcorruption化していたためreject list拡張でuniform honest-None化。
import copy as _copy1213
game1213_saved_index = _copy1213.deepcopy(dict(srv.experience_index))
game1213_saved_knowledge = _copy1213.deepcopy(dict(srv.knowledge_index))
game1213_results = []
for game1213_w in (
    "昨日楽しく泳いだ",
    "昨日忙しく泳いだ",
    "昨日楽しく映画を見た",
    "昨日弱く泳いだ",
    "昨日1日中泳いだ",
    "昨日よく泳いだ",
    "昨日楽しく泳がなかった",
    "昨日強く泳がなかった",
    "昨日強く確認した",
    "昨日楽しく確認した",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1213_w)
    game1213_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1213_saved_index)
srv.knowledge_index.update(game1213_saved_knowledge)
game1213_ok = all((
    game1213_results[0] == {"泳ぎ": ["昨日楽しく泳いだ"]},
    game1213_results[1] == {"泳ぎ": ["昨日忙しく泳いだ"]},
    game1213_results[2] == {"映画": ["昨日映画を楽しく見た"]},
    game1213_results[3] == {"泳ぎ": ["昨日弱く泳いだ"]},
    game1213_results[4] == {"泳ぎ": ["昨日泳いだ"]},
    game1213_results[5] == {},
    game1213_results[6] == {},
    game1213_results[7] == {},
    game1213_results[8] == {"確認": ["昨日強く確認した"]},
    game1213_results[9] == {"確認": ["昨日楽しく確認した"]},
))
print("game1213_ku_adverb_steal_ok:", game1213_ok)

'''
marker='#1212 activity+ついで fusion guard。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1212_tsuide_fusion_guard_ok": game1212_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1213_ku_adverb_steal_ok": game1213_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1213 inserted')
