from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                    if old_parts and old_parts[0] and action_part.startswith(old_parts[0]):
                        action_part = action_part[len(old_parts[0]):]
                    new_event = (new_time or prefix) + object_part + "を" + new_adjunct + action_part'''
new='''                    if old_parts and old_parts[0] and action_part.startswith(old_parts[0]):
                        action_part = action_part[len(old_parts[0]):]
                    # when the replacement adjunct embeds a duration/length quantity (combined
                    # quantity+adjunct correction), the old quantity still prefixes the action
                    # segment — strip it or the rewrite duplicates both (`3時間2時間見た`)
                    if re.search(r"(?:時間|分|メートル|センチ|m|cm)$", new_adjunct):
                        action_part = re.sub(r"^(?:[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|センチ|m|cm))+", "", action_part)
                    new_event = (new_time or prefix) + object_part + "を" + new_adjunct + action_part'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1096b applied')
