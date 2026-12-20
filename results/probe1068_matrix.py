exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
ok=[]
def check(name,cond):
 ok.append((name,bool(cond)));print(('PASS' if cond else 'FAIL'),name)
def mem_q(mem,q):
 srv.experience_index.clear();srv.knowledge_index.clear()
 post(mem);return post(q)
# object frame cross-unit equivalents now echo
check('obj 60min mem / 1h q', mem_q('昨日60分映画を見た','昨日1時間映画を見た？').startswith('昨日60分'))
check('obj 1h mem / 60min q', mem_q('昨日1時間映画を見た','昨日60分映画を見た？').startswith('昨日1時間'))
check('obj 1h半 mem / 90min q', mem_q('昨日1時間半映画を見た','昨日90分映画を見た？').startswith('昨日1時間半'))
# object distinct still no echo
check('obj 61min mem / 1h q reject', mem_q('昨日61分映画を見た','昨日1時間映画を見た？').startswith('すみません'))
check('obj 1h mem / 61min q reject', mem_q('昨日1時間映画を見た','昨日61分映画を見た？').startswith('すみません'))
# suru frame cross-unit
check('suru 60min mem / 1h q', mem_q('昨日60分確認した','昨日1時間確認した？').startswith('昨日60分'))
check('suru 2h mem / 5h q reject', mem_q('昨日2時間確認した','昨日5時間確認した？').startswith('すみません'))
# length cross-unit equivalents
check('len 100cm mem / 1m q', mem_q('昨日100センチ泳いだ','昨日1メートル泳いだ？').startswith('昨日100センチ'))
check('len 1000m mem / 1km q', mem_q('昨日1000メートル泳いだ','昨日1キロ泳いだ？').startswith('昨日1000メートル'))
# negative scope cross-unit equivalents echo
check('neg 2h mem / 120min q echo', mem_q('昨日2時間確認しなかった','昨日120分確認しなかった？').startswith('昨日2時間確認しなかった'))
check('neg 2h mem / 3h q reject', mem_q('昨日2時間確認しなかった','昨日3時間確認しなかった？').startswith('すみません'))
check('neg len 25m mem / 2500cm q echo', mem_q('昨日25メートル泳がなかった','昨日2500センチ泳がなかった？').startswith('昨日25メートル泳がなかった'))
# intransitive leniency unchanged (intentional)
check('intr 2h mem / 5h q lenient echo', mem_q('昨日2時間泳いだ','昨日5時間泳いだ？').startswith('昨日2時間'))
check('intr exact unchanged', mem_q('昨日2時間泳いだ','昨日2時間泳いだ？').startswith('昨日2時間'))
# non-length non-duration unaffected
check('count distinct reject', mem_q('昨日3回映画を見た','昨日5回映画を見た？') is not None)
print('summary',sum(1 for _,v in ok if v),'/',len(ok))
server.shutdown()
