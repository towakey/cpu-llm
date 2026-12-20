exec(open('results/probe1012_cancel_simple.py').read().split("def reset")[0])
fallback='すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。'
for c in ['やっぱり明日映画を見るのやめた','明日映画を見るのやめた','やっぱり明日双子を連れて行ってくるのやめた']:
 r=post(c)
 print('noplan',c,repr(r),r==fallback,'keys',srv.experience_index.get('映画'),srv.experience_index.get('双子'),srv.experience_index.get('やっぱり明日映画'),srv.experience_index.get('やっぱり明日双子'))
