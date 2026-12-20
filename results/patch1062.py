from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
marker='''            old_positive_movement_parts = positive_movement_quantity_event_parts(topic, old_event) if topic and old_event and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
'''
assert s.count(marker)==1
block='''            # negative quantity addition (`昨日確認しなかった`→`いや、3時間確認しなかった`):
            # bare negative target refined by a quantity-carrying negative correction, mirroring
            # positive addition (#1053-#1055). object quantity sits inside the action frame,
            # intransitive/movement/suru in the prefix — constructors differ per frame
            if topic and old_event and topic == qc_topic and event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1:
                addition_new = None
                if not addition_new and qc_parts:
                    target_parts = intransitive_event_action_parts(topic, old_event)
                    if target_parts:
                        target_quantity, target_adjunct, target_bare = split_event_action_quantity(target_parts[0])
                        input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        if (
                            same_time and past_action_surface_match(qc_parts[1], target_parts[1])
                            and not target_quantity and not target_bare
                            and input_quantity and not input_bare
                            and (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) or LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity))
                            and (not input_adjunct or input_adjunct == target_adjunct)
                        ):
                            addition_new = quantity_corrected_intransitive_event(old_event, target_adjunct, input_quantity, qc_parts[1])
                if not addition_new and qc_movement_parts:
                    target_parts = movement_event_action_parts(topic, old_event)
                    if target_parts:
                        target_quantity, target_adjunct, target_bare = split_event_action_quantity(target_parts[0])
                        input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_movement_parts[0])
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        if (
                            same_time and past_action_surface_match(qc_movement_parts[1], target_parts[1])
                            and not target_quantity and not target_bare
                            and input_quantity and not input_bare
                            and (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) or LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity))
                            and (not input_adjunct or input_adjunct == target_adjunct)
                        ):
                            addition_new = quantity_corrected_movement_event(old_event, target_adjunct, input_quantity, topic, qc_movement_parts[1])
                if not addition_new and qc_suru_parts:
                    target_parts = suru_event_action_parts(topic, old_event)
                    if target_parts:
                        target_quantity, target_adjunct, target_bare = split_event_action_quantity(target_parts[0])
                        input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_suru_parts[0])
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        if (
                            same_time and past_action_surface_match(qc_suru_parts[1], target_parts[1])
                            and not target_quantity and not target_bare
                            and input_quantity and not input_bare
                            and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                            and (not input_adjunct or input_adjunct == target_adjunct)
                        ):
                            addition_new = quantity_corrected_movement_event(old_event, target_adjunct, input_quantity, topic, qc_suru_parts[1])
                if not addition_new:
                    target_object_parts = object_event_action_parts(topic, old_event)
                    if target_object_parts:
                        target_quantity, target_action_adjunct, target_bare = split_event_action_quantity(target_object_parts[1])
                        input_quantity = input_adjunct = input_bare = input_prefix_bare = ""
                        input_topic_ok = False
                        if qc_object_duration_parts:
                            _qc_object_parts, input_quantity, input_adjunct, input_bare = qc_object_duration_parts
                            input_topic_ok = True
                        elif qc_parts:
                            input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                            input_bare = qc_parts[1]
                            input_topic_ok = not input_prefix_bare
                        input_time = event_time_prefix(qc_event)
                        same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                        if (
                            input_topic_ok and same_time and past_action_surface_match(input_bare, target_bare)
                            and not target_quantity and not target_action_adjunct
                            and input_quantity
                            and same_quantity_unit_class(input_quantity, input_quantity)
                            and (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) or LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity))
                            and (not input_adjunct or input_adjunct == target_object_parts[0])
                        ):
                            addition_new = quantity_corrected_object_event(topic, old_event, target_object_parts[0], input_quantity, input_bare)
                if addition_new and addition_new != old_event:
                    return "event_rewrite", topic, old_event, addition_new, target_date
'''
s=s.replace(marker,block+marker,1)
p.write_text(s)
print('patch1062 applied')
