from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''EVENT_SURU_NOMINAL_CANCEL_RE = re.compile(
'''
new='''EVENT_DROP_WO_NOMINAL_CANCEL_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:のは|のを|の)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"
)
EVENT_SURU_NOMINAL_CANCEL_RE = re.compile(
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    action_match = EVENT_MOVEMENT_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_SURU_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_INTRANSITIVE_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_PLAN_CANCEL_RE.fullmatch(normalized)
'''
new='''    action_match = EVENT_MOVEMENT_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_SURU_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_INTRANSITIVE_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_DROP_WO_NOMINAL_CANCEL_RE.fullmatch(normalized) or EVENT_PLAN_CANCEL_RE.fullmatch(normalized)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    match = re.fullmatch(
        r"(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)?(?:は)?(?:(?P<object>[^をはがにへ？\\s、。]{1,15}?)(?:を|に|へ))?"
        r"(?P<verb>[^をはがにへ？\\s、。]{1,10}?(?:う|く|ぐ|す|つ|ぬ|ぶ|む|る))(?:する)?(?:予定)?(?:の)?[?？]",
        content,
    )
'''
new='''    drop_future_body = re.sub(r"[?？]$", "", content)
    drop_future_query = EVENT_DROP_WO_FUTURE_WRITE_RE.fullmatch(drop_future_body)
    if drop_future_query and drop_future_query.group("topic") not in ("何", "なに", "誰", "どこ", "いつ") and not re.fullmatch(EVENT_TIME_PATTERN, drop_future_query.group("topic")):
        action = drop_future_query.group("action")
        if not polite_terminal or polite_future_casual_forms(action):
            return drop_future_query.group("time"), drop_future_query.group("topic"), action
    match = re.fullmatch(
        r"(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)?(?:は)?(?:(?P<object>[^をはがにへ？\\s、。]{1,15}?)(?:を|に|へ))?"
        r"(?P<verb>[^をはがにへ？\\s、。]{1,10}?(?:う|く|ぐ|す|つ|ぬ|ぶ|む|る))(?:する)?(?:予定)?(?:の)?[?？]",
        content,
    )
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
