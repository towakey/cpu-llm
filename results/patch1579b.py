src = open('memory_server.py').read()
old1 = '''        if suru and past_write_time_gate_open(suru.group("time") or "", suru.groupdict().get("topic") or ""):
            topic = suru.group("topic")
            # fullwidth count-first forms'''
assert src.count(old1) == 1
src = src.replace(old1, '''        if suru and past_write_time_gate_open(suru.group("time") or "", suru.groupdict().get("topic") or ""):
            topic = suru.group("topic")
            topic = EVENT_TOPIC_ORTHOGRAPHY.get(topic, topic)
            # fullwidth count-first forms''')
old2 = '''        if suru_future and is_future_write_time(suru_future.group("time") or ""):
            topic = suru_future.group("topic")
            quantity = suru_future.groupdict().get("quantity") or ""'''
assert src.count(old2) == 1
src = src.replace(old2, '''        if suru_future and is_future_write_time(suru_future.group("time") or ""):
            topic = suru_future.group("topic")
            topic = EVENT_TOPIC_ORTHOGRAPHY.get(topic, topic)
            quantity = suru_future.groupdict().get("quantity") or ""''')
open('memory_server.py','w').write(src)
print('applied1579b')
