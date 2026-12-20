exec(open('results/probe1017.py').read().split('for write,qs in')[0])
def run(label,seq):
 srv.experience_index.clear();srv.memory_state=None
 print('---',label)
 for x in seq: print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
run('movement-duration',['昨日検査場まで2時間歩いた','いや、3時間歩いた','昨日検査場まで3時間歩いた？','昨日検査場まで2時間歩いた？'])
run('movement-objectless-time',['昨日検査場まで2時間歩いた','いや、昨日3時間歩いた','昨日検査場まで3時間歩いた？'])
run('suru-duration',['昨日確認作業を2時間した','いや、3時間した','昨日確認作業を3時間した？','昨日確認作業を2時間した？'])
server.shutdown()
