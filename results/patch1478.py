import re
src = open('memory_server.py').read()
anchor = """        if ac_topic in ("それ", "あれ", "これ", "そいつ") and DISCOURSE_WRITE_ADJACENT_EVENT:
            ac_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT) or ac_topic"""
assert src.count(anchor) == 1, 'anchor count ' + str(src.count(anchor))
addition = anchor + """
        # date-specified cancellation (`12月24日の遠征はやめた`): the date+genitive prefix
        # otherwise becomes part of the lookup topic, matches nothing, and the input falls
        # through to the write path as a junk `Xをやめた` event — write-ack lying (scan 1207).
        # strip the date prefix for lookup and use it to filter candidates by stored surface;
        # empty filter means the user named a date with no plan — honest-None either way.
        # habit-quitting (`タバコをやめた`) is untouched: its topic never starts with a date.
        ac_date_filter = None
        ac_date_prefix = re.fullmatch(r"(?P<cdate>" + EVENT_TIME_PATTERN + r")の(?P<rest>[^をはがにへ？\\s、。]{1,15})", ac_topic)
        if ac_date_prefix:
            ac_date_filter = ac_date_prefix.group("cdate")
            ac_topic = ac_date_prefix.group("rest")"""
src = src.replace(anchor, addition)
old = """        ac_candidates = [e for e in (experience_index.get(ac_topic) or []) if event_is_future(e) or (stored_event_dates(e) and all(d >= current_date().isoformat() for d in stored_event_dates(e)))]"""
assert src.count(old) == 1, 'candidates count ' + str(src.count(old))
new = """        ac_candidates = [e for e in (experience_index.get(ac_topic) or []) if event_is_future(e) or (stored_event_dates(e) and all(d >= current_date().isoformat() for d in stored_event_dates(e)))]
        if ac_date_filter:
            ac_candidates = [e for e in ac_candidates if ac_date_filter in e]"""
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('patch1478 applied')
