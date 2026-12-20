from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
old = '''    content = re.sub(r"^いつ(?!も|か)(?:は|ごろ|頃)?[、]?", "", content)'''
assert src.count(old) == 1
new = '''    content = re.sub(r"^いつ(?!も|か)(?:は|ごろ|頃)?[、]?", "", content)
    # leading adjunct-wh future queries (`誰と大阪に行く？`/`どこに行く？`): same false-denial
    # class as いつ — the plan echo carries companion/place, so the yes/no body answers the
    # wh truthfully. stripped ONLY when the remainder keeps a particle-marked topic
    # (を/に/へ): bare shapes (`誰と行く？`) must stay interrogative-led so the game741
    # enumeration design in parse_time_query keeps owning them
    adj_strip = re.match(r"^(?:誰と|だれと|どこで|どこに|どこへ)[、]?(?P<rest>.+)$", content)
    if adj_strip and re.search(r"(?:を|に|へ)", adj_strip.group("rest")):
        content = adj_strip.group("rest")'''
src = src.replace(old, new, 1)
p.write_text(src)
print('done')
