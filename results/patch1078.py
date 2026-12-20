from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. companion extraction: an event with a companion adjunct asserts the shared activity —
# `母の経験は？` denying it is write-ack lying (person keys already exist: `母が来た` keys 母)
old1='''    for match in re.finditer(r"([^をはがにへでと、。]{1,15})で", event):'''
if old1 not in s:
 # already rewritten to findall form in 1076b
 old1='''    for loc in re.findall(r"([^をはがにへでと、。]{1,15})で", event):'''
 new1='''    # companion adjuncts (`映画を母と見た`/`母と計測館に行った`): the surface asserts the shared
    # activity, so the companion is a truthful retrieval key — `母の経験は？` denying the memory
    # is write-ack lying (person keys already exist in the design: `母が来た` keys 母)
    for comp in re.findall(r"(" + EVENT_COMPANION_CORE + r")と", event):
        if comp not in topics:
            topics.append(comp)
    for loc in re.findall(r"([^をはがにへでと、。]{1,15})で", event):'''
 assert s.count(old1)==1
 s=s.replace(old1,new1,1)
# 2. single-と noun-list split: the companion-first guard already disambiguates `友達と映画`
# (companion+object, no split) from `卵と牛乳` (object list, split) — the >=2 gate was never
# the disambiguation mechanism, it just fused every 2-element list into an unreachable key
old2='''    # noun-list coordination (`卵と牛乳とパンを買った`): the event is one shopping surface but
    # every element is a truthful retrieval key — without this the list fuses into a single
    # index key and `卵買った？` dead-ends (write-ack lying). 2+と chains only: a single と is
    # companion-ambiguous (`友達と映画` must never split), and a chain led by a companion noun
    # (`友達と家族と映画`) is companion-first coordination, not an object list
    list_elements = []
    if main_topic.count("と") >= 2:'''
new2='''    # noun-list coordination (`卵と牛乳とパンを買った`): the event is one shopping surface but
    # every element is a truthful retrieval key — without this the list fuses into a single
    # index key and `卵買った？` dead-ends (write-ack lying). a single と splits too: the
    # companion-first guard below is the disambiguation — `友達と映画` never splits because
    # 友達 is companion-like, while `卵と牛乳` has no companion reading and both elements are
    # objects of the same verb
    list_elements = []
    if main_topic.count("と") >= 1:'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1078 applied')
