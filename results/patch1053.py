from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def quantity_notation_scope_key(quantity):
'''
new='''def split_event_quantity_prefix(prefix):
    quantity, adjunct, bare = split_event_action_quantity(prefix)
    if not adjunct and bare and re.search(r"(?:と一緒に|にて|へ|に|で|から|と|が)$", bare):
        return quantity, bare, ""
    return quantity, adjunct, bare


def quantity_notation_scope_key(quantity):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''            if old_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_action_quantity(old_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and old_quantity and input_quantity != old_quantity
                    and not input_bare and not old_bare
                    and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity)
                    and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
'''
new='''            if old_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_quantity_prefix(qc_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_quantity_prefix(old_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if same_time and same_action and adjunct_ok and not input_bare and not old_bare:
                    new_event = None
                    if (
                        input_quantity and old_quantity and input_quantity != old_quantity
                        and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity)
                        and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity)
                    ):
                        new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    elif input_quantity and not old_quantity and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity):
                        new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, qc_parts[1])
                    elif old_quantity and not input_quantity:
                        new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, "", qc_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched1053')
