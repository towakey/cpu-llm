# #1619: ALL_FUTURE_PLAN_QUERY_RE hh よてい extension — misleading denial closure:
# `なにかよていある？` falls through the kanji-keyed ownership regex into the existence
# branch and answers `その予定は覚えていません` while plans exist (lying class).
# よてい is homophone-free; extending the ownership alternation closes the whole family
# (は？/教えて/ある/あります shapes) in one place
src = open('memory_server.py').read()
old = 'ALL_FUTURE_PLAN_QUERY_RE = re.compile(r"^(?:今後の)?(?:何か|なにか)?予定(?:は？|(?:は)?(?:を)?(?:全部)?教えて(?:ください|ほしい)?。?|(?:は|が)?ある[?？]?|(?:は|が)?あります(?:か)?[?？]?)$")'
new = 'ALL_FUTURE_PLAN_QUERY_RE = re.compile(r"^(?:今後の)?(?:何か|なにか)?(?:予定|よてい)(?:は？|(?:は)?(?:を)?(?:全部)?教えて(?:ください|ほしい)?。?|(?:は|が)?ある[?？]?|(?:は|が)?あります(?:か)?[?？]?)$")'
assert src.count(old) == 1, 'anchor count ' + str(src.count(old))
src = src.replace(old, new, 1)
open('memory_server.py','w').write(src)
print('applied')
