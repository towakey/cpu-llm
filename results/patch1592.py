src = open('memory_server.py').read()

# nakya stem alternation: add hiragana variants
old_stem = r'''(?P<stem>買わ|行か|書か|読ま|飲ま|帰ら|出さ|食べ|寝|起き|泳が|走ら|話さ|作ら|洗わ|洗濯し|送ら|キャンセルし|し|勉強し|予約し|確認し|掃除し|準備し|連絡し|返事し|電話し|提出し|やら|返さ|払わ|取ら|歩か|休ま|笑わ|泣か|働か|座ら|立た|遊ば)(?:なきゃ|ないと|ないといけない)'''
assert src.count(old_stem) == 1, src.count(old_stem)
hira = "かわ|いか|かか|よま|のま|かえら|ださ|たべ|ね|おき|およが|はしら|はなさ|つくら|あらわ|せんたくし|おくら|きゃんせるし|べんきょうし|よやくし|かくにんし|そうじし|じゅんびし|れんらくし|へんじし|でんわし|ていしゅつし|やら|かえさ|はらわ|とら|あるか|やすま|わらわ|なか|はたらか|すわら|たた|あそば"
new_stem = old_stem.replace("(?P<stem>", "(?P<stem>" + hira + "|")
src = src.replace(old_stem, new_stem)
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('applied1592 stems')

# ---- nakya construction canonicalization (2nd part, applied in same file write) ----
src = open('memory_server.py').read()
old_nakya = '''    if nakya:
        stem_topic = {"し": None, "勉強し": "勉強", "予約し": "予約", "確認し": "確認", "掃除し": "掃除", "洗濯し": "洗濯", "準備し": "準備", "食べ": None, "寝": None, "起き": None, "連絡し": "連絡", "返事し": "返事", "電話し": "電話", "提出し": "提出", "キャンセルし": "キャンセル"}'''
assert src.count(old_nakya) == 1
new_nakya = '''    if nakya:
        # hiragana negative-stem canonicalization — same meaning-preserving standardization
        # as the desire frame: `ほんをよまなきゃ` stores/echoes `本を読まなきゃ`. canonicalize
        # the stem BEFORE any lookup so the kanji-keyed maps below keep working unchanged
        NAKYA_STEM_ORTHOGRAPHY = {
            "かわ": "買わ", "いか": "行か", "かか": "書か", "よま": "読ま", "のま": "飲ま",
            "かえら": "帰ら", "ださ": "出さ", "たべ": "食べ", "ね": "寝", "おき": "起き",
            "およが": "泳が", "はしら": "走ら", "はなさ": "話さ", "つくら": "作ら", "あらわ": "洗わ",
            "せんたくし": "洗濯し", "おくら": "送ら", "きゃんせるし": "キャンセルし",
            "べんきょうし": "勉強し", "よやくし": "予約し", "かくにんし": "確認し", "そうじし": "掃除し",
            "じゅんびし": "準備し", "れんらくし": "連絡し", "へんじし": "返事し", "でんわし": "電話し",
            "ていしゅつし": "提出し", "かえさ": "返さ", "はらわ": "払わ", "とら": "取ら",
            "あるか": "歩か", "やすま": "休ま", "わらわ": "笑わ", "なか": "泣か", "はたらか": "働か",
            "すわら": "座ら", "たた": "立た", "あそば": "遊ば",
        }
        _nk_stem = nakya.group("stem")
        # fused-stem reparse — same collision class as the desire frame: `べんきょうしなきゃ`
        # non-greedily parses object=`べんきょう`+stem=`し`; object+stem concatenated back into
        # a valid stem means the whole capture is the bare stem
        _nk_obj_pre = nakya.group("object")
        _nk_fused = None
        if _nk_obj_pre is not None and nakya.group("particle") is None and _nk_obj_pre + _nk_stem in tuple(NAKYA_STEM_ORTHOGRAPHY.values()) + tuple(NAKYA_STEM_ORTHOGRAPHY.keys()) + ("し",):
            _nk_fused = _nk_obj_pre + _nk_stem
            _nk_stem = _nk_fused
        if _nk_stem in NAKYA_STEM_ORTHOGRAPHY:
            _nk_kanji = NAKYA_STEM_ORTHOGRAPHY[_nk_stem]
            for _ending in ("なきゃ", "ないといけない", "ないと"):
                _tail = _nk_stem + _ending
                if _tail in normalized:
                    normalized = normalized.replace(_tail, _nk_kanji + _ending, 1)
                    break
            _nk_stem = _nk_kanji
        stem_topic = {"し": None, "勉強し": "勉強", "予約し": "予約", "確認し": "確認", "掃除し": "掃除", "洗濯し": "洗濯", "準備し": "準備", "食べ": None, "寝": None, "起き": None, "連絡し": "連絡", "返事し": "返事", "電話し": "電話", "提出し": "提出", "キャンセルし": "キャンセル"}'''
src = src.replace(old_nakya, new_nakya)

# downstream lookups must use the canonicalized stem variable — replace nakya.group("stem") uses inside the nakya block
block_start = src.index(new_nakya)
block_end = src.index('return obj, normalized', block_start)
block = src[block_start:block_end]
block = block.replace('nakya.group("stem") in ("連絡し", "返事し", "電話し")', '_nk_stem in ("連絡し", "返事し", "電話し")')
block = block.replace('return stem_topic[nakya.group("stem")], event', 'return stem_topic[_nk_stem], event')
block = block.replace('nakya.group("stem") in ("起き", "寝")', '_nk_stem in ("起き", "寝")')
block = block.replace('stem_topic.get(nakya.group("stem"))', 'stem_topic.get(_nk_stem)')
block = block.replace('obj = stem_topic[nakya.group("stem")]', 'obj = stem_topic[_nk_stem]')
block = block.replace('obj = nakya_stem_topics.get(nakya.group("stem"), nakya.group("stem"))', 'obj = nakya_stem_topics.get(_nk_stem, _nk_stem)')
src = src[:block_start] + block + src[block_end:]
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('applied1592 construction')

# discard the fused object capture + apply object orthography in nakya
src2 = open('memory_server.py').read()
old_objassign = """        obj = nakya.group("object")
        # emphasis/manner adverb fusion — same class as the desire frame: `絶対牛乳買わなきゃ`"""
assert src2.count(old_objassign) == 1
new_objassign = """        obj = nakya.group("object")
        if _nk_fused is not None and obj is not None and obj + nakya.group("stem") == _nk_fused:
            obj = None
        # emphasis/manner adverb fusion — same class as the desire frame: `絶対牛乳買わなきゃ`"""
src2 = src2.replace(old_objassign, new_objassign)
open('memory_server.py','w').write(src2)
import ast; ast.parse(src2)
print('applied1592 objfix')
