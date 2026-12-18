from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        while True:
            prefix = re.match(r"^([^をはがにへでと、。]{1,10})(に|で|へ)", topic)
            if not prefix or len(prefix.group(1)) + 1 >= len(topic):
                break'''
new='''        # quantity-led chained objects (`見て3時間本を読んだ`): the quantity is the clause's
        # action adjunct, never part of the object noun — nouns don't start with quantities.
        # without stripping, the candidate fuses into a fake topic key (`3時間本`) behind a
        # write ack while the true object stays unindexed — write-ack corruption. same design
        # as the movement chain's quantity-led rejection, but stripping recovers the object
        topic = re.sub(r"^(?:[0-9０-９]+|[一二三四五六七八九十]+)(?:時間|分|回|メートル|センチ|m|cm|個|本|枚|人|杯|冊|度)", "", topic)
        while True:
            prefix = re.match(r"^([^をはがにへでと、。]{1,10})(に|で|へ)", topic)
            if not prefix or len(prefix.group(1)) + 1 >= len(topic):
                break'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1108 applied')
