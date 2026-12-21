src = open('memory_server.py').read()
anchor = '''TOPIC_DAYS_UNTIL_QUERY_RE = re.compile(r"^(?P<topic>[^をはがにへでと？\\s、。0-9０-９]{1,15}?)(?:は)?(?:まで)?あと(?:何日(?:ぐらい|くらい)?|どれくらい|どのくらい|どのぐらい)(?:ですか)?[?？]?$")'''
assert src.count(anchor) == 1
add = anchor + '''
# verb-phrase countdown variant (`映画を見るまであと何日？`): the lookup is object-topic-led
# exactly like the bare form — the verb phrase only marks the event reading
TOPIC_VERB_DAYS_UNTIL_QUERY_RE = re.compile(r"^(?P<topic>[^をはがにへでと？\\s、。0-9０-９]{1,15}?)を[^をはがにへでと？\\s、。]{1,12}?まであと(?:何日(?:ぐらい|くらい)?|どれくらい|どのくらい|どのぐらい)(?:ですか)?[?？]?$")'''
src = src.replace(anchor, add)
anchor2 = '''    match = TOPIC_DAYS_UNTIL_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None'''
assert src.count(anchor2) == 1
src = src.replace(anchor2, '''    match = TOPIC_VERB_DAYS_UNTIL_QUERY_RE.fullmatch(content.strip()) or TOPIC_DAYS_UNTIL_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None''')
open('memory_server.py','w').write(src)
print('applied1576')
