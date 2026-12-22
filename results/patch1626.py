# #1626: X休みに+object corruption closure — `夏休みに映画見た`→`('みに映画','みに映画を夏休見た')`
# mangled-surface write-ack lying: the purpose-movement みに frame claims the 休みに
# boundary. the family philosophy (line 6366) is already timeless-strip for fuzzy
# school-holiday periods — exact dates are undeterminable, so timeless is the only
# truthful canonical. extending the strip to に-forms is weakening-direction
# (precision loss, never falsehood) and pin-compatible: pin1 `夏休み中に泳いだ`→timeless
# is the SAME design, pin2 game1007 is 明日-prefixed (strip is ^-anchored, unaffected).
# cost honestly noted: verbatim movement forms (`春休みに旅行した`) lose the time prefix
src = open('memory_server.py').read()
old = '''    bare_holiday = re.match(r"^(?P<hw>ゴールデンウィーク|年末年始|クリスマス|夏休み|冬休み|春休み|誕生日|正月|連休|年始|年末(?!年始)|お盆|GW)(?P<hwmid>中に|中)?(?![に、は])", normalized)
    if bare_holiday and not re.match(EVENT_TIME_PATTERN, normalized):
        normalized = normalized[bare_holiday.end():]'''
new = '''    bare_holiday = re.match(r"^(?P<hw>ゴールデンウィーク|年末年始|クリスマス|夏休み|冬休み|春休み|誕生日|正月|連休|年始|年末(?!年始)|お盆|GW)(?P<hwmid>中に|中)?(?![に、は])", normalized)
    if bare_holiday and not re.match(EVENT_TIME_PATTERN, normalized):
        normalized = normalized[bare_holiday.end():]
    # に-marked school-holiday forms (`夏休みに映画見た`): the purpose-movement みに frame
    # claims the 休みに boundary and mangles the surface (`みに映画を夏休見た`) — write-ack
    # lying. same fuzzy-time timeless-strip philosophy as the bare forms above
    holiday_ni = re.match(r"^(?:夏休み|冬休み|春休み)に", normalized)
    if holiday_ni and not re.match(EVENT_TIME_PATTERN, normalized):
        normalized = normalized[holiday_ni.end():]'''
assert src.count(old) == 1, 'anchor ' + str(src.count(old))
src = src.replace(old, new, 1)
open('memory_server.py','w').write(src)
print('applied')
