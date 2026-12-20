exec(open('results/probe1017.py').read().split('for write,qs in')[0])
import memory_server as srv

def reset():srv.experience_index.clear();srv.memory_state=None
cases={
'kanji':['昨日二十メートル観測台行った','いや、二十五メートル観測台行った','観測台の経験は？'],
'fullwidth':['昨日２０メートル観測台行った','いや、２５メートル観測台行った','観測台の経験は？'],
'heboth':['昨日20メートル観測台へ行った','いや、25メートル観測台へ行った','観測台の経験は？'],
'hemismatch':['昨日20メートル観測台へ行った','いや、25メートル観測台に行った','観測台の経験は？'],
'adjinherit':['昨日母と20メートル観測台行った','いや、25メートル観測台行った','観測台の経験は？'],
'adjwrong':['昨日母と20メートル観測台行った','いや、父と25メートル観測台行った','観測台の経験は？'],
'counttarget':['昨日2回観測台行った','いや、25メートル観測台行った','観測台の経験は？'],
'roundtrip':['昨日20メートル観測台に行ってきた','いや、25メートル観測台行った','観測台の経験は？'],
'roundtripmatch':['昨日20メートル観測台に行ってきた','いや、25メートル観測台に行ってきた','観測台の経験は？'],
}
for name,seq in cases.items():
 reset();print(name,[post(x) for x in seq],srv.experience_index.get('観測台'))
server.shutdown()
