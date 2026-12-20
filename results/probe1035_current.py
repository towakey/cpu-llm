import sys;sys.path.insert(0,'.')
import memory_server as s
cases=['二十メートル泳いだ','昨日二十メートル泳いだ','百センチ走った','二十メートル買った','昨日二十メートル補修紐を買った','二十メートル確認した','昨日二十メートル測量館に行った','二十メートル測量館行った','二十キロ走った','二十一メートル泳いだ']
for x in cases: print(repr(x),s.parse_event_write(x))
