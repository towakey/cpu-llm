from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            negative_action, positive_action = negative_object[1], positive_object[1]
            if allow_progressive:
                negative_action, positive_action = strip_aspectual_progressive(negative_action), strip_aspectual_progressive(positive_action)
            return correction_action_matches(negative_action, positive_action)
'''
new='''            negative_action, positive_action = negative_object[1], positive_object[1]
            if allow_progressive:
                negative_action, positive_action = strip_aspectual_progressive(negative_action), strip_aspectual_progressive(positive_action)
            negative_duration_parts = negative_duration_quantity_object_event_parts(topic, negative_event) if inverse_positive else None
            if negative_duration_parts:
                positive_quantity, positive_action_adjunct, positive_bare = split_event_action_quantity(positive_action)
                if not positive_quantity and not positive_action_adjunct:
                    return correction_action_matches(negative_duration_parts[3], positive_bare)
            return correction_action_matches(negative_action, positive_action)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1052 applied')
