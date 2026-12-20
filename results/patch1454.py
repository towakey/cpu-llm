# #1454: object-desire object-change correction — `パンが食べたい`+`いや、寿司が食べたい`
# was coexistence+independent write (scan 1033): #1279-#1284 closed desire verb-change
# but the object-change shape passes no arm. object substitution with rekey — the user
# retracts the wish for the original object, same replacement semantics as episodic
# object corrections. narrow: same desire-stem only, no simultaneous stem+object change
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
anchor = '''        # habitual progressive correction (#1453): episodic arms never fire on progressive'''
assert anchor in text
arm = '''        # object-desire object-change correction (#1454): `パンが食べたい`+`いや、寿司が
        #食べたい` was coexistence+independent write (scan 1033). object substitution with
        # rekey — narrow: same desire-stem only so stem+object simultaneous change stays out
        desire_target = DISCOURSE_WRITE_ADJACENT_EVENT
        if desire_target and "を" not in raw_rest:
            desire_stems = "食べ|飲み|見|読み|買い|聞き|使い"
            dt = re.fullmatch(r"(?P<object>[^をはがにへ？\\s、。]{1,15})が(?P<stem>" + desire_stems + r")たい", desire_target)
            di = re.fullmatch(r"(?P<object>[^をはがにへ？\\s、。]{1,15})が(?P<stem>" + desire_stems + r")たい[。]?", raw_rest)
            if dt and di and dt.group("stem") == di.group("stem") and dt.group("object") != di.group("object"):
                desire_new = di.group("object") + "が" + di.group("stem") + "たい"
                desire_dates = sorted(event_date_counts(desire_target))
                return "event_rewrite", dt.group("object"), desire_target, desire_new, desire_dates[-1] if desire_dates else None, di.group("object")
        # habitual progressive correction (#1453): episodic arms never fire on progressive'''
text = text.replace(anchor, arm, 1)
p.write_text(text)
print("patch1454 applied")
