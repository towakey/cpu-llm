from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. regex + parse function after EVENT_MOVEMENT_OBJECT_CHAIN_RE block (before parse_movement_object_chain_write)
old='''def parse_movement_object_chain_write(normalized):'''
new='''EVENT_NAGARA_CHAIN_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<bg>[^をはがにへ？\\s、。]{1,10})ながら(?P<object>[^をはがにへ？\\s、。]{1,15})を(?P<action>[^をはがにへ？\\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"
)


def parse_nagara_chain_write(normalized):
    # simultaneous-activity chains (`昨日走りながら音楽を聞いた`): both activities are asserted,
    # so the write must not fall into honest-None while a plain memory write would have been
    # accepted — an ack-less silence for a truthful surface is the coverage-side of write-ack
    # lying. primary key is the main-clause object (`音楽`), the background stem (`走り`) is a
    # compound retrieval key via _event_compound_topics_core
    match = EVENT_NAGARA_CHAIN_RE.fullmatch(normalized)
    if not match:
        return None
    time_word = match.group("time") or ""
    if time_word and is_future_time_word(time_word):
        return None
    bg = match.group("bg")
    # reject a quantity-led background stem (`3回走りながら` — chain-internal quantity semantics
    # is unsupported) and te/de-form fusion inside the stem (never a masu-stem noun)
    if re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分)", bg):
        return None
    if "て" in bg or "で" in bg:
        return None
    if re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間|分間|分|個|本|枚|冊|杯)", match.group("object")):
        return None
    event = (
        time_word
        + event_adjunct_from_match(match)
        + bg
        + "ながら"
        + match.group("object")
        + "を"
        + match.group("action")
    )
    return match.group("object"), event


def parse_movement_object_chain_write(normalized):'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 2. wire after movement_object_chain in _parse_event_write_impl
old2='''    movement_object_chain = parse_movement_object_chain_write(normalized)
    if movement_object_chain:
        return movement_object_chain
'''
new2='''    movement_object_chain = parse_movement_object_chain_write(normalized)
    if movement_object_chain:
        return movement_object_chain
    nagara_chain = parse_nagara_chain_write(normalized)
    if nagara_chain:
        return nagara_chain
'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
# 3. compound extraction in _core — top of function before movement_object
old3='''    movement_object = re.search(r"(?:に|へ)(?:" + "|".join(MOVEMENT_TE_ACTIONS) + r")(?P<object>[^をはがにへでと、。]{1,15})を", event)
    if movement_object:
        return [movement_object.group("object")]'''
new3='''    # nagara background stems (`昨日走りながら音楽を聞いた`): simultaneous activities are both
    # asserted — without the stem key `走りの経験は？` denies a memory the surface states. the
    # stem belongs in the core because the surface is multi-event for correction guards
    nagara = re.search(r"([^をはがにへでと、。]{1,10})ながら[^を、。]{1,15}を", event)
    if nagara:
        stem = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", nagara.group(1))
        stem = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", stem)
        if stem and "て" not in stem and "で" not in stem:
            return [stem]
    movement_object = re.search(r"(?:に|へ)(?:" + "|".join(MOVEMENT_TE_ACTIONS) + r")(?P<object>[^をはがにへでと、。]{1,15})を", event)
    if movement_object:
        return [movement_object.group("object")]'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('patch1082 applied')
