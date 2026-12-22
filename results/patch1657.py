# #1657: future verb-led recall closure — `明日何を見る？` honest-None gap. mirror of the
# past-tense recall pattern with dictionary-form endings. the day listing is the same
# truthful enumeration design; placed AFTER the existing する/予定 patterns so they win
src = open('memory_server.py').read()
anchor = '''    # [ただ]: godan euphony verbs end んだ/いだ/ぐだ (飲んだ/泳いだ/読んだ) — requiring final
    # た alone false-denied every だ-ending recall while the memory existed (#1656)
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?(?:何|なに)(?!回)(?:を)?[^をはが、。？]{1,6}[ただ](?:っけ|の)?(?:か)?？", content)
    if match:
        return match.group(1), False'''
addition = anchor + '''
    # future verb-led recall (`明日何を見る？`): dictionary endings う/く/ぐ/す/つ/ぬ/ぶ/む/る —
    # same truthful-enumeration design as the past recall above. placed after the dedicated
    # する/予定 patterns so those keep their own routing
    match = re.fullmatch(r"(" + EVENT_TIME_PATTERN + r")(?:って)?は?(?:何|なに)(?!回)(?:を)?[^をはが、。？]{1,6}[うくぐすつぬぶむる](?:の|っけ)?(?:か)?？", content)
    if match:
        return match.group(1), True'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1656_recall_da_ok, bool)\nprint("game1656_recall_da_ok:", game1656_recall_da_ok)'
addition = anchor + '''

# #1657: future verb-led recall routing
game1657_miru = srv.parse_time_query("明日何を見る？") == ("明日", True)
game1657_taberu = srv.parse_time_query("来週何を食べる？") == ("来週", True)
game1657_oyogu = srv.parse_time_query("週末何を泳ぐ？") == ("週末", True)
game1657_suru_ctrl = srv.parse_time_query("明日何する？") is not None
game1657_future_recall_ok = all((game1657_miru, game1657_taberu, game1657_oyogu, game1657_suru_ctrl))
assert isinstance(game1657_future_recall_ok, bool)
print("game1657_future_recall_ok:", game1657_future_recall_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1656_recall_da_ok": game1656_recall_da_ok,', '    "game1656_recall_da_ok": game1656_recall_da_ok,\n    "game1657_future_recall_ok": game1657_future_recall_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1657 applied')
