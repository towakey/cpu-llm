from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def event_compound_topics(event):
    # te-form chains like `昨日映画を見て本を読んだ` are one surface but multiple events.
    # index the full surface under each chained topic so no event is silently lost;
    # counts/dates stay single because the surface is one utterance
    boundary = event.find("を")'''
new='''def event_compound_topics(event):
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
        + r")に(?P<dest>[^をはがにへでと、。]{1,15})(?:に|へ)(?:" + MOVEMENT_VERB_PAST + r"|" + movement_negative + r")",
        event,
    )
    if purpose_movement:
        return [purpose_movement.group("dest")]
    boundary = event.find("を")'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1075 applied')
