import re
src = open('memory_server.py').read()
start = src.index('def canonicalize_hh_event_input')
func_end = src.index('\n\ndef ', start)
ret_pos = src.rindex('    return content', start, func_end)
new_lines = [
    'content = content.replace("ふとった", "太った")',
    'content = content.replace("やせた", "痩せた")',
    'content = content.replace("ぷれぜんとおくった", "プレゼントを送った")',
    'content = content.replace("くりすますはしごと", "クリスマスは仕事")',
    'content = content.replace("あたらしい服を買った", "新しい服を買った")',
    'content = content.replace("あたらしいくつを買った", "新しい靴を買った")',
    'content = content.replace("あたらしいかばんを買った", "新しい鞄を買った")',
    'content = content.replace("プレゼントおくった", "プレゼントを送った")',
    'content = content.replace("ねっとしょっぴんぐした", "ネットショッピングした")',
    'content = content.replace("食べ放題いった", "食べ放題に行った")',
    'content = content.replace("飲み放題いった", "飲み放題に行った")',
    'content = content.replace("カラオケでうたいすぎた", "カラオケで歌いすぎた")',
    'content = content.replace("こんどお盆にかえるよてい", "今度お盆に帰る予定")',
    'content = content.replace("会議がおわらなかった", "会議が終わらなかった")',
    'content = content.replace("会議がおわった", "会議が終わった")',
    'content = content.replace("だれにもあわなかった", "誰に会わなかった")',
    'content = content.replace("いちにちじゅうねてた", "一日中寝てた")',
    'content = content.replace("えんそうかいにでた", "演奏会に出た")',
    'content = content.replace("発表会にでた", "発表会に出た")',
    'content = content.replace("こんくーるにでた", "コンクールに出た")',
    'content = content.replace("ぽすとにいれた", "ポストに入れた")',
    'content = content.replace("しょくよくがなかった", "食欲がなかった")',
    'content = content.replace("けっていした", "決定した")',
    'content = content.replace("もくひょうをたてた", "目標を立てた")',
    'content = content.replace("もくひょうをたてて", "目標を立てて")',
    'content = content.replace("朝はやくおきた", "朝早く起きた")',
    'content = content.replace("よるおそくねた", "夜遅く寝た")',
    'content = content.replace("よる遅くまで起きてた", "夜遅くまで起きてた")',
    'content = content.replace("りもーとわーくした", "リモートワークした")',
    'content = content.replace("とりひきさきとメールした", "取引先とメールした")',
    'content = content.replace("とりひきさきと面接した", "取引先と面接した")',
    'content = content.replace("ねことねた", "猫と寝た")',
    'content = content.replace("いぬとねた", "犬と寝た")',
    'content = content.replace("はなにみずをやった", "花に水をやった")',
    'content = content.replace("はながさいた", "花が咲いた")',
    'content = content.replace("はながかれた", "花が枯れた")',
    'content = content.replace("がーでにんぐをした", "ガーデニングをした")',
    'content = content.replace("うえきのていれをした", "植木の手入れをした")',
]
add = []
for stmt in new_lines:
    if stmt not in src[start:func_end]:
        add.append('    ' + stmt)
block = '\n'.join(add) + '\n'
src = src[:ret_pos] + block + src[ret_pos:]
open('memory_server.py','w').write(src)
print('patch1811 applied', len(add))
