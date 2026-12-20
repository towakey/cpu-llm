exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for x in ['昨日体重58kgだった','いや、59kgだった','昨日体重58kgだった？','昨日体重59kgだった？','昨日身長170cmだった','いや、171cmだった','昨日身長171cmだった？','昨日25メートル泳いだ','いや、50メートルだけ','昨日50メートル泳いだ？']:
 print(repr(x),'=>',repr(post(x)))
print('idx',dict(srv.experience_index))
server.shutdown()
