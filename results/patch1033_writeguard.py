from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def parse_event_write_discourse(content):
    parsed = parse_event_write(content)
    if parsed:
'''
new='''def valid_positive_count_write(event):
    if event_is_negative(event) or event_is_future(event):
        return True
    return all(
        (count_quantity_value(match.group(0)) or 0) > 0
        for match in re.finditer(EVENT_COUNT_NUMBER_CORE + r"回", event)
    )


def parse_event_write_discourse(content):
    parsed = parse_event_write(content)
    if parsed and not valid_positive_count_write(parsed[1]):
        return None
    if parsed:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        parsed = parse_event_write(part)
        bare_eval = re.fullmatch(r"(?P<intens>めっちゃ|超|すっごく|すごく|とても|めちゃ)?(?P<adj>" + EVAL_ADJ_WRITE_LEXICON + r")(?:の)?", part)
'''
new='''        parsed = parse_event_write(part)
        if parsed and not valid_positive_count_write(parsed[1]):
            parsed = None
        bare_eval = re.fullmatch(r"(?P<intens>めっちゃ|超|すっごく|すごく|とても|めちゃ)?(?P<adj>" + EVAL_ADJ_WRITE_LEXICON + r")(?:の)?", part)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('write guard patched')
