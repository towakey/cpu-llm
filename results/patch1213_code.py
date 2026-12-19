from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='|軽く|激しく|強く|きっぱり|きちんと|'
assert s.count(old)==1
s=s.replace(old,'|軽く|激しく|強く|弱く|長く|短く|深く|浅く|高く|優しく|厳しく|楽しく|嬉しく|悲しく|寂しく|苦しく|悔しく|怖く|忙しく|寒く|暑く|暖かく|温かく|涼しく|一瞬|きっぱり|きちんと|',1)
old2='|一日中|ずっと|'
assert s.count(old2)==1
s=s.replace(old2,'|一日中|1日中|ずっと|',1)
old3='''    r"|よく|たまに|時々|いつも|たいてい"
'''
assert s.count(old3)==1
s=s.replace(old3,'''    r"|よく|たまに|時々|いつも|たいてい"
    # manner adverbs scope-limit the negative (`楽しく泳がなかった` ≠ `泳がなかった`) — same
    # rejection design as degree modifiers, and unlisted ones corrupt via drop-wo steal
    # (`強くを泳がなかった` nonsense) instead of falling honestly
    r"|早く|はやく|速く|遅く|軽く|激しく|強く|弱く|長く|短く|深く|浅く|高く|優しく|厳しく|楽しく|嬉しく|悲しく|寂しく|苦しく|悔しく|怖く|忙しく|寒く|暑く|暖かく|温かく|涼しく|一瞬"
    r"|のんびり|じっくり|ばたばた|ぐったり|きっちり|きっぱり"
''',1)
old4='''    if re.match(EVENT_CAUSAL_TE_SURFACE, rest):
        return text
'''
assert s.count(old4)==1
s=s.replace(old4,'''    if re.match(EVENT_CAUSAL_TE_SURFACE, rest):
        return text
    # the quantity itself can be the causal-te stem (`忙しくて映画を見た`): relocating the
    # く-adverb splits it from て and mangles the surface (`て映画を忙しく見た`) — the
    # quantity+cause is one constituent, never a free quantity
    if quantity.endswith("く") and rest.startswith("て"):
        return text
''',1)
old5='''        # companion-fusion guard (`友達と練習した`): when the companion pattern misses,'''
assert s.count(old5)==1
s=s.replace(old5,'''        # manner-adverb steal (`強く確認した` → nonsense `強くを確認した`): quantity-core
        # lexicon adverbs as a bare whole topic are manner adjuncts, never object nouns —
        # discard so the suru/intransitive reparse owns the input or it falls honest-None
        if drop_wo and re.fullmatch(r"(?:たくさん|いっぱい|少し|かなり|とても|すごく|めちゃくちゃ|めっちゃ|めちゃ|早く|はやく|速く|遅く|おそく|ゆっくり|ぐっすり|そっと|こっそり|急いで|きっちり|お腹いっぱい|腹いっぱい|のんびり|ばたばた|じっくり|ぐったり|ざっと|さくっと|ちらっと|軽く|激しく|強く|弱く|長く|短く|深く|浅く|高く|優しく|厳しく|楽しく|嬉しく|悲しく|寂しく|苦しく|悔しく|怖く|忙しく|寒く|暑く|暖かく|温かく|涼しく|一瞬|きっぱり|きちんと)", drop_wo.group("topic")):
            drop_wo = None
'''+old5,1)
p.write_text(s)
print('code1213 applied')
