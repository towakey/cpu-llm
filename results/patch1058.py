from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        time_word = negative_write_time(suru)
        if suru.groupdict().get("quantity"):
            return None
'''
new='''        time_word = negative_write_time(suru)
        quantity = suru.groupdict().get("quantity") or ""
        # strict duration only: length/counter/count negative suru scope is undefined —
        # honest fallback rather than a quantity memory no query can scope correctly
        if quantity and (not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or malformed_quantity_numeral(quantity)):
            return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''        event = time_word + event_adjunct_from_match(suru) + topic + negative_action
        return topic, event
'''
new2='''        event = time_word + event_adjunct_from_match(suru) + quantity + topic + negative_action
        return topic, event
'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patched1058')
