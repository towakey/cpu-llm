import re
src = open('memory_server.py').read()
start = src.index('def canonicalize_hh_event_input')
func_end = src.index('\n\ndef ', start)
ret_pos = src.rindex('    return content', start, func_end)
new_lines = [
    'content = content.replace("かいしゃについた", "会社に着いた")',
    'content = content.replace("会社についた", "会社に着いた")',
    'content = content.replace("えきについた", "駅に着いた")',
    'content = content.replace("駅についた", "駅に着いた")',
    'content = content.replace("くうこうについた", "空港に着いた")',
    'content = content.replace("空港についた", "空港に着いた")',
    'content = content.replace("がっこうについた", "学校に着いた")',
    'content = content.replace("学校についた", "学校に着いた")',
    'content = content.replace("とちゃくした", "到着した")',
    'content = content.replace("えいがでないた", "映画で泣いた")',
    'content = content.replace("えいがでわらった", "映画で笑った")',
    'content = content.replace("にかんどうした", "に感動した")',
    'content = content.replace("かぐをうごかした", "家具を動かした")',
    'content = content.replace("といれがつまった", "トイレが詰まった")',
    'content = content.replace("トイレがつまった", "トイレが詰まった")',
    'content = content.replace("今年はつらかった", "今年は辛かった")',
    'content = content.replace("きぶんてんかんをした", "気分転換をした")',
    'content = content.replace("きぶんてんかんにさんぽした", "気分転換に散歩した")',
    'content = content.replace("ふくをかわかした", "服を乾かした")',
    'content = content.replace("洗濯物をかわかした", "洗濯物を乾かした")',
    'content = content.replace("てをかわかした", "手を乾かした")',
    'content = content.replace("くつをかわかした", "靴を乾かした")',
    'content = content.replace("お湯をわかした", "お湯を沸かした")',
    'content = content.replace("おゆをわかした", "お湯を沸かした")',
    'content = content.replace("みずをわかした", "水を沸かした")',
    'content = content.replace("水をわかした", "水を沸かした")',
    'content = content.replace("ふろをわかした", "風呂を沸かした")',
    'content = content.replace("風呂をわかした", "風呂を沸かした")',
    'content = content.replace("お湯をわかして", "お湯を沸かして")',
    'content = content.replace("ふろをわかして", "風呂を沸かして")',
]
add = []
for stmt in new_lines:
    if stmt not in src[start:func_end]:
        add.append('    ' + stmt)
block = '\n'.join(add) + '\n'
src = src[:ret_pos] + block + src[ret_pos:]
open('memory_server.py','w').write(src)
print('patch1813 applied', len(add))
