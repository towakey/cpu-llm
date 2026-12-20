from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if objectless_count_adjunct and objectless_count_adjunct not in old_event:
            return None
        return "count", topic, old_event, count_quantity_value(objectless_count_quantity), target_date
'''
new='''        if objectless_count_adjunct:
            target_count_parts = occurrence_count_event_parts(topic, old_event)
            if not target_count_parts or objectless_count_adjunct != target_count_parts[3]:
                return None
        return "count", topic, old_event, count_quantity_value(objectless_count_quantity), target_date
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('adjunct exactness fixed')
