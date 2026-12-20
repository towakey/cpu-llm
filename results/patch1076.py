from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def event_compound_topics(event):
    # te-form chains like `昨日映画を見て本を読んだ` are one surface but multiple events.
    # index the full surface under each chained topic so no event is silently lost;
    # counts/dates stay single because the surface is one utterance
    # purpose-form movement (`映画を見に計測館に行った`) is indexed under the object (`映画`),
    # but the surface ASSERTS the destination visit — the purpose is uncertain, the going is
    # not. without the destination key `計測館の経験は？` denied a memory that exists
    # (write-ack lying). the echo carries the verbatim purpose surface either way
    movement_negative = "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    purpose_movement = re.fullmatch(
        r"(?:" + EVENT_TIME_PATTERN + r")?[^をはがにへ、。]{1,15}?を(?:"
        + "|".join(PURPOSE_MASU_STEMS)
        + r")に(?P<dest>[^をはがにへでと、。]{1,15})(?:に|へ)(?:" + MOVEMENT_VERB_PAST + r"|" + movement_negative + r"|" + MOVEMENT_VERB_FUTURE + r"(?:予定)?)",
        event,
    )
    if purpose_movement:
        return [purpose_movement.group("dest")]
    boundary = event.find("を")'''
new='''def event_compound_topics(event):
    topics = event_purpose_location_topics(event)
    for topic in _event_compound_topics_core(event):
        if topic not in topics:
            topics.append(topic)
    return topics


def event_purpose_location_topics(event):
    # purpose-form movement (`映画を見に計測館に行った`) is indexed under the object (`映画`),
    # but the surface ASSERTS the destination visit — the purpose is uncertain, the going is
    # not. without the destination key `計測館の経験は？` denied a memory that exists
    # (write-ack lying). the echo carries the verbatim purpose surface either way
    topics = []
    movement_negative = "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    purpose_movement = re.search(
        r"を(?:" + "|".join(PURPOSE_MASU_STEMS) + r")(?:に|るため(?:に)?)(?P<dest>[^をはがにへでと、。]{1,15})(?:に|へ)(?:" + MOVEMENT_VERB_PAST + r"|" + movement_negative + r"|" + MOVEMENT_VERB_FUTURE + r"(?:予定)?)",
        event,
    )
    if purpose_movement:
        topics.append(purpose_movement.group("dest"))
    # location adjuncts (`計測館で映画を見た`/`計測館で泳いだ`): the event happened AT the place,
    # so the place is a truthful retrieval key — denying `計測館の経験は？` while the surface
    # asserts the location is write-ack lying. verb te-forms (`泳いで`/`遊んで`) end in い/ん
    # before で and are excluded; chain markers 後で/あとで likewise. instrumental で
    # (`ナイフで切った`) is indexed too — using the instrument is a truthful event about it
    for match in re.finditer(r"(?<![後あと])(?P<loc>[^をはがにへでと、。]{1,15}?)(?<![いん])で", event):
        loc = match.group("loc")
        if loc and loc not in topics:
            topics.append(loc)
    return topics


def _event_compound_topics_core(event):
    # te-form chains like `昨日映画を見て本を読んだ` are one surface but multiple events.
    # index the full surface under each chained topic so no event is silently lost;
    # counts/dates stay single because the surface is one utterance
    boundary = event.find("を")'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1076 applied')
