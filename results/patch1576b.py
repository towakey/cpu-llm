src = open('memory_server.py').read()
old = '''TOPIC_VERB_DAYS_UNTIL_QUERY_RE = re.compile(r"^(?P<topic>[^をはがにへでと？\\s、。0-9０-９]{1,15}?)を[^をはがにへでと？\\s、。]{1,12}?まであと(?:何日(?:ぐらい|くらい)?|どれくらい|どのくらい|どのぐらい)(?:ですか)?[?？]?$")'''
assert src.count(old) == 1
new = '''TOPIC_VERB_DAYS_UNTIL_QUERY_RE = re.compile(r"^(?P<topic>[^をはがにへでと？\\s、。0-9０-９]{1,15}?)(?:を|に|へ)[^をはがにへでと？\\s、。]{1,12}?まであと(?:何日(?:ぐらい|くらい)?|どれくらい|どのくらい|どのぐらい)(?:ですか)?[?？]?$")'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1576b')

fx = open('test_server_event_memory.py').read()
old_fx = '''    game1576_verbphrase.startswith("遠征まであと"),
    game1576_bare == game1576_verbphrase,'''
assert fx.count(old_fx) == 1
fx = fx.replace(old_fx, '''    game1576_verbphrase.startswith("映画まであと"),
    game1576_bare == game1576_verbphrase,''')
open('test_server_event_memory.py','w').write(fx)
import ast; ast.parse(fx)
print('fixture fixed')
