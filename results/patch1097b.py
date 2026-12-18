from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                if vo_parts and vo_parts[1] and not event_is_negative(adjacent) and not event_is_negative(vo_event) and not event_time_prefix(vo_event):
                    chain_rest = adjacent[len(event_time_prefix(adjacent)):]'''
new='''                if vo_parts and vo_parts[1] and not event_is_negative(adjacent) and not event_is_negative(vo_event) and not event_time_prefix(vo_event):
                    chain_rest = adjacent[len(event_time_prefix(adjacent)):]
                    # subordinate-marker surfaces (`ながら`/`ずに`) are not te-chains: the marker
                    # contains particles the clause charset excludes (`ながら`→`が`), so the object
                    # match starts inside the marker and the substitution eats it
                    # (`走りながら音楽を` → object `ら音楽` → `ながラジオを`). out of scope by design
                    if "ながら" in chain_rest or "ずに" in chain_rest:
                        clause_matches = []
                    else:
                        clause_matches = list(re.finditer(r"([^をはがにへでとて、。]{1,15})を" + action_esc, chain_rest))'''
assert s.count(old)==1
s=s.replace(old,new,1)
# now the original finditer line must be removed since it's inside else
old2='''                    action_esc = re.escape(vo_parts[1])
                    clause_matches = list(re.finditer(r"([^をはがにへでとて、。]{1,15})を" + action_esc, chain_rest))
                    if len(clause_matches) == 1 and clause_matches[0].group(1) != vo_topic:'''
new2='''                    action_esc = re.escape(vo_parts[1])
                    if len(clause_matches) == 1 and clause_matches[0].group(1) != vo_topic:'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1097b applied')
