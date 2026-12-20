from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''for dasu_topic, dasu_stem in (("泣き", "泣き"), ("笑い", "笑い"), ("降り", "降り"), ("怒り", "怒り"), ("吠え", "吠え"), ("動き", "動き"), ("走り", "走り")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[dasu_stem + "出した"] = dasu_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[dasu_stem + "出しました"] = dasu_topic'''
new='''for dasu_topic, dasu_stem in (("泣き", "泣き"), ("笑い", "笑い"), ("降り", "降り"), ("怒り", "怒り"), ("吠え", "吠え"), ("動き", "動き"), ("走り", "走り")):
    EVENT_INTRANSITIVE_ACTION_TOPICS[dasu_stem + "出した"] = dasu_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[dasu_stem + "出しました"] = dasu_topic

# たり-listing forms (`泳いだりした`): registered so the query-side segmentation oracle keys
# them onto the activity topic — the write branch resolves the stem through this same lexicon.
# snapshot the plain-past keys only (progressive/excess/compound forms never たり-list)
for tari_form, tari_topic in tuple(EVENT_INTRANSITIVE_ACTION_TOPICS.items()):
    if tari_form.endswith("た") or tari_form.endswith("だ"):
        EVENT_INTRANSITIVE_ACTION_TOPICS[tari_form + "りした"] = tari_topic
    elif tari_form.endswith("ました"):
        EVENT_INTRANSITIVE_ACTION_TOPICS[tari_form + "りしました"] = tari_topic'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1074b applied')
