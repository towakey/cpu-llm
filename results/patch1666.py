# #1666: symptom-frame source-adjunct topic extraction — `友達から電話がかかってきた`
# indexed under fused junk topic `友達から電話` (write-ack lying: inventory shows the
# memory but 電話あった？ can't reach it). surface is already verbatim-truthful; only
# the topic extraction is wrong. から in symptom-frame context is always a source
# adjunct (届いた/かかってきた/来た verbs take source+object), so split at the first から
src = open('memory_server.py').read()
anchor = '''        symptom_topic = re.sub(r"^(?:今年|今シーズン|今月|今週)?(?:初めて|最初)の(?=\\S)", "", symptom.group("topic"))'''
addition = anchor + '''
        # source-adjunct split (#1666): `友達から電話がかかってきた` fused the adjunct into
        # a junk topic `友達から電話` — inventory showed the memory but topic queries could
        # not reach it (write-ack lying). から in this frame is always a source adjunct;
        # the surface stays verbatim-truthful, only the retrieval key changes
        symptom_kara = re.match(r"^[^を、。が]{1,10}?から(?=\\S)", symptom_topic)
        if symptom_kara:
            symptom_topic = symptom_topic[symptom_kara.end():]'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1665_place_wave_ok, bool)\nprint("game1665_place_wave_ok:", game1665_place_wave_ok)'
addition2 = anchor2 + '''

# #1666: symptom source-adjunct topic extraction
game1666_denwa = srv.parse_event_write("昨日友達から電話がかかってきた") is not None and srv.parse_event_write("昨日友達から電話がかかってきた")[0] == "電話"
game1666_todoku = srv.parse_event_write("友達からメールが届いた") is not None and srv.parse_event_write("友達からメールが届いた")[0] == "メール"
game1666_karage_ctrl = srv.parse_event_write("からあげができた") is None or srv.parse_event_write("からあげができた")[0] != "げ"
game1666_surface = srv.parse_event_write("昨日友達から電話がかかってきた") is not None and "友達から" in srv.parse_event_write("昨日友達から電話がかかってきた")[1]
game1666_kara_adjunct_ok = all((game1666_denwa, game1666_todoku, game1666_karage_ctrl, game1666_surface))
assert isinstance(game1666_kara_adjunct_ok, bool)
print("game1666_kara_adjunct_ok:", game1666_kara_adjunct_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1665_place_wave_ok": game1665_place_wave_ok,', '    "game1665_place_wave_ok": game1665_place_wave_ok,\n    "game1666_kara_adjunct_ok": game1666_kara_adjunct_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1666 applied')
