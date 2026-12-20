exec(open('results/probe1017.py').read().split('for write,qs in')[0])
def run(label,seq):
 srv.experience_index.clear();srv.memory_state=None
 print('---',label)
 for x in seq: print(repr(x),'=>',repr(post(x)))
 print('idx',dict(srv.experience_index))
run('adjunct',['昨日確認作業を母と2時間した','いや、3時間した','昨日確認作業を母と3時間した？'])
run('adjunct-input',['昨日確認作業を母と2時間した','いや、母と3時間した','昨日確認作業を母と3時間した？'])
run('adjunct-mismatch',['昨日確認作業を母と2時間した','いや、父と3時間した','昨日確認作業を母と2時間した？'])
run('explicit-time',['昨日確認作業を2時間した','いや、昨日3時間した','昨日確認作業を3時間した？'])
run('wrong-time',['昨日確認作業を2時間した','いや、一昨日3時間した','昨日確認作業を2時間した？'])
run('same-quantity',['昨日確認作業を2時間した','いや、2時間した','昨日確認作業を2時間した？'])
run('nonquantity-target',['昨日確認作業をした','いや、3時間した','昨日確認作業をした？'])
server.shutdown()
