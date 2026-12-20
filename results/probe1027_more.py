exec(open('results/probe1017.py').read().split('for write,qs in')[0])
def run(label,seq):
 srv.experience_index.clear();srv.memory_state=None
 print('---',label)
 for x in seq: print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
run('suru-explicit',['昨日確認作業を2時間した','いや、確認作業を3時間した','昨日確認作業を3時間した？','昨日確認作業を2時間した？'])
run('suru-bare',['昨日確認作業を2時間した','いや、3時間だけ','昨日確認作業を3時間した？'])
run('suru-wrong-action',['昨日確認作業を2時間した','いや、3時間歩いた','昨日確認作業を2時間した？'])
run('suru-polite',['昨日確認作業を2時間しました','いや、3時間しました','昨日確認作業を3時間しました？'])
server.shutdown()
