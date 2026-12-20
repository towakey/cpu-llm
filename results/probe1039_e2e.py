exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv

def run(label,target,corr):
 srv.experience_index.clear();srv.knowledge_index.clear();srv.memory_state=None
 a=post(target);b=post(corr)
 events={k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
 print(label,repr(a),repr(b),events,'counts',srv.experience_index.get('__counts__'),'facts',dict(srv.knowledge_index))
for args in [
('bare_len_intrans','昨日20メートル泳いだ','いや、十十メートルだけ'),
('objectless_suru_len','昨日確認作業を20メートルした','いや、十十メートルした'),
('bare_count','昨日2回泳いだ','いや、十十回だけ'),
('objectless_count_suru','昨日2回泳いだ','いや、十十回した'),
('topic_count_intrans','昨日2回泳いだ','いや、泳いだのは十十回だけ'),
('topic_count_object','昨日映画を2回見た','いや、映画を見たのは十十回だけ'),
('topic_count_move','昨日2回観測台行った','いや、観測台に行ったのは十十回だけ'),
('topic_count_suru','昨日2回確認した','いや、確認したのは十十回だけ'),
('bare_reduction','昨日5回泳いだ','いや、そのうち十十回違う'),
('valid_topic_count_no_target','昨日2回泳いだ','いや、映画を見たのは5回だけ'),
('valid_bare_len','昨日20メートル泳いだ','いや、25メートルだけ'),
('valid_bare_count','昨日2回泳いだ','いや、5回だけ'),
('valid_zero_count','昨日2回泳いだ','いや、0回だけ'),
]:run(*args)
server.shutdown()
