exec(open('results/probe1017.py').read().split('for write,qs in')[0])
seq=[
 '昨日25メートル泳いだ','いや、50メートルだけ','昨日25メートル泳いだ？','昨日50メートル泳いだ？','50メートル泳いだ？',
]
for x in seq: print('A',repr(x),'=>',repr(post(x)))
srv.experience_index.clear(); srv.save_experience_index(srv.experience_index) if hasattr(srv,'save_experience_index') else None
seq=[
 '昨日25メートル泳いだ','いや、50メートルだった','昨日50メートル泳いだ？',
]
for x in seq: print('B',repr(x),'=>',repr(post(x)))
srv.experience_index.clear(); srv.save_experience_index(srv.experience_index) if hasattr(srv,'save_experience_index') else None
seq=[
 '昨日25メートル泳いだ','いや、50メートル泳いだ','昨日50メートル泳いだ？','昨日25メートル泳いだ？','50メートル泳いだ？',
]
for x in seq: print('C',repr(x),'=>',repr(post(x)))
srv.experience_index.clear(); srv.save_experience_index(srv.experience_index) if hasattr(srv,'save_experience_index') else None
seq=[
 '昨日25メートル泳いだ','いや、昨日50メートル泳いだ','昨日50メートル泳いだ？','昨日25メートル泳いだ？',
]
for x in seq: print('D',repr(x),'=>',repr(post(x)))
print('idx',dict(srv.experience_index))
server.shutdown()
