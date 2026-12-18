from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. matcher: zuni fragment leniency in the #1117 inverse arm
old='''        if positive_input_parts and positive_input_parts[1] and "を" in inverse_negative_rest:
            inverse_fragment = re.search(re.escape(topic) + r"を([^を、。]{1,15})", inverse_negative_rest)
            if inverse_fragment and correction_action_matches(positive_input_parts[1], inverse_fragment.group(1)):
                return True'''
new='''        if positive_input_parts and positive_input_parts[1] and "を" in inverse_negative_rest:
            inverse_fragment = re.search(re.escape(topic) + r"を([^を、。]{1,15})", inverse_negative_rest)
            if inverse_fragment and correction_action_matches(positive_input_parts[1], inverse_fragment.group(1)):
                return True
            # zuni negative clause (`映画を見ずに寝た`): the fragment `見ずに寝た` is not a
            # negative form correction_action_matches knows (ずに is a connective, not an
            # ending), so a positive inverse never matched and the negated compound survived
            # in contradiction. the zuni verb stem is the fragment head — first-char verb
            # identity, the same leniency envelope as the cancellation pairing
            if inverse_fragment and "ずに" in inverse_fragment.group(1):
                _pq, _pa, pos_bare = split_event_action_quantity(positive_input_parts[1])
                if pos_bare and inverse_fragment.group(1) and inverse_fragment.group(1)[0] == pos_bare[0]:
                    return True'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 2. recomposition: zuni clause positive flip in chain_inverse_recomposition
old2='''    negative_clause = re.search(re.escape(topic) + r"を([^を、。]{1,15})(なかった|ませんでした)$", negative_rest)
    if not negative_clause:
        return None'''
new2='''    zuni_clause = re.search(re.escape(topic) + r"を[^を、。]{1,10}ずに", negative_rest)
    if zuni_clause:
        # zuni inverse (`映画を見ずに寝た` + `いや、映画を見た`): the user asserts the negated
        # non-action DID happen — recompose the zuni clause as a positive te-chain clause.
        # te-form and past share stem+euphonic exactly (#1099), so the positive input action
        # converts mechanically: た→て, だ→で
        zuni_action = positive_parts[1]
        if zuni_action.endswith("た"):
            zuni_te = zuni_action[:-1] + "て"
        elif zuni_action.endswith("だ"):
            zuni_te = zuni_action[:-1] + "で"
        else:
            return None
        return event_time_prefix(negative_event) + negative_rest[:zuni_clause.start()] + topic + "を" + positive_parts[0] + zuni_te + negative_rest[zuni_clause.end():]
    negative_clause = re.search(re.escape(topic) + r"を([^を、。]{1,15})(なかった|ませんでした)$", negative_rest)
    if not negative_clause:
        return None'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1119 applied')
