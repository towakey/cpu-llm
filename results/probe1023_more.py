import sys
exec(open('results/probe1017.py').read().split('for write,qs in')[0])
scen=sys.argv[1]
seqs={
'm_unit':['昨日25m泳いだ','いや、50mだけ','昨日50m泳いだ？','昨日25m泳いだ？'],
'km':['昨日2キロ泳いだ','いや、3キロだけ','昨日3キロ泳いだ？','昨日2キロ泳いだ？'],
'cm':['昨日100センチ走った','いや、200cmだけ','昨日200cm走った？','昨日100センチ走った？'],
'negative':['昨日25メートル泳がなかった','いや、50メートル泳いだ','昨日25メートル泳がなかった？','昨日50メートル泳いだ？'],
'count':['昨日2回走った','いや、3回走った','昨日3回走った？','昨日2回走った？'],
}
for x in seqs[scen]: print(scen,repr(x),'=>',repr(post(x)))
print('idx',dict(srv.experience_index))
server.shutdown()
