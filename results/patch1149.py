from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1: add day/week duration units to the numeric quantity core
old='''EVENT_NUMERIC_QUANTITY_CORE = r"(?:" + EVENT_COUNT_NUMBER_CORE + r"回|(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:人前|時間半|時間|分間|分半|杯|分|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|本|冊|枚|丁|袋|曲|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)|(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))"'''
new='''EVENT_NUMERIC_QUANTITY_CORE = r"(?:" + EVENT_COUNT_NUMBER_CORE + r"回|(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:人前|時間半|時間|分間|分半|杯|分|週間|日間|ヶ月間|か月間|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|本|冊|枚|丁|袋|曲|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)|(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))"'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 2: bare N日 fake-object guard in canonical_event_topic — `3日走った` is duration/date
# ambiguous (bare に-drop), never a runnable object — honest-None beats the fake object
old2='''def canonical_event_topic(topic):
    topic = strip_event_lead_adverb(topic)
    if not topic or invalid_ni_initial_topic(topic):
        return None'''
new2='''def canonical_event_topic(topic):
    topic = strip_event_lead_adverb(topic)
    if not topic or invalid_ni_initial_topic(topic):
        return None
    # bare day-count `3日`/`五日` as object topic: `3日走った` is duration/date ambiguous
    # (ni-drop), never a countable object — the object frame otherwise stores `3日を走った`
    # under fake topic `3日` and `走りの経験は？` denies the run (write-ack lying).
    # explicit durations (`3日間`) are quantities, not topics, so no legitimate topic is hit
    if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)日", topic):
        return None'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1149 applied')
