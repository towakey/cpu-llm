exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def correct(base, correction):
 srv.experience_index.clear();srv.knowledge_index.clear()
 post(base)
 return post(correction)
for label,base,corr,topic in [
 ('intrans','昨日3回走った','いや、走らなかった','走り'),
 ('object','昨日3回映画を見た','いや、映画を見なかった','映画'),
 ('movement','昨日3回計測館に行った','いや、計測館に行かなかった','計測館'),
 ('suru','昨日3回確認した','いや、確認しなかった','確認'),
]:
 ack=correct(base,corr)
 print(label,'ack:',ack,'state:',srv.experience_index.get(topic),'counts:',srv.experience_index.get('__counts__',{}))
 print(label,'recall:',post(topic+'の経験は？'))
# negative counted write itself
srv.experience_index.clear();srv.knowledge_index.clear()
print('neg-count write:',post('昨日3回走らなかった'),srv.experience_index.get('走り'))
server.shutdown()
