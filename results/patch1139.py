from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if input_count_parts and not input_count_parts[2] and target_count_parts and target_count_parts[2]:
            # count removal correction (`いや、走った` after `昨日3回走った`): the bare'''
new='''        if input_count_parts and input_count_parts[2] and target_count_parts and old_event:
            # count+adjunct/time simultaneous correction (`いや、5回母と走った` /
            # `いや、おととい5回走った` after `昨日3回走った`): the plain count arm requires
            # adjunct+time equality, so a correction carrying a NEW adjunct or a different
            # time fell through to an independent write and the retracted memory survived
            # with its stale count — the count query then echoed both contradictorily.
            # the correction input is a complete replacement statement: retract the target
            # and write the input through the normal write machinery (canonical adjunct/
            # quantity position and count metadata come free). timeless inputs inherit the
            # target's time prefix, same as the other correction paths.
            input_kind, _input_count2, _input_had2, input_adjunct2, input_action2, _input_p2 = input_count_parts
            target_kind2, _target_count2, _target_had2, target_adjunct2, target_action2, _target_p2 = target_count_parts
            input_time2 = event_time_prefix(fc_event)
            target_time2 = event_time_prefix(old_event)
            same_action2 = past_action_surface_match(input_action2, target_action2)
            if input_kind == "object":
                topic_ok2 = fc_topic == topic
            elif target_kind2 in ("intransitive", "suru") and input_kind == target_kind2:
                topic_ok2 = fc_topic == topic
            else:
                topic_ok2 = False
            adjunct_differs2 = bool(input_adjunct2) and input_adjunct2 != target_adjunct2
            time_differs2 = bool(input_time2) and input_time2 != target_time2
            chain_free2 = old_event[len(target_time2):].count("を") < 2
            if topic_ok2 and same_action2 and chain_free2 and (adjunct_differs2 or time_differs2):
                new_event2 = fc_event if input_time2 else target_time2 + fc_event
                return "replace", topic, old_event, fc_topic, new_event2, target_date
        if input_count_parts and not input_count_parts[2] and target_count_parts and target_count_parts[2]:
            # count removal correction (`いや、走った` after `昨日3回走った`): the bare'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1139 applied')
