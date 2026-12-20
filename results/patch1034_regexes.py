from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='(?P<count>[0-9]+|[一二三四五六七八九十百千万]+)回'
new='(?P<count>[0-9０-９]+|[一二三四五六七八九十百千万]+)回'
count=s.count(old)
assert count>=12,count
s=s.replace(old,new)
old='''            quantity_lead = re.match(r"^(?P<q>(?:[0-9]+|[一二三四五六七八九十百千万]+)(?:回|度))(?P<rest>[^をはがにへ？\s、。]{2,})$", ni_topic_raw)
'''
new='''            quantity_lead = re.match(r"^(?P<q>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度))(?P<rest>[^をはがにへ？\s、。]{2,})$", ni_topic_raw)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fullwidth regexes patched',count)
