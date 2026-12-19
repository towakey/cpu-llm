from pathlib import Path
p = Path('memory_server.py')
s = p.read_text()
anchor = '    "思い直しました", "思い直した",\n)'
assert s.count(anchor) == 1
stems_mawari = ["歩き回", "走り回", "飛び回", "駆け回", "泳ぎ回", "動き回", "探し回", "見回"]
stems_nuki = ["言い抜", "考え抜", "戦い抜", "生き抜", "知り抜", "攻め抜", "貫き抜", "打ち抜", "射抜", "掘り抜", "吐き抜", "ねばり抜", "粘り抜", "出し抜"]
stems_tome = ["呼び止め", "引き止め", "聞き止め"]
entries = []
for st in stems_mawari:
    entries.append('    "%sりました", "%sった",' % (st, st))
for st in stems_nuki:
    entries.append('    "%sきました", "%sいた",' % (st, st))
for st in stems_tome:
    entries.append('    "%sました", "%sた",' % (st, st))
entries.append('    "追いかけました", "追いかけた",')
entries.append('    "乗り逃しました", "乗り逃した", "読み逃しました", "読み逃した",')
comment = (
    '    # X-回る/X-抜く/X-止める/追いかけ/X-逃す bare-compound inversion batch: every bare\n'
    '    # compound with these tails rewrites into wo-insertion nonsense — `歩き回った` →\n'
    '    # `歩きを回った` (turned the walking), `考え抜いた` → `考えを抜いた`, `呼び止めた` →\n'
    '    # `呼びを止めた`, `追いかけた` → `追いをかけた` — write-ack lying meaning inversion.\n'
    '    # genuine object uses are stem-disjoint (`昼飯抜いた` skipped-lunch pin never\n'
    '    # concatenates to a registered stem); object+compound forms unaffected\n'
)
addition = '    "思い直しました", "思い直した",\n' + comment + '\n'.join(entries) + '\n)'
s = s.replace(anchor, addition, 1)
p.write_text(s)
compile(s, 'x', 'exec')
print('1252 applied')
