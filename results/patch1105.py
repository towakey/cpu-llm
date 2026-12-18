from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    raw_topics = re.findall(r"(?:[てで](?:から)?|後(?:で)?|あと(?:で)?)、?([^を、。]{1,15})を", action)'''
new='''    # たり-listing chains (`映画を見たり本を読んだりした`): the たり/だり auxiliary is the same
    # clause connective as て/で — without it the second-listing object is never indexed and
    # `本の経験は？` denies a memory the surface states (write-ack lying). single-listing
    # surfaces (`映画を見たりした`) carry no second を so they never match
    raw_topics = re.findall(r"(?:[てで](?:から)?|後(?:で)?|あと(?:で)?|[ただ]り)、?([^を、。]{1,15})を", action)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1105 applied')
