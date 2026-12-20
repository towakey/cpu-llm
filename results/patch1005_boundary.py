from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if not time_lead or not is_strictly_future_write_time(time_lead.group(0)):
        return False
    probe = content.strip()
'''
new='''    if not time_lead or not is_strictly_future_write_time(time_lead.group(0)):
        return False
    # `明日用の/明日の` makes 明日 adnominal ("for tomorrow"), not the event time
    if content.strip()[time_lead.end():].startswith(("用", "の")):
        return False
    probe = content.strip()
'''
assert s.count(old)==1
p.write_text(s.replace(old,new))

p=Path('test_server_event_memory.py')
s=p.read_text()
old='''    not srv.future_time_past_tense_query("昨日焙じ茶を飲んだ？"),
))
'''
new='''    not srv.future_time_past_tense_query("昨日焙じ茶を飲んだ？"),
    not srv.future_time_past_tense_query("明日用の焙じ茶を買った？"),
    not srv.future_time_past_tense_query("明日の焙じ茶を飲んだ？"),
))
'''
assert s.count(old)==1
p.write_text(s.replace(old,new))
print('patched')
