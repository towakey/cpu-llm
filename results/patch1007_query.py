from pathlib import Path
p = Path('memory_server.py')
s = p.read_text()
old = '''def parse_future_yesno_plan_query(content):
    content = MOVEMENT_FUTURE_POLITE_QUERY_RE.sub(lambda match: match.group(1) + "？", content.strip())
    polite_terminal = re.search(r"[^をはがにへ？\s、。]{1,10}ますか[?？]?$", content)
    if polite_terminal:
        content = re.sub(r"か[?？]?$", "？", content)
    match = re.fullmatch(
'''
new = '''def parse_future_yesno_plan_query(content):
    content = MOVEMENT_FUTURE_POLITE_QUERY_RE.sub(lambda match: match.group(1) + "？", content.strip())
    polite_terminal = re.search(r"[^をはがにへ？\s、。]{1,10}ますか[?？]?$", content)
    if polite_terminal:
        content = re.sub(r"か[?？]?$", "？", content)
    purpose_query = re.fullmatch(
        r"(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)?(?:は)?"
        r"(?P<object>[^をはがにへ？\s、。]{1,15}?)(?P<objp>を)?(?P<stem>" + "|".join(PURPOSE_MASU_STEMS) + r")に"
        r"(?P<movement>" + MOVEMENT_VERB_FUTURE + r")(?:予定)?(?:の)?[?？]",
        content,
    )
    if purpose_query:
        purpose_object = purpose_query.group("object")
        purpose_stem = purpose_query.group("stem")
        # lexical activity nouns (`お花見に行く`) stay movement events; object-purpose
        # writes canonicalize with を, so the fused query needs the same boundary
        if purpose_query.group("objp") or purpose_object + purpose_stem not in PURPOSE_LEXICAL_ACTIVITY_NOUNS:
            return purpose_query.group("time"), purpose_object, purpose_stem + "に" + purpose_query.group("movement")
    match = re.fullmatch(
'''
assert s.count(old) == 1
p.write_text(s.replace(old, new))
print('patched')
