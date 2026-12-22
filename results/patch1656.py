# #1656: verb-led wh recall だ-ending closure — `昨日何を飲んだ？` false-denied while
# memory existed (lying class). root: the recall regex requires final た but godan
# euphony verbs end んだ/いだ/ぐだ (飲んだ/泳いだ/読んだ/遊んだ). extend to [ただ]
src = open('memory_server.py').read()
old = r'''    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?(?:何|なに)(?!回)(?:を)?[^をはが、。？]{1,6}た(?:っけ|の)?(?:か)?？", content)'''
new = r'''    # [ただ]: godan euphony verbs end んだ/いだ/ぐだ (飲んだ/泳いだ/読んだ) — requiring final
    # た alone false-denied every だ-ending recall while the memory existed (#1656)
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?(?:何|なに)(?!回)(?:を)?[^をはが、。？]{1,6}[ただ](?:っけ|の)?(?:か)?？", content)'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1655_deadline_ok, bool)\nprint("game1655_deadline_ok:", game1655_deadline_ok)'
addition = anchor + '''

# #1656: verb-led wh recall だ-ending routing — parse_time_query must route to day listing
game1656_nonda = srv.parse_time_query("昨日何を飲んだ？") == ("昨日", False)
game1656_yonda = srv.parse_time_query("昨日何を読んだ？") == ("昨日", False)
game1656_oyoida = srv.parse_time_query("先週何を泳いだっけ？") == ("先週", False)
game1656_tabeta_ctrl = srv.parse_time_query("昨日何を食べた？") == ("昨日", False)
game1656_recall_da_ok = all((game1656_nonda, game1656_yonda, game1656_oyoida, game1656_tabeta_ctrl))
assert isinstance(game1656_recall_da_ok, bool)
print("game1656_recall_da_ok:", game1656_recall_da_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1655_deadline_ok": game1655_deadline_ok,', '    "game1655_deadline_ok": game1655_deadline_ok,\n    "game1656_recall_da_ok": game1656_recall_da_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1656 applied')
