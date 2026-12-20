# #1453: habitual progressive correction pairing — `毎日母と泳いでる`+`いや、父と泳いでる`
# was coexistence+independent write (scan 1022 — pairing never fired because progressive
# surfaces pass no episodic arm). narrow arm mirroring the episodic semantics: companion
# substitution when the te-form matches, verb change with adjunct carry when it differs.
# freq carries from the target when the input omits it; endings follow the input verbatim
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
anchor = '''        if "を" not in raw_rest:
            # objectless adjunct correction (`いや、家で見た` after `昨日計測館で映画を見た`):'''
assert anchor in text
arm = '''        # habitual progressive correction (#1453): episodic arms never fire on progressive
        # surfaces, so habitual corrections were coexistence+independent write (scan 1022).
        # companion substitution when the te-form matches; verb change with adjunct carry
        # when it differs — same replacement semantics as the episodic families. freq
        # carries from the target when the input omits it; ending follows the input verbatim
        habitual_target = DISCOURSE_WRITE_ADJACENT_EVENT
        if habitual_target and "を" not in raw_rest:
            hab_te_stems = {
                "走って": "走り", "泳いで": "泳ぎ", "働いて": "働き", "通って": "通い",
                "遊んで": "遊び", "歩いて": "歩き", "飲んで": "飲み", "食べて": "食べ",
                "読んで": "読み", "書いて": "書き", "聞いて": "聞き", "見て": "見",
            }
            hab_te_alt = "|".join(sorted(hab_te_stems, key=len, reverse=True))
            ht = re.fullmatch(
                r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<te>" + hab_te_alt + r")(?P<ending>る|いる|います)",
                habitual_target,
            )
            hi = re.fullmatch(
                r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)?(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<te>" + hab_te_alt + r")(?P<ending>る|いる|います)[。]?",
                raw_rest,
            )
            if ht and hi:
                hab_freq = hi.group("freq") or ht.group("freq")
                hab_dates = sorted(event_date_counts(habitual_target))
                if hi.group("te") == ht.group("te") and (hi.group("companion") or "") != (ht.group("companion") or ""):
                    hab_new = hab_freq + (hi.group("companion") or "") + (ht.group("quantity") or "") + ht.group("te") + hi.group("ending")
                    return "event_rewrite", hab_te_stems[ht.group("te")], habitual_target, hab_new, hab_dates[-1] if hab_dates else None, hab_te_stems[ht.group("te")]
                if hi.group("te") != ht.group("te") and not hi.group("companion"):
                    hab_new = hab_freq + (ht.group("companion") or "") + (ht.group("quantity") or "") + hi.group("te") + hi.group("ending")
                    return "event_rewrite", hab_te_stems[ht.group("te")], habitual_target, hab_new, hab_dates[-1] if hab_dates else None, hab_te_stems[hi.group("te")]
        if "を" not in raw_rest:
            # objectless adjunct correction (`いや、家で見た` after `昨日計測館で映画を見た`):'''
text = text.replace(anchor, arm, 1)
p.write_text(text)
print("patch1453 applied")
