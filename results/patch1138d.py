from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    query_quantity, _query_adjunct, query_bare = split_event_action_quantity(query_parts[1])
    event_quantity, _event_adjunct, event_bare = split_event_action_quantity(event_parts[1])
    if query_quantity and query_quantity != event_quantity:'''
new='''    query_quantity, _query_adjunct, query_bare = split_event_action_quantity(query_parts[1])
    event_quantity, _event_adjunct, event_bare = split_event_action_quantity(event_parts[1])
    if (query_quantity and query_quantity.endswith("回") and (event_quantity or "").endswith("回")
            and count_quantity_value(query_quantity) != event_count(event)):
        # count truth is the metadata, never the surface fossil: corrections retune the count
        # while the surface keeps the original infix (chains especially, where the count lives
        # inside a clause) — a query naming the fossil count must not verify once the metadata
        # count has moved on, and the fossil-equality silent pass below would otherwise echo it
        return False
    if query_quantity and query_quantity != event_quantity:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1138d applied')
