src = open('memory_server.py').read()
anchor = '''def canonical_event_topic(topic):
    topic = strip_event_lead_adverb(topic)
    if topic in EVENT_TOPIC_ORTHOGRAPHY:
        topic = EVENT_TOPIC_ORTHOGRAPHY[topic]'''
assert src.count(anchor) == 1
new = '''def canonical_event_topic(topic):
    topic = strip_event_lead_adverb(topic)
    if topic in EVENT_TOPIC_ORTHOGRAPHY:
        topic = EVENT_TOPIC_ORTHOGRAPHY[topic]
    # hh te-chain fusion guard (`なべたべてふろはいった` → junk topic `なべたべて風呂`): te-form
    # conjoined inputs are design honest-None, but movement-type frames fuse the chain into
    # the topic — write-ack lying since no natural query reaches it. real object nouns
    # essentially never embed an hh te-form verb mid-word; kanji inputs are saved by
    # を-anchored segmentation. NOTE: frames that skip this validator (行った movement)
    # still fuse — residual documented in research-log #1714
    if re.search(r"(?:たべて|のんで|よんで|みて|きいて|およいで|あそんで|うたって|つくって|かって|はしって|あるいて)", topic):
        return None'''
src = src.replace(anchor, new, 1)
open('memory_server.py','w').write(src)
print('patch1714 applied')
