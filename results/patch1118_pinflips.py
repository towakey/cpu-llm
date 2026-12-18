from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
# subordinate_chain_kept: first-clause object is now an extraction topic (#1118) — truthful
# involvement key the write path already indexed; exact-list contract updated
old='''subordinate_chain_kept = srv.parse_event_write("昨日ご飯を食べてから映画を見た") == ("ご飯", "昨日ご飯を食べてから映画を見た") and srv.event_compound_topics("昨日ご飯を食べてから映画を見た") == ["映画"]'''
new='''subordinate_chain_kept = srv.parse_event_write("昨日ご飯を食べてから映画を見た") == ("ご飯", "昨日ご飯を食べてから映画を見た") and srv.event_compound_topics("昨日ご飯を食べてから映画を見た") == ["映画", "ご飯"]  # flip in #1118: first-clause object is a truthful extraction topic (write path already indexed it)'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and srv.event_compound_topics(chain_parse[1]) == ["映画"]
    and chain_after_parse == ("映画", "昨日映画を見てから本を読んだ")
    and srv.event_compound_topics(chain_after_parse[1]) == ["本"]
    and chain_ato_parse == ("映画", "昨日映画を見たあと本を読んだ")
    and srv.event_compound_topics(chain_ato_parse[1]) == ["本"]
    and srv.event_compound_topics(chain_companion_parse[1]) == ["友達", "本"]  # flip in #1101: second-clause companion is a truthful involvement key like the place head
    and srv.event_compound_topics(chain_place_parse[1]) == ["家", "本"]  # flip in #1086: second-clause strip extracts the place+object precisely'''
new='''    and srv.event_compound_topics(chain_parse[1]) == ["映画", "コーヒー"]  # flip in #1118: first-clause object included
    and chain_after_parse == ("映画", "昨日映画を見てから本を読んだ")
    and srv.event_compound_topics(chain_after_parse[1]) == ["本", "映画"]  # flip in #1118
    and chain_ato_parse == ("映画", "昨日映画を見たあと本を読んだ")
    and srv.event_compound_topics(chain_ato_parse[1]) == ["本", "映画"]  # flip in #1118
    and srv.event_compound_topics(chain_companion_parse[1]) == ["友達", "本", "映画"]  # flip in #1101: second-clause companion is a truthful involvement key like the place head; #1118 appends first-clause object
    and srv.event_compound_topics(chain_place_parse[1]) == ["家", "本", "映画"]  # flip in #1086: second-clause strip extracts the place+object precisely; #1118 appends first-clause object'''
assert s.count(old)==1
s=s.replace(old,new,1)
# game1117: inverse correction on negative nagara now recomposes in place (#1118) instead of
# delete+write — the chain's other assertions are preserved, strictly more truthful
old='''game1117_ok = all((
    game1117_corr == "はい。",
    game1117_keys == ["音楽"],
    game1117_surface == ["昨日音楽を聞いた"],
))'''
new='''game1117_ok = all((
    game1117_corr == "はい。",
    game1117_keys == ["走り", "音楽"],  # flip in #1118: recomposition preserves the nagara clause instead of delete+write dropping it
    game1117_surface == ["昨日走りながら音楽を聞いた"],  # flip in #1118
))'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('pin flips applied')
