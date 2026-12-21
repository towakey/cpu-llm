src = open('memory_server.py').read()

# 1. extend desire stem alternation with hiragana variants
old_stem = r'''(?P<stem>行き|食べ|見|入り|寝|飲み|読み|買い|泳ぎ|遊び|話し|聞き|会い|帰り|走り|書き|作り|乗り|泊まり|撮り|歌い|歩き|休み|笑い|泣き|働き|起き|座り|立ち|洗い|行って|し|勉強し|旅行し)たい'''
assert src.count(old_stem) == 1, src.count(old_stem)
hira_stems = "いき|たべ|み|はいり|ね|のみ|よみ|かい|およぎ|あそび|はなし|きき|あい|かえり|はしり|かき|つくり|のり|とまり|とり|うたい|あるき|やすみ|わらい|なき|はたらき|おき|すわり|たち|あらい|いって|べんきょうし|りょこうし"
new_stem = old_stem.replace("(?P<stem>", "(?P<stem>" + hira_stems + "|")
src = src.replace(old_stem, new_stem)

# 2. stem canonicalization map + surface rewrite in the desire construction
old_ret = '''        if obj is None:
            obj = desire.group("stem")
        return obj, normalized'''
assert src.count(old_ret) == 1
new_ret = '''        if obj is None:
            obj = desire.group("stem")
        # hiragana-stem canonicalization — same meaning-preserving standardization as the
        # episodic object frames: `ほんをよみたい` stores/echoes `本を読みたい`. the desire
        # surface is verbatim-normalized so the stem+たい tail is suffix-replaced (minimal
        # diff); the topic derivation gets the kanji stem/object for index consistency with
        # episodic memories of the same content
        DESIRE_STEM_ORTHOGRAPHY = {
            "いき": "行き", "たべ": "食べ", "み": "見", "はいり": "入り", "ね": "寝", "のみ": "飲み",
            "よみ": "読み", "かい": "買い", "およぎ": "泳ぎ", "あそび": "遊び", "はなし": "話し",
            "きき": "聞き", "あい": "会い", "かえり": "帰り", "はしり": "走り", "かき": "書き",
            "つくり": "作り", "のり": "乗り", "とまり": "泊まり", "とり": "撮り", "うたい": "歌い",
            "あるき": "歩き", "やすみ": "休み", "わらい": "笑い", "なき": "泣き", "はたらき": "働き",
            "おき": "起き", "すわり": "座り", "たち": "立ち", "あらい": "洗い", "いって": "行って",
            "べんきょうし": "勉強し", "りょこうし": "旅行し",
        }
        stem = desire.group("stem")
        if stem in DESIRE_STEM_ORTHOGRAPHY:
            kanji_stem = DESIRE_STEM_ORTHOGRAPHY[stem]
            tail = stem + "たい"
            if normalized.endswith(tail):
                normalized = normalized[:-len(tail)] + kanji_stem + "たい"
            elif (stem + "たいな") in normalized:
                normalized = normalized.replace(stem + "たい", kanji_stem + "たい", 1)
            if obj == stem:
                obj = kanji_stem
        if obj is not None:
            obj = EVENT_TOPIC_ORTHOGRAPHY.get(obj, obj)
            if obj != desire.group("object") and desire.group("object") is not None:
                normalized = normalized.replace(desire.group("object"), obj, 1)
        return obj, normalized'''
src = src.replace(old_ret, new_ret)
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('applied1591')
