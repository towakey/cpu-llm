import sys
sys.path.insert(0,'.')
import memory_server as s
for x in [
 '二十回走った','十二回走った','百回走った','二十回確認した','百回確認した','二十回やった','百回やった',
 '昨日二十回走った','母と二十回確認した','二十回計量暗記した','二十回絵皿を割った','二十回計測館に行った',
]:
 print(repr(x),'=>',s.parse_event_write(x))
print('count vals',[(x,s.count_quantity_value(x)) for x in ['二十回','十二回','百回','二十一回','100回']])
