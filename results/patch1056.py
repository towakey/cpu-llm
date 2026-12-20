from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''EVENT_DROP_WO_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)[、は]?)?"
    r"(?:(?P<clock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に?))?"
'''
new='''EVENT_DROP_WO_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)[、は]?)?"
    # clock never eats a duration prefix: `2時間確認した` is duration quantity + objectless
    # suru, not clock `2時` + topic `間` — same (?!間) lookahead as EVENT_CLOCK_TIME_RE
    r"(?:(?P<clock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?!間)(?:半|ごろ|頃|すぎ|過ぎ)?に?))?"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched1056')
