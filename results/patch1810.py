import re
src = open('memory_server.py').read()
start = src.index('def canonicalize_hh_event_input')
func_end = src.index('\n\ndef ', start)
ret_pos = src.rindex('    return content', start, func_end)
new_lines = [
    'content = content.replace("やすむよてい", "休む予定")',
    'content = content.replace("とあうよてい", "に会う予定")',
    'content = content.replace("はたらくよてい", "働く予定")',
    'content = content.replace("会議にでるよてい", "会議に出る予定")',
    'content = content.replace("およぐよてい", "泳ぐ予定")',
    'content = content.replace("おどるよてい", "踊る予定")',
    'content = content.replace("よるはやくねるよてい", "夜早く寝る予定")',
    'content = content.replace("はやくおきるよてい", "早く起きる予定")',
    'content = content.replace("おきるよてい", "起きる予定")',
    'content = content.replace("ねるよてい", "寝る予定")',
    'content = content.replace("おふろにはいるよてい", "お風呂に入る予定")',
    'content = content.replace("お風呂にはいるよてい", "お風呂に入る予定")',
    'content = content.replace("はをみがくよてい", "歯を磨く予定")',
    'content = content.replace("あしたやすみ", "明日休み")',
    'content = content.replace("あしたはやすみ", "明日は休み")',
    'content = content.replace("きのうやすみ", "昨日休みだった")',
    'content = content.replace("きのうはやすみ", "昨日は休みだった")',
    'content = content.replace("おとといやすみ", "おととい休みだった")',
    'content = content.replace("ゆっくりするよてい", "ゆっくりする予定")',
    'content = content.replace("ざんねんだった", "残念だった")',
    'content = content.replace("ながいひだった", "長い日だった")',
    'content = content.replace("電車がとまった", "電車が止まった")',
    'content = content.replace("電車がおくれた", "電車が遅れた")',
    'content = content.replace("電車がおくれて", "電車が遅れて")',
    'content = content.replace("電車がとまって", "電車が止まって")',
    'content = content.replace("車がこしょうした", "車が故障した")',
    'content = content.replace("のりものに乗った", "乗り物に乗った")',
    'content = content.replace("のりかえた", "乗り換えた")',
    'content = content.replace("スマホがわれた", "スマホが割れた")',
    'content = content.replace("スマホのがめんがわれた", "スマホの画面が割れた")',
    'content = content.replace("電池がきれた", "電池が切れた")',
    'content = content.replace("ボーナスがでた", "ボーナスが出た")',
    'content = content.replace("かねをかした", "金を貸した")',
    'content = content.replace("かねをかりた", "金を借りた")',
    'content = content.replace("へこんだ", "凹んだ")',
    'content = content.replace("おちこんだ", "落ち込んだ")',
    'content = content.replace("じしょでしらべた", "辞書で調べた")',
    'content = content.replace("ねっとでしらべた", "ネットで調べた")',
    'content = content.replace("れっすんにでた", "レッスンに出た")',
    'content = content.replace("いぬとあるいた", "犬と歩いた")',
    'content = content.replace("さかなに餌をあげた", "魚に餌をあげた")',
    'content = content.replace("さかなにえさをあげた", "魚に餌をあげた")',
    'content = content.replace("いまから", "今から")',
    'content = content.replace("ひるめし", "昼飯")',
    'content = content.replace("ばんめし", "晩飯")',
    'content = content.replace("あさめし", "朝飯")',
    'content = content.replace("今からねる", "今から寝る")',
    'content = content.replace("今からあそぶ", "今から遊ぶ")',
    'content = content.replace("今からよむ", "今から読む")',
    'content = content.replace("今からみる", "今から見る")',
    'content = content.replace("今からかく", "今から書く")',
    'content = content.replace("今からつくる", "今から作る")',
]
add = []
for stmt in new_lines:
    if stmt not in src[start:func_end]:
        add.append('    ' + stmt)
block = '\n'.join(add) + '\n'
src = src[:ret_pos] + block + src[ret_pos:]
open('memory_server.py','w').write(src)
print('patch1810 applied', len(add))
