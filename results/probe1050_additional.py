exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
def corr(label,write,c):
 srv.experience_index.clear();srv.knowledge_index.clear();post(write);print(label,post(c),{k:v for k,v in srv.experience_index.items() if not k.startswith('__')})
base='昨日2時間立体映画を見なかった'
for label,c in [('inverse-same','いや、2時間見た'),('inverse-polite','いや、3時間見ました'),('inverse-notation','いや、３時間見た'),('inverse-explicit-time','いや、昨日3時間立体映画を見た'),('inverse-canonical','いや、立体映画を3時間見た'),('inverse-minutes','いや、30分見た')]:corr(label,base,c)
corr('inverse-adjunct-same','昨日母と2時間立体映画を見なかった','いや、母と3時間見た')
corr('inverse-adjunct-drop','昨日母と2時間立体映画を見なかった','いや、3時間見た')
corr('inverse-adjunct-wrong','昨日母と2時間立体映画を見なかった','いや、父と3時間見た')
corr('inverse-clock','昨日10時に2時間立体映画を見なかった','いや、3時間見た')
corr('negative-clock','昨日10時に2時間立体映画を見なかった','いや、3時間見なかった')
server.shutdown()
