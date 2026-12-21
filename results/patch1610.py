src = open('memory_server.py').read()
# #1610: pin lesson 34 closure for #1608 — the adjective pre-pass was write-side only;
# hh queries (ねむかった？) could not reach kanji-canonical memory (misleading denial).
# extract the chain into a shared helper and apply it at query entry too.
lines_block = '''    # unambiguous emotion/state adjectives — hh input reaches kanji-registered state frame
    text = text.replace("ねむかった", "眠かった")
    text = text.replace("うれしかった", "嬉しかった")
    text = text.replace("かなしかった", "悲しかった")
    text = text.replace("さびしかった", "寂しかった")
    text = text.replace("たのしかった", "楽しかった")
    text = text.replace("おいしかった", "美味しかった")
    text = text.replace("こわかった", "怖かった")
    text = text.replace("さむかった", "寒かった")
    text = text.replace("ねむい", "眠い")
    text = text.replace("うれしい", "嬉しい")
    text = text.replace("かなしい", "悲しい")
    text = text.replace("さびしい", "寂しい")
    text = text.replace("たのしい", "楽しい")
    text = text.replace("おいしい", "美味しい")
    text = text.replace("こわい", "怖い")
    text = text.replace("さむい", "寒い")'''
assert src.count(lines_block) == 1, src.count(lines_block)
src = src.replace(lines_block, '    text = canonicalize_hira_adjectives(text)')
helper = '''

def canonicalize_hira_adjectives(text):
    # unambiguous emotion/state adjectives — reading-preserving, homophone-free.
    # shared write/query per pin lesson 34: memory canonicalizes to kanji, so hh
    # queries must canonicalize too or they misleadingly deny existing memory
    for _hira, _kanji in (
        ("ねむかった", "眠かった"), ("うれしかった", "嬉しかった"), ("かなしかった", "悲しかった"),
        ("さびしかった", "寂しかった"), ("たのしかった", "楽しかった"), ("おいしかった", "美味しかった"),
        ("こわかった", "怖かった"), ("さむかった", "寒かった"),
        ("ねむい", "眠い"), ("うれしい", "嬉しい"), ("かなしい", "悲しい"), ("さびしい", "寂しい"),
        ("たのしい", "楽しい"), ("おいしい", "美味しい"), ("こわい", "怖い"), ("さむい", "寒い"),
    ):
        text = text.replace(_hira, _kanji)
    return text

'''
# place helper right before normalize_event_text definition
anchor = 'def normalize_event_text(content):'
assert src.count(anchor) == 1
src = src.replace(anchor, helper.lstrip('\n') + anchor, 1)
# apply at query entry: parse_experience_casual_query first strip line
qanchor = '''    content = re.sub(r"^(?:(?:そういえば|ところで|ちなみに|えーっと|えっと|えーと|あの|うーん|えー)[、，]?|(?:あれ|あら|ねえ|ねぇ|ほら|え|あ)[、，])", "", strip_trailing_noise(content.strip()))
    # embedded-か yes/no recall'''
assert src.count(qanchor) == 1
qnew = '''    content = canonicalize_hira_adjectives(strip_trailing_noise(content.strip()))
    content = re.sub(r"^(?:(?:そういえば|ところで|ちなみに|えーっと|えっと|えーと|あの|うーん|えー)[、，]?|(?:あれ|あら|ねえ|ねぇ|ほら|え|あ)[、，])", "", content)
    # embedded-か yes/no recall'''
src = src.replace(qanchor, qnew)
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('patched1610')
