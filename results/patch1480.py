src = open('memory_server.py').read()
# #1480a: `あのさ`/`あのね` sentence-initial fillers (scan 1216) — existing strip covers
# あの,/あのー but not the さ/ね-extended casual forms. always filler sentence-initially
old = '|あの[、ー]|えーっと[、]?'
assert src.count(old) == 1
src = src.replace(old, '|あの[、ー]|あのさ[、]?|あのね[、]?|えーっと[、]?')
# #1480b: particle-less inventory query `何覚えてる？` (scan 1217) — drop-を casual speech;
# the を is never load-bearing in this fullmatch-anchored shape
old2 = 'r"^(?:(?:何を|なにを)(?:覚えて|おぼえて)(?:る|いる|います)(?:か)?[？?]?'
assert src.count(old2) == 1
src = src.replace(old2, 'r"^(?:(?:何を?|なにを?)(?:覚えて|おぼえて)(?:る|いる|います)(?:か)?[？?]?')
open('memory_server.py','w').write(src)
print('patch1480 applied')
