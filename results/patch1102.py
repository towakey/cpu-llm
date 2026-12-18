from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    for element in list_elements:
        if element != main_topic and element not in topics:
            topics.append(element)
    chain_parts = chained_intransitive_action_parts(action)'''
new='''    for element in list_elements:
        if element != main_topic and element not in topics:
            topics.append(element)
    # first-clause adjunct extraction (`映画を母と見て本を読んだ`/`映画を計測館で見て本を読んだ`):
    # companion/place extraction is chain-skipped wholesale, so first-clause adjuncts were
    # never indexed — `母の経験は？` denying the memory is write-ack lying. the canonical
    # surface moves adjuncts after the first を, so the segment before the second を carries
    # exactly the first clause's adjuncts. objects never contain the particles, so a head
    # match is always an adjunct
    if raw_topics or topics:
        second_wo = action.find("を")
        first_segment = action[:second_wo] if second_wo >= 0 else action
        for first_companion in re.findall(r"(" + EVENT_COMPANION_CORE + r")と", first_segment):
            if first_companion != main_topic and first_companion not in topics:
                topics.append(first_companion)
        for first_place in re.findall(r"([^をはがにへでとて、。]{1,10})で", first_segment):
            if first_place != main_topic and first_place not in topics:
                topics.append(first_place)
    chain_parts = chained_intransitive_action_parts(action)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1102 applied')
