from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# remove zuni leniency from the fallback arm (it never reaches — zuni surfaces DO parse)
old='''            if inverse_fragment and correction_action_matches(positive_input_parts[1], inverse_fragment.group(1)):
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
new='''            if inverse_fragment and correction_action_matches(positive_input_parts[1], inverse_fragment.group(1)):
                return True'''
assert s.count(old)==1
s=s.replace(old,new,1)
# add zuni inverse check independent of the object parse — zuni surfaces parse with the zuni
# clause as adjunct (`見ずに`+`寝た`), so the fallback arm never runs for them
old2='''    negative_object = object_event_action_parts(topic, negative_event)
    if not negative_object and inverse_positive:'''
new2='''    negative_object = object_event_action_parts(topic, negative_event)
    if inverse_positive:
        # zuni negative clause (`映画を見ずに寝た`): the surface parses with the zuni clause as
        # an adjunct of the main action, so neither the object comparison nor the fallback
        # fragment arm ever sees the negated verb — a positive inverse correction on the zuni
        # object then fell through to an independent write and both the negated compound and
        # the new positive survived in contradiction. compare the zuni verb head directly —
        # first-char verb identity, the same leniency envelope as the cancellation pairing
        zuni_inverse_rest = negative_event[len(event_time_prefix(negative_event)):]
        zuni_inverse = re.search(re.escape(topic) + r"を([^を、。]{1,10})ずに", zuni_inverse_rest)
        positive_zuni_parts = object_event_action_parts(topic, positive_event)
        if zuni_inverse and positive_zuni_parts and positive_zuni_parts[1]:
            _zq, _za, zuni_pos_bare = split_event_action_quantity(positive_zuni_parts[1])
            if zuni_pos_bare and zuni_inverse.group(1) and zuni_inverse.group(1)[0] == zuni_pos_bare[0]:
                return True
    if not negative_object and inverse_positive:'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1119b applied')
