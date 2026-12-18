from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if (past_habitual_object and len(past_habitual_object.group("object")) >= 2
            and canonical_event_topic(past_habitual_object.group("object")) is not None
            and not re.search(r"(なかった|ませんでした|ずに|ないで)", past_habitual_object.group("action"))):'''
new='''    # movement/suru past habitual (`毎日計測館に行った`/`毎日確認した`): same verbatim design —
    # both are core self-log vocabulary and the frames are unambiguous by shape
    past_habitual_movement = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<dest>[^をはがにへ？\\s、。]{2,15}?)(?P<particle>に|へ)(?P<action>" + MOVEMENT_VERB_PAST + r")(?:の)?。?",
        normalized,
    )
    if past_habitual_movement:
        return past_habitual_movement.group("dest"), normalized
    past_habitual_suru = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<activity>[^をはがにへ？\\s、。]{1,10}?)(?P<verb>した|しました)(?:の)?。?",
        normalized,
    )
    if past_habitual_suru and canonical_event_topic(past_habitual_suru.group("activity")) is not None:
        return past_habitual_suru.group("activity"), normalized
    if (past_habitual_object and len(past_habitual_object.group("object")) >= 2
            and canonical_event_topic(past_habitual_object.group("object")) is not None
            and not re.search(r"(なかった|ませんでした|ずに|ないで)", past_habitual_object.group("action"))):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1147 applied')
