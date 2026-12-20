from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if query_is_count and not event_is_count:
            pass
        elif quantity_notation_scope_key(query_quantity) == quantity_notation_scope_key(event_quantity):
            pass
        else:
            return False'''
new='''        if query_is_count and not event_is_count:
            pass
        elif quantity_notation_scope_key(query_quantity) == quantity_notation_scope_key(event_quantity):
            pass
        elif query_is_count and event_is_count and count_quantity_value(query_quantity) == event_count(event):
            # count corrections retune the metadata count but keep the surface fossil — the
            # infix `3回` in `昨日映画を3回見た` stays after correction to 5. the truth is the
            # metadata count: without this check the exact query naming the TRUE count was
            # strict-rejected while the stale fossil count query echoed (inverted truthfulness)
            pass
        else:
            return False'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1072 applied')
