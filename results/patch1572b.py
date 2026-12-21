src = open('memory_server.py').read()
old = '''            plan_in_time = event_time_prefix(raw_rest)
            plan_in_body = raw_rest[len(plan_in_time):] if plan_in_time else raw_rest'''
assert src.count(old) == 1
new = '''            plan_in_time = event_time_prefix(raw_rest)
            # digit-date input times keep the delimiter に (`12月28日に見る`) while stored
            # canonical surfaces never carry it — normalize or reconstruction re-inserts it
            # and the time comparison never matches the stored prefix
            if plan_in_time and plan_in_time.endswith("に"):
                plan_in_body = raw_rest[len(plan_in_time):]
                plan_in_time = plan_in_time[:-1]
            else:
                plan_in_body = raw_rest[len(plan_in_time):] if plan_in_time else raw_rest'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1572b')
