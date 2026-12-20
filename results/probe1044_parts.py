import sys,os,tempfile
sys.path.insert(0,'.')
tmp=tempfile.mkdtemp();os.environ['MEMORY_PATH']=tmp+'/memory.pt';os.environ['KNOWLEDGE_PATH']=tmp+'/knowledge.json';os.environ['EXPERIENCE_PATH']=tmp+'/experience.jsonl';os.environ['EXPERIENCE_INDEX_PATH']=tmp+'/index.json';os.environ['IMPORTANCE_PATH']=tmp+'/importance.json'
import memory_server as srv
for topic,event in [
 ('否測台','昨日2時間否測台に行かなかった'),
 ('否測台','昨日母と2時間否測台に行かなかった'),
 ('否測台','昨日2時間否測台へ行かなかった'),
 ('否測台','昨日30分否測台に行かなかった'),
 ('否測台','昨日20メートル否測台に行かなかった'),
 ('否測台','昨日2時間否測台に行きませんでした'),
]:
 print(topic,event,'movement',srv.movement_event_action_parts(topic,event),'intrans',srv.intransitive_event_action_parts(topic,event),'split',srv.split_event_action_quantity((srv.movement_event_action_parts(topic,event) or ('',''))[0] if srv.movement_event_action_parts(topic,event) else None))
 print(' replace3h',srv.duration_replaced_event_text(topic,event,'3時間'),'replace30m',srv.duration_replaced_event_text(topic,event,'30分'))
for text in ['3時間否測台行かなかった','昨日3時間否測台行かなかった','母と3時間否測台行かなかった','3時間否測台に行かなかった','30分否測台行かなかった','20メートル否測台行かなかった','3時間否測台行きませんでした']:
 print('parse',text,srv.parse_event_write(text), 'disc',srv.parse_event_write_discourse(text))
