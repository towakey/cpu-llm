src = open('memory_server.py').read()
# revert the broad translate from patch1567, replace with calendar-position-only translation
old = '''    # full-width digits (１２月２５日) never parse as time — the date fuses into the topic and
    # the surface scrambles (write-ack lying). digit identity is script-independent so the
    # translation is meaning-preserving
    text = text.translate(str.maketrans("０１２３４５６７８９", "0123456789"))'''
assert src.count(old) == 1
new = '''    # full-width digits in CALENDAR positions (１２月/２５日/２０２６年/５時) never parse as
    # time — the date fuses into the topic and the surface scrambles (write-ack lying).
    # scoped to calendar units only: quantity positions (２時間/２５メートル) keep verbatim
    # full-width echoes by design, so a blanket translate would force a mass echo migration
    text = re.sub(r"[０-９]+(?=[月日年時])", lambda m: m.group(0).translate(str.maketrans("０１２３４５６７８９", "0123456789")), text)'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1567b')
