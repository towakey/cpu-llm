from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. regex + parse after parse_nagara_chain_write (before EVENT_MOVEMENT_OBJECT_CHAIN_RE usage — insert before parse_movement_object_chain_write def? use the nagara def end as anchor)
old='''def parse_movement_object_chain_write(normalized):'''
new='''EVENT_ZUNI_CHAIN_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<negobj>[^をはがにへ？\\s、。]{1,15})を(?P<stem>[^をはがにへ？\\s、。]{1,10})ずに(?P<action>[^をはがにへ？\\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"
)


def parse_zuni_chain_write(normalized):
    # negative-circumstance chains (`昨日映画を見ずに寝た`): the main clause is intransitive
    # (`寝た` -> topic 寝) and the ずに subordinate asserts the object action did NOT happen.
    # indexing the verbatim surface under the main topic plus the negated object as a compound
    # key is truthful — the echo carries the surface and the negative is visible on it
    match = EVENT_ZUNI_CHAIN_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = match.group("time") or ""
    if time_word and is_future_time_word(time_word):
        return None
    stem = match.group("stem")
    if "て" in stem or "で" in stem:
        return None
    topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(match.group("action"))
    if not topic:
        return None
    if re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分|個|本|枚|冊|杯)", match.group("negobj")):
        return None
    event = (
        time_word
        + event_adjunct_from_match(match)
        + match.group("negobj")
        + "を"
        + stem
        + "ずに"
        + match.group("action")
    )
    return topic, event


def parse_movement_object_chain_write(normalized):'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 2. early routing beside nagara in impl
old2='''    nagara_prefix = content.split("を", 1)[0] if "を" in content else content
    if "ながら" in nagara_prefix:
        return parse_nagara_chain_write(content)'''
new2='''    nagara_prefix = content.split("を", 1)[0] if "を" in content else content
    if "ながら" in nagara_prefix:
        return parse_nagara_chain_write(content)
    if "ずに" in content:
        zuni_chain = parse_zuni_chain_write(content)
        if zuni_chain:
            return zuni_chain
        if EVENT_ZUNI_CHAIN_RE.fullmatch(content):
            return None'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
# 3. compound extraction in _core — negated object of zuni chains
old3='''    nagara = re.search(r"([^をはがにへでと、。]{1,10})ながら[^を、。]{1,15}を", event)
    if nagara:
        stem = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", nagara.group(1))
        stem = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", stem)
        if stem and "て" not in stem and "で" not in stem:
            return [stem]'''
new3='''    nagara = re.search(r"([^をはがにへでと、。]{1,10})ながら[^を、。]{1,15}を", event)
    if nagara:
        stem = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", nagara.group(1))
        stem = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", stem)
        if stem and "て" not in stem and "で" not in stem:
            return [stem]
    # zuni negated objects (`昨日映画を見ずに寝た`): the surface asserts the non-occurrence of
    # the object action — `映画の経験は？` denying the memory is write-ack lying because the
    # echo carries the negative visibly on the verbatim surface
    zuni = re.search(r"([^をはがにへでと、。]{1,15})を[^を、。]{1,10}ずに", event)
    if zuni:
        negobj = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", zuni.group(1))
        negobj = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", negobj)
        if negobj:
            return [negobj]'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('patch1083 applied')
