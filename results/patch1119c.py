from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def positive_correction_negative_candidate(topic, positive_event, use_dates=True):
    positive_dates = stored_event_dates(positive_event) if use_dates else set()
    candidates = []
    for event in experience_index.get(topic, []):
        if not event_is_negative(event) or event_is_future(event):
            continue'''
new='''def positive_correction_negative_candidate(topic, positive_event, use_dates=True):
    positive_dates = stored_event_dates(positive_event) if use_dates else set()
    candidates = []
    for event in experience_index.get(topic, []):
        # zuni surfaces end in the positive main action (`映画を見ずに寝た` asserts 寝た), so
        # the negative-only filter never enumerates them — yet the zuni clause IS a negated
        # event a positive inverse can correct. the inverse matcher decides; it only matches
        # when the positive input targets the zuni verb itself
        zuni_target = bool(re.search(re.escape(topic) + r"を[^を、。]{1,10}ずに", event[len(event_time_prefix(event)):]))
        if (not event_is_negative(event) and not zuni_target) or event_is_future(event):
            continue'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1119c applied')
