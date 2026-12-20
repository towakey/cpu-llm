from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    for loc in re.findall(r"([^をはがにへでと、。]{1,15})で", event):'''
new='''    # chained surfaces (`映画を見てから家で本を読んだ`) mix clauses: the loc regex cannot tell
    # clause boundaries and captures cross-boundary garbage (`見てから家`). chained events are
    # already reachable through their chained object topics — skip location extraction there
    if re.search(r"(?:[てで](?:から)?|後(?:で)?|あと(?:で)?)、?[^を、。]{1,15}を", event):
        return topics
    for loc in re.findall(r"([^をはがにへでと、。]{1,15})で", event):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1076h applied')

p=Path('test_server_event_memory.py')
s=p.read_text()
old2='    and srv.event_compound_topics(chain_place_parse[1]) == ["家", "本"]  # #1076でloc compound-index開通: 意図的flip'
new2='    and srv.event_compound_topics(chain_place_parse[1]) == []  # chain surfaceはclause混在のためloc抽出対象外(#1076)'
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('pin reverted')
