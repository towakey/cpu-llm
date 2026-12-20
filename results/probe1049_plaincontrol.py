exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
scenario('plain-negative','昨日映画を見なかった',['昨日映画を見なかった？','昨日映画を見た？','映画の経験は？'])
scenario('polite-plain','昨日映画を見ませんでした',['昨日映画を見なかった？','昨日映画を見た？'])
server.shutdown()
