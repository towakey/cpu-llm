# #1415: vocative opener strip — `ねえ映画見た？`/`あのね映画見た？` deny existing memory:
# the attention-opener fuses into the topic and every parser misses. comma-separated
# variants already work (comma-split machinery), so this is the no-comma half of the
# same class. strip list order is longest-first inside the alternation
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                        c = re.sub(r"^(?:そういえば|ところで|ちなみに|えーっと|えっと|えーと|あの|うーん|えー)[、，]?", "", c)'''
new = '''                        # vocative/attention openers (`ねえ`/`あのね`/`なあ`) — scan 906-907: the
                        # comma-less shapes fused into the topic and denied existing memories.
                        # longest-first so `ねえねえ`/`あのね` beat their prefixes; final ねえ
                        # vocatives are not sentence-initial so the ^ anchor cannot mangle them
                        c = re.sub(r"^(?:そういえば|ところで|ちなみに|えーっと|えっとね|えっと|えーと|ねえねえ|ねーねー|あのね|あのさ|あのー|ねえ|ねぇ|ねー|なあ|なぁ|あの|うーん|えー)[、，]?", "", c)'''
assert old in text and new not in text
text = text.replace(old, new, 1)
p.write_text(text)
print("patch ok")
