src = open('memory_server.py').read()
anchor = '''    for obj_hh, obj_kanji, neg_hh, neg_kanji in (
        ("えいが", "映画", "みなかった", "見なかった"), ("えいが", "映画", "みない", "見ない"),'''
assert src.count(anchor) == 1
wave = '''    # #1720: New Year activity vocabulary — unambiguous keyed forms, season-relevant.
    # negative forms safe: たべなかった/つかなかった do not contain the positive
    # key substrings. compound-final enumeration: no real words end in these keys
    # except cosmetic mixed-script cases (いろはかるた — semantically still correct)
    for act_hh, act_kanji in (
        ("もちついた", "餅をついた"), ("もちをついた", "餅をついた"),
        ("かるたした", "カルタをした"), ("かるたをした", "カルタをした"),
        ("すごろくした", "すごろくをした"),
        ("ふくびきした", "福引をした"),
        ("おせちたべた", "おせちを食べた"), ("おせちをたべた", "おせちを食べた"),
        ("おにぎりたべた", "おにぎりを食べた"), ("おにぎりをたべた", "おにぎりを食べた"),
        ("ちらしすしたべた", "ちらし寿司を食べた"),
        ("えほんよんだ", "絵本を読んだ"), ("えほんをよんだ", "絵本を読んだ"),
        ("ばんごはんたべた", "晩ご飯を食べた"), ("ばんごはんをたべた", "晩ご飯を食べた"),
        ("あさごはんたべた", "朝ご飯を食べた"), ("あさごはんをたべた", "朝ご飯を食べた"),
        ("ひるごはんたべた", "昼ご飯を食べた"), ("ひるごはんをたべた", "昼ご飯を食べた"),
    ):
        content = content.replace(act_hh, act_kanji)
'''
src = src.replace(anchor, wave + anchor, 1)
open('memory_server.py','w').write(src)
print('patch1720 applied')
