from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    text = normalize_attributive_object_counter(text)
    text = normalize_payment_money_amount(text)'''
assert s.count(old)==1
s=s.replace(old,'''    text = normalize_attributive_object_counter(text)
    text = normalize_payment_money_amount(text)
    # composite duration (`1時間45分泳いだ`): the quantity machinery digit-splits the
    # composite into garbage (`45分1時間見た`/`3を2時間泳いだ`) — minute conversion is
    # meaning-preserving arithmetic and composes with correction/count machinery for free.
    # 時間半 is natively handled; minutes are digit-only (kanji-minute composites are rare)
    def _composite_duration_repl(match):
        hours = parse_count_text(match.group(1))
        minutes = parse_count_text(match.group(2))
        if hours is None or minutes is None or minutes >= 60:
            return match.group(0)
        return str(hours * 60 + minutes) + "分"
    text = re.sub(r"([0-9０-９一二三四五六七八九十]{1,3})時間([0-9０-９]{1,2})分", _composite_duration_repl, text)
    # decimal .5 duration (`2.5時間`) is exactly 時間半 — meaning-preserving conversion;
    # other decimals digit-split into garbage the same way, so reject them honestly
    text = re.sub(r"([0-9０-９]+)\\.5時間", r"\\1時間半", text)''',1)
old2='''    # counterfactual regret (`映画を見ればよかった`/`泳げばよかった`): the conditional-past'''
assert s.count(old2)==1
s=s.replace(old2,'''    # non-.5 decimal quantities digit-split into garbage keys/surfaces (`2.3時間` → key `2.`)
    if re.search(r"[0-9０-９]\\.(?!5時間)[0-9]+(?:時間|分|キロ|メートル|キロメートル|センチメートル|ミリメートル|リットル|ミリリットル|グラム|キログラム|km|cm|mm|kg|ml|cc|L|m)(?:の)?", content.strip()):
        return None
    # counterfactual regret (`映画を見ればよかった`/`泳げばよかった`): the conditional-past''',1)
p.write_text(s)
print('code1200 applied')
