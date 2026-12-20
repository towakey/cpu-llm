from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
block='''    # bare measure correction (`いや、58kgだった`): quantity-only correction targeting a
    # measurement event. verification: the resolution target must BE a measurement event
    # whose unit matches — replacing digits in a non-measurement memory corrupts dates/counts
    bare_measure = re.fullmatch(r"(?P<value>\\d+(?:\\.\\d+)?)(?P<unit>kg|cm|度|点|mmHg|キロ|センチ)(?:だった|だ|です)(?:の)?。?", rest)
    if bare_measure:
        _mt, _me, _md = bare_correction_target()
        if _me and not event_is_negative(_me):
            measure_in_event = re.search(r"(?P<noun>体重|血圧|体温|身長|スコア|点数|血糖値|心拍数)(?P<value>\\d+(?:\\.\\d+)?)(?P<unit>kg|cm|度|点|mmHg|キロ|センチ)?", _me)
            if measure_in_event and (measure_in_event.group("unit") or "") == bare_measure.group("unit"):
                dates = sorted(event_date_counts(_me))
                target_date = dates[-1] if dates else None
                new_event = _me[:measure_in_event.start("value")] + bare_measure.group("value") + _me[measure_in_event.end("value"):]
                return "event_rewrite", topic_for_event(_me), _me, new_event, target_date
'''
assert s.count(block)==1
s=s.replace(block,'',1)
anchor='''    bare_duration = BARE_DURATION_CORRECTION_RE.fullmatch(raw_rest)
'''
assert s.count(anchor)==1
# measurement-specific correction must win over generic quantity replacement now that
# cm/センチ/キロ are also length-quantity correction units
s=s.replace(anchor,block+anchor,1)
p.write_text(s)
print('measure precedence patched')
