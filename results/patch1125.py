from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if "ながら" in rest or "ずに" in rest or "ないで" in rest or "たり" in rest or "だり" in rest:
        return None'''
new='''    if "ながら" in rest:
        # nagara main-clause cancellation (`走りながら音楽を聞いた` + `いや、音楽を聞かなかった`):
        # the simultaneous stem activity is asserted independently (#1082 design), so deleting
        # the whole surface loses it — data loss. the truthful remainder is the stem activity
        # as a plain intransitive event (`昨日走った`): the continuative stem reverse-maps to
        # the casual past through the intransitive lexicon, filtered to short plain-past keys
        # because the map also carries tari/compound forms that pollute naive reversal
        nagara_cancel = EVENT_NAGARA_CHAIN_RE.fullmatch(rest)
        if not nagara_cancel or nagara_cancel.group("object") != topic:
            return None
        if nagara_cancel.group("companion") or nagara_cancel.group("place") or nagara_cancel.group("subject") or nagara_cancel.group("mainadj"):
            return None
        stem_reverse = {}
        for action_key, stem_value in EVENT_INTRANSITIVE_ACTION_TOPICS.items():
            if action_key.endswith(("た", "だ")) and len(action_key) <= 5:
                if stem_value not in stem_reverse or len(action_key) < len(stem_reverse[stem_value]):
                    stem_reverse[stem_value] = action_key
        stem_past = stem_reverse.get(nagara_cancel.group("bg"))
        if not stem_past:
            return None
        return prefix + stem_past
    if "ずに" in rest or "ないで" in rest or "たり" in rest or "だり" in rest:
        return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1125 applied')
