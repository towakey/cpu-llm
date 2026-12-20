exec(open('results/probe1017.py').read().split('for write,qs in')[0])
print('neg write',repr(post('昨日保存瓶買ってきませんでした')))
for q in ['昨日保存瓶買ってきませんでしたか？','昨日保存瓶買ってこなかった？','保存瓶買ってこなかった？','昨日保存瓶買わなかった？','昨日保存瓶買った？','一昨日保存瓶買ってこなかった？']:
 print(q,repr(post(q)))
print('corr',repr(post('いや、買った')),srv.experience_index.get('保存瓶'))
print('corr q',repr(post('昨日保存瓶買った？')))
print('coexist')
srv.experience_index.clear();srv.memory_state=None
print('pos',repr(post('昨日伝票書いた')),srv.experience_index.get('伝票'))
print('neg',repr(post('昨日伝票書いてこなかった')),srv.experience_index.get('伝票'))
print('pq',repr(post('昨日伝票書いた？')),'nq',repr(post('昨日伝票書いてこなかった？')),'base neg',repr(post('昨日伝票書かなかった？')))
print('future')
srv.experience_index.clear();srv.memory_state=None
print('fw',repr(post('明日雑穀米買ってきます')),srv.experience_index.get('雑穀米'))
for q in ['明日雑穀米買ってきますか？','明日雑穀米買ってくる？','雑穀米買ってくる？','明日雑穀米買いますか？','明日雑穀米買う？','来週雑穀米買ってくる？']:
 print(q,repr(post(q)))
print('future2')
print('fw2',repr(post('明日昆虫図鑑読んでくる')),srv.experience_index.get('昆虫図鑑'))
for q in ['明日昆虫図鑑読んできますか？','明日昆虫図鑑読んでくる？']:
 print(q,repr(post(q)))
print('cancel',repr(post('やっぱり明日昆虫図鑑読んでくるのやめた')),srv.experience_index.get('昆虫図鑑'))
print('q cancel',repr(post('明日昆虫図鑑読んでくる？')))
print('repeat',repr(post('やっぱり明日昆虫図鑑読んでくるのやめた')))
server.shutdown()
