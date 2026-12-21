src = open('memory_server.py').read()
old = '''ALL_FUTURE_PLAN_QUERY_RE = re.compile(r"^(?:今後の)?(?:何か|なにか)?予定(?:は？|を?(?:全部)?教えて(?:ください|ほしい)?。?|(?:は|が)?ある[?？]?|(?:は|が)?あります(?:か)?[?？]?)$")'''
assert src.count(old) == 1
# `予定は全部教えて`: the alternation consumed は only for the bare interrogative branch,
# so the natural は-marked teach-me shape fell through to a meaningless ack
new = '''ALL_FUTURE_PLAN_QUERY_RE = re.compile(r"^(?:今後の)?(?:何か|なにか)?予定(?:は？|(?:は)?(?:を)?(?:全部)?教えて(?:ください|ほしい)?。?|(?:は|が)?ある[?？]?|(?:は|が)?あります(?:か)?[?？]?)$")'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied')
