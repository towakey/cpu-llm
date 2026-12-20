from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. parse branch: movement-first object chain (`計測館に行って映画を見た`)
old1='''def parse_movement_intransitive_chain_write(normalized):'''
new1='''EVENT_MOVEMENT_OBJECT_CHAIN_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をは？\\s、。]{1,15})(?P<particle>に|へ)(?P<movement_action>" + "|".join(MOVEMENT_TE_ACTIONS) + r")(?P<object>[^をはがにへ？\\s、。]{1,15})を(?P<action>[^をはがにへ？\\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"
)


def parse_movement_object_chain_write(normalized):
    # movement-first object chains (`計測館に行って映画を見た`): two events in one surface —
    # the visit is asserted as strongly as the object action. mirror the movement-intransitive
    # chain: primary key is the destination, the object becomes a compound retrieval key
    match = EVENT_MOVEMENT_OBJECT_CHAIN_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = match.group("time") or ""
    if time_word and is_future_time_word(time_word):
        return None
    topic = match.group("topic")
    if "と" in topic or "や" in topic or invalid_ni_initial_topic(topic):
        return None
    event = (
        time_word
        + event_adjunct_from_match(match)
        + topic
        + match.group("particle")
        + match.group("movement_action")
        + match.group("object")
        + "を"
        + match.group("action")
    )
    return topic, event


def parse_movement_intransitive_chain_write(normalized):'''
assert s.count(old1)==1
s=s.replace(old1,new1,1)
# 2. wire into write parse next to the intransitive chain
old2='''    movement_intransitive_chain = parse_movement_intransitive_chain_write(normalized)
    if movement_intransitive_chain:
        return movement_intransitive_chain'''
new2='''    movement_intransitive_chain = parse_movement_intransitive_chain_write(normalized)
    if movement_intransitive_chain:
        return movement_intransitive_chain
    movement_object_chain = parse_movement_object_chain_write(normalized)
    if movement_object_chain:
        return movement_object_chain'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
# 3. compound extraction in _core: the object of a movement-first chain is a truthful key
old3='''    boundary = event.find("を")'''
new3='''    movement_object = re.search(r"(?:に|へ)(?:" + "|".join(MOVEMENT_TE_ACTIONS) + r")(?P<object>[^をはがにへでと、。]{1,15})を", event)
    if movement_object:
        return [movement_object.group("object")]
    boundary = event.find("を")'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('patch1077 applied')
