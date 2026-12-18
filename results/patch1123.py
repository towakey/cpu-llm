from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# surgical line-level replacements
old1='''    nagara = re.search(r"([^をはがにへでと、。]{1,10})ながら[^を、。]{1,15}を", event)
    if nagara:
        stem = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", nagara.group(1))
        stem = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", stem)'''
new1='''    # the nagara/zuni searches must run on the time-stripped rest: the capture charset
    # excludes と, so a time word containing it (`おととい`) can never be captured whole —
    # the match starts mid-word (`い映画`/`い走り`) and the post-capture time strip is
    # powerless because the prefix characters never made it into the capture. redated
    # surfaces hit this exactly: the redate rewrote the surface correctly but indexed it
    # under the phantom key
    compound_rest = event[len(event_time_prefix(event)):]
    nagara = re.search(r"([^をはがにへでと、。]{1,10})ながら[^を、。]{1,15}を", compound_rest)
    if nagara:
        stem = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", nagara.group(1))'''
assert s.count(old1)==1
s=s.replace(old1,new1,1)
old2='''    zuni = re.search(r"([^をはがにへでと、。]{1,15})を[^を、。]{1,10}ずに", event)
    if zuni:
        negobj = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", zuni.group(1))
        negobj = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", negobj)'''
new2='''    zuni = re.search(r"([^をはがにへでと、。]{1,15})を[^を、。]{1,10}ずに", compound_rest)
    if zuni:
        negobj = re.sub(r"^(?:" + EVENT_COMPANION_CORE + r")と", "", zuni.group(1))'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1123 applied')
