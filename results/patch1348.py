from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
old = '''def parse_future_yesno_plan_query(content):
    content = normalize_transport_kuru_orthography(content.strip())'''
assert src.count(old) == 1
new = '''def parse_future_yesno_plan_query(content):
    content = normalize_transport_kuru_orthography(content.strip())
    # leading-いつ future when-queries (`いつ歯医者に行く？`): without the strip the generic
    # matcher fails to own the input and the query falls to the plan-listing denial
    # `その予定は覚えていません` while the plan exists — a false denial. the plan answer
    # carries its time, so answering the yes/no body satisfies the when-question truthfully
    content = re.sub(r"^いつ(?!も|か)(?:は|ごろ|頃)?[、]?", "", content)'''
src = src.replace(old, new, 1)
p.write_text(src)
print('done')
