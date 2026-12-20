from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            if topic_ok and same_time and same_action and adjunct_ok:
                return "count", topic, old_event, input_count, target_date
    # object-quantity count correction (`いや、2本だった`/`いや、2本買った` after'''
new='''            if topic_ok and same_time and same_action and adjunct_ok:
                return "count", topic, old_event, input_count, target_date
        if input_count_parts and not input_count_parts[2] and target_count_parts and target_count_parts[2]:
            # count removal correction (`いや、走った` after `昨日3回走った`): the bare
            # restatement under a correction prefix retracts the occurrence count — the
            # target broadens to a single bare occurrence, same justified broadening as
            # duration quantity removal. without this branch the input fell through and
            # wrote a timeless junk duplicate (`走った`) beside the counted memory
            input_kind, _input_count, _input_had, input_adjunct, input_action, _input_particle = input_count_parts
            target_kind, _target_count, _target_had, target_adjunct, target_action, target_particle = target_count_parts
            input_time = event_time_prefix(fc_event)
            same_time = not input_time or input_time == event_time_prefix(old_event)
            same_action = past_action_surface_match(input_action, target_action)
            if input_kind in ("object", "movement"):
                topic_ok = fc_topic == topic
            elif target_kind in ("intransitive", "suru") and input_kind == target_kind:
                topic_ok = fc_topic == topic
            else:
                topic_ok = True
            if target_kind == "movement":
                destination_adjunct = topic + target_particle
                adjunct_ok = not input_adjunct or input_adjunct in (target_adjunct, destination_adjunct)
            else:
                adjunct_ok = not input_adjunct or input_adjunct == target_adjunct
            if topic_ok and same_time and same_action and adjunct_ok:
                return "count", topic, old_event, 1, target_date
    # object-quantity count correction (`いや、2本だった`/`いや、2本買った` after'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1070 applied')
