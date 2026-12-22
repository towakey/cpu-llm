src = open('memory_server.py').read()
old = r'''    content = re.sub(r"(.)すぐ(?!り)に?(?=[^をはがにへ？\s、。]{1,4}(?:た|ます|だ|る|った))", r"\g<1>", content)'''
new = r'''    # #1748: preceding-char っ exclusion — まっすぐ is THE dominant adverb containing すぐ
    # as substring (`まっすぐ帰った` corrupted to `まっに帰った` — surface mutation write-ack
    # lying in BOTH scripts). tradeoff: `やっぱりすぐ帰った` no longer strips — honest
    # residual, far lower frequency than まっすぐ
    content = re.sub(r"([^っ])すぐ(?!り)に?(?=[^をはがにへ？\s、。]{1,4}(?:た|ます|だ|る|った))", r"\g<1>", content)'''
assert old in src
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('patch1748 applied')
