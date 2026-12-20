exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv

def run(label,target,corr):
 srv.experience_index.clear();srv.memory_state=None
 a=post(target);b=post(corr)
 events={k:v for k,v in srv.experience_index.items() if not k.startswith('__')}
 print(label,repr(a),repr(b),events,'counts',srv.experience_index.get('__counts__'))
for args in [
('bare_len_intrans','昨日20メートル泳いだ','いや、十十メートルだけ'),
('bare_len_intrans2','昨日20メートル泳いだ','いや、十十メートルだった'),
('bare_len_object','昨日補修紐を20メートル買った','いや、十十メートルだけ'),
('bare_len_suru','昨日20メートル点検した','いや、十十メートルだけ'),
('bare_len_move','昨日20メートル観測台行った','いや、十十メートルだけ'),
('bare_len_negative','昨日20メートル泳がなかった','いや、十十メートルだけ'),
('objectless_suru_len','昨日確認作業を20メートルした','いや、十十メートルした'),
('bare_count','昨日2回泳いだ','いや、十十回だけ'),
('objectless_count_suru','昨日2回泳いだ','いや、十十回した'),
('objectless_count_yatta','昨日2回泳いだ','いや、十十回やった'),
('topic_count_intrans','昨日2回泳いだ','いや、泳いだのは十十回だけ'),
('topic_count_object','昨日映画を2回見た','いや、映画を見たのは十十回だけ'),
('topic_count_move','昨日2回観測台行った','いや、観測台に行ったのは十十回だけ'),
('topic_count_suru','昨日2回確認した','いや、確認したのは十十回だけ'),
('bare_reduction','昨日5回泳いだ','いや、そのうち十十回違う'),
]:run(*args)
server.shutdown()
