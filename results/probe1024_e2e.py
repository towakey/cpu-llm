exec(open('results/probe1017.py').read().split('for write,qs in')[0])
for x in [
 '昨日25メートル泳がなかった','昨日25メートル泳がなかった？','昨日25メートル泳ぎませんでしたか？','昨日25m泳がなかった？','25メートル泳がなかった？','昨日泳がなかった？','昨日泳いだ？','一昨日25メートル泳がなかった？',
 'いや、泳いだ','昨日泳いだ？','昨日25メートル泳がなかった？',
]: print(repr(x),'=>',repr(post(x)))
print('idx1',dict(srv.experience_index))
srv.experience_index.clear();srv.memory_state=None
for x in [
 '昨日2キロ走らなかった','昨日2キロ走らなかった？','昨日2km走らなかった？','昨日走らなかった？','昨日走った？',
]: print(repr(x),'=>',repr(post(x)))
print('idx2',dict(srv.experience_index))
srv.experience_index.clear();srv.memory_state=None
for x in [
 '昨日母と25メートル泳がなかった','昨日母と25メートル泳がなかった？','昨日25メートル泳がなかった？','昨日母と泳がなかった？',
]: print(repr(x),'=>',repr(post(x)))
print('idx3',dict(srv.experience_index))
server.shutdown()
