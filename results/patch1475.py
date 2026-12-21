import re
src = open('memory_server.py').read()
anchor = 'def days_until_query_answer(content):'
assert src.count(anchor) == 1
new_fn = '''TOPIC_WEEKDAY_QUERY_RE = re.compile(r"^(?P<topic>[^をはがにへでと？\\s、。0-9０-９]{1,15}?)(?:は|の)何曜日(?:ですか)?[?？]?$")
def topic_weekday_query_answer(content):
    # memory-led weekday (`旅行は何曜日？`): resolves the date from a stored memory then
    # pure calendar arithmetic — truthful by construction like the countdown variant (#1474)
    match = TOPIC_WEEKDAY_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None
    topic = match.group("topic")
    if re.search(r"週末|月|曜", topic) or topic in ("何", "なに", "今日", "明日", "昨日", "明後日", "一昨日"):
        return None
    events = [event for topic_events in experience_index.values() for event in topic_events if isinstance(event, str) and topic in event]
    dates = sorted({d for event in events for d in stored_event_dates(event)})
    if not dates:
        return None
    weekday = JAPANESE_WEEKDAYS[date.fromisoformat(dates[-1]).weekday()]
    return topic + "は" + weekday + "曜日です。"

''' + anchor
src = src.replace(anchor, new_fn)
old_chain = 'weekday_reply = weekday_query_answer(c) or weekday_date_query_answer(c) or weekend_date_query_answer(c) or days_until_query_answer(c) or topic_days_until_query_answer(c)'
assert src.count(old_chain) == 1
src = src.replace(old_chain, old_chain + ' or topic_weekday_query_answer(c)')
open('memory_server.py','w').write(src)
print('patch1475 applied')
