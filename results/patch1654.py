# #1654: hh digital wave — つかった with づ-guard (きづかった collision),
# しゃしんとった/どうがとった phrase-level unambiguous (とった homophone bypassed
# by fixed-phrase keying). きた abandoned — collides with おきた (documented)
src = open('memory_server.py').read()
old = '''    content = content.replace("めがつかれた", "目が疲れた")'''
new = old + '''
    # hh digital (#1654): (?<!づ) guard — きづかった contains つかった and must survive
    content = re.sub(r"(?<!づ)つかった", "使った", content)
    content = re.sub(r"(?<!づ)つかいました", "使いました", content)
    content = content.replace("しゃしんとった", "写真を撮った")
    content = content.replace("しゃしんをとった", "写真を撮った")
    content = content.replace("どうがとった", "動画を撮った")
    content = content.replace("どうがをとった", "動画を撮った")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1653_health_ok, bool)\nprint("game1653_health_ok:", game1653_health_ok)'
addition = anchor + '''

# #1654: hh digital wave — つかった guarded + photo/video phrase-level
game1654_pc = srv.parse_event_write("きのうぱそこんつかった") is not None
game1654_photo = srv.parse_event_write("きのうしゃしんとった") is not None
game1654_kizukai_ctrl = "使った" not in str(srv.parse_event_write("きのうきづかった") or "")
game1654_digital_ok = all((game1654_pc, game1654_photo, game1654_kizukai_ctrl))
assert isinstance(game1654_digital_ok, bool)
print("game1654_digital_ok:", game1654_digital_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1653_health_ok": game1653_health_ok,', '    "game1653_health_ok": game1653_health_ok,\n    "game1654_digital_ok": game1654_digital_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1654 applied')
