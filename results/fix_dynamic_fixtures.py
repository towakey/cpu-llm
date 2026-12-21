import re
src = open('test_server_event_memory.py').read()

# game1474/1475/1478 hardcode 12月24-25日 — stale within days. compute dates dynamically
# (today+4 / today+3) so fixtures survive indefinitely. month-rollover safe via date arithmetic.
old1474 = '''post("12月25日に遠征する予定")
game1474_topic_countdown = post("遠征まであと何日？")
game1474_explicit = post("12月25日まであと何日？")
game1474_weekend = post("週末まであと何日？")
import datetime as _dt1474
game1474_days = (_dt1474.date(2026, 12, 25) - _dt1474.date.today()).days'''
new1474 = '''import datetime as _dt1474
game1474_target = _dt1474.date.today() + _dt1474.timedelta(days=4)
game1474_datestr = str(game1474_target.month) + "月" + str(game1474_target.day) + "日"
post(game1474_datestr + "に遠征する予定")
game1474_topic_countdown = post("遠征まであと何日？")
game1474_explicit = post(game1474_datestr + "まであと何日？")
game1474_weekend = post("週末まであと何日？")
game1474_days = 4'''
assert src.count(old1474) == 1, 'g1474 count'
src = src.replace(old1474, new1474)

old1475w = '''post("12月25日に遠征する予定")
game1475_weekday = post("遠征は何曜日？")
import datetime as _dt1475
game1475_wd = "月火水木金土日"[_dt1475.date(2026, 12, 25).weekday()]'''
new1475w = '''import datetime as _dt1475
game1475_target = _dt1475.date.today() + _dt1475.timedelta(days=5)
game1475_datestr = str(game1475_target.month) + "月" + str(game1475_target.day) + "日"
post(game1475_datestr + "に遠征する予定")
game1475_weekday = post("遠征は何曜日？")
game1475_wd = "月火水木金土日"[game1475_target.weekday()]'''
assert src.count(old1475w) == 1, 'g1475 count'
src = src.replace(old1475w, new1475w)

old1478a = '''post("12月24日に合宿する予定")
game1478_pre = post("合宿まであと何日？")
game1478_cancel = post("12月24日の合宿はやめた")'''
new1478a = '''import datetime as _dt1478
game1478_t3 = _dt1478.date.today() + _dt1478.timedelta(days=3)
game1478_d3 = str(game1478_t3.month) + "月" + str(game1478_t3.day) + "日"
game1478_t4 = game1478_t3 + _dt1478.timedelta(days=1)
game1478_d4 = str(game1478_t4.month) + "月" + str(game1478_t4.day) + "日"
post(game1478_d3 + "に合宿する予定")
game1478_pre = post("合宿まであと何日？")
game1478_cancel = post(game1478_d3 + "の合宿はやめた")'''
assert src.count(old1478a) == 1, 'g1478a count'
src = src.replace(old1478a, new1478a)

old1478b = '''post("12月24日に合宿する予定")
game1478_wrongdate = post("12月25日の合宿はやめた")'''
new1478b = '''post(game1478_d3 + "に合宿する予定")
game1478_wrongdate = post(game1478_d4 + "の合宿はやめた")'''
assert src.count(old1478b) == 1, 'g1478b count'
src = src.replace(old1478b, new1478b)
open('test_server_event_memory.py','w').write(src)
print('dynamic fixtures applied')
