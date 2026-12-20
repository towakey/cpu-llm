from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def _parse_event_write_impl(content):
    # 見/観 orthographic variant unification: the variants are semantically identical for'''
new='''def _parse_event_write_impl(content):
    # intransitive/suru たり-listing writes (`泳いだりした`/`確認したりした`): the generic parse
    # fuses verb+たり into a fake topic (`泳いだり`/`確認したり`) unreachable by any query —
    # write-ack lying. the たり form asserts the activity occurred (non-exhaustive listing),
    # so indexing the verbatim surface under the true activity topic is truthful and matches
    # the object frame's existing たり design (`映画を見たりした` echoes verbatim; plain queries
    # stay honest-None in both frames). chained listings (`泳いだり走ったりした`) are multi-event
    # input and stay honest-None, as do verb stems outside the activity lexicon
    if "を" not in content:
        tari = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<stem>[^をはがにへ？\s、。]{2,15}?)り(?P<aux>した|しました)(?:よね|よ|ね|の)?。?", content)
        if tari:
            stem = tari.group("stem")
            topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(stem)
            if not topic and stem.endswith("した") and len(stem) > 2:
                topic = stem[:-2]
            if topic and "たり" not in stem:
                return topic, (tari.group("time") or "") + stem + "り" + tari.group("aux")
            return None
    # 見/観 orthographic variant unification: the variants are semantically identical for'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1074 applied')
