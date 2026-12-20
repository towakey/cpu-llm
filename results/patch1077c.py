from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    topic = match.group("topic")
    if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic):
        return None
    event = (
        time_word
        + event_adjunct_from_match(match)
        + topic
        + match.group("particle")
        + match.group("movement_action")
        + match.group("object")'''
new='''    topic = match.group("topic")
    if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic):
        return None
    # a quantity leading the second-clause object (`行って3回切符を買った`) is the action's
    # count adjunct, not part of the noun — chain-internal quantity semantics is unsupported,
    # so reject rather than indexing the fused `3回切符` non-word behind a false ack
    if re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分|個|本|枚|冊|杯)", match.group("object")):
        return None
    event = (
        time_word
        + event_adjunct_from_match(match)
        + topic
        + match.group("particle")
        + match.group("movement_action")
        + match.group("object")'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1077c applied')
