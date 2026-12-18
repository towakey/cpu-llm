from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        for first_place in re.findall(r"([^をはがにへでとて、。]{1,10})で", first_segment):
            if first_place != main_topic and first_place not in topics:
                topics.append(first_place)'''
new='''        for first_place in re.findall(r"([^をはがにへでとて、。]{1,10})で", first_segment):
            first_place = re.sub(r"^から", "", first_place)
            # the clause-final connective で/て is a verb form, not a place particle — heads
            # forming a known activity te-form (`飲んで`/`見て`) are the chain connective itself
            if not first_place or first_place + "で" in ACTIVITY_TE_ACTIONS or first_place + "て" in ACTIVITY_TE_ACTIONS:
                continue
            if first_place != main_topic and first_place not in topics:
                topics.append(first_place)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1102c applied')
