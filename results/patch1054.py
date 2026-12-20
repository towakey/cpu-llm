from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                    input_action = qc_parts[1]
                    input_action_adjunct = ""
                    topic_ok = True
                elif qc_suru_quantity:
                    input_quantity, input_adjunct, input_action = qc_suru_quantity, qc_suru_adjunct, qc_suru_action
                    input_action_adjunct = input_prefix_bare = ""
                    topic_ok = True
                else:
                    input_quantity = input_adjunct = input_action = input_action_adjunct = input_prefix_bare = ""
                    topic_ok = False
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(input_action, target_action)
                adjunct_ok = not input_adjunct or input_adjunct == old_object_parts[0]
                if (
                    topic_ok and same_time and same_action and adjunct_ok
                    and input_quantity and target_quantity and input_quantity != target_quantity
                    and not input_prefix_bare and not input_action_adjunct and not target_action_adjunct
                    and DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                    and DURATION_QUANTITY_FULL_RE.fullmatch(target_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
'''
new='''                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_quantity_prefix(qc_parts[0])
                    input_action = qc_parts[1]
                    input_action_adjunct = ""
                    topic_ok = True
                elif qc_suru_quantity:
                    input_quantity, input_adjunct, input_action = qc_suru_quantity, qc_suru_adjunct, qc_suru_action
                    input_action_adjunct = input_prefix_bare = ""
                    topic_ok = True
                else:
                    input_quantity = input_adjunct = input_action = input_action_adjunct = input_prefix_bare = ""
                    topic_ok = False
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(input_action, target_action)
                adjunct_ok = not input_adjunct or input_adjunct == old_object_parts[0]
                if topic_ok and same_time and same_action and adjunct_ok and not input_prefix_bare and not input_action_adjunct and not target_action_adjunct:
                    new_event = None
                    if (
                        input_quantity and target_quantity and input_quantity != target_quantity
                        and DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                        and DURATION_QUANTITY_FULL_RE.fullmatch(target_quantity)
                    ):
                        new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    elif input_quantity and not target_quantity and DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity):
                        new_event = quantity_corrected_object_event(topic, old_event, old_object_parts[0], input_quantity, input_action)
                    elif target_quantity and not input_quantity and DURATION_QUANTITY_FULL_RE.fullmatch(target_quantity):
                        new_event = quantity_corrected_object_event(topic, old_event, old_object_parts[0], "", input_action)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched1054')
