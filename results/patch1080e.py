from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    dest_match = re.search(r"([^をはがにへでと、。]{1,15})(?:に|へ)(?:" + movement_terminal + r")(?:予定)?$", event)
    if dest_match:'''
new='''    # require an object-を before the destination: without one the event IS a plain movement
    # whose primary key already is the destination — extracting it as a compound inverts the
    # primary/compound classification and topic_for_event can no longer tell which key owns
    # the event (the duration correction then targets the companion bucket and fails)
    dest_match = re.search(r"([^をはがにへでと、。]{1,15})(?:に|へ)(?:" + movement_terminal + r")(?:予定)?$", event)
    if dest_match and "を" not in event[:dest_match.start()]:
        dest_match = None
    if dest_match:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1080e applied')
