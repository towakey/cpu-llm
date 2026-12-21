src = open('memory_server.py').read()
# object future plan: canonicalize dictionary-form verb before 予定 suffix.
# strict improvement: hh plan query already fails (topic-led mismatch), so no inversion
old = '''    action = future_match.group("action")
    # shortcut: polite dictionary-form conversion is morphology-dependent; keep ます form as surface instead of risky conversion
    if not action.endswith("予定") and not action.endswith("ます"):
        action += "予定"'''
assert src.count(old) == 1
new = '''    action = future_match.group("action")
    # shortcut: polite dictionary-form conversion is morphology-dependent; keep ます form as surface instead of risky conversion
    action = HIRAGANA_DROP_WO_TO_KANJI.get(action, action)
    if not action.endswith("予定") and not action.endswith("ます"):
        action += "予定"'''
src = src.replace(old, new)
old2 = '''                df_action = drop_future.group("action")
                # mirror the を-marked frame exactly: dictionary forms take 予定, masu forms
                # stay as surface (polite morphology conversion is deliberately avoided there)
                if not df_action.endswith("ます"):
                    df_action += "予定"'''
assert src.count(old2) == 1
new2 = '''                df_action = drop_future.group("action")
                # mirror the を-marked frame exactly: dictionary forms take 予定, masu forms
                # stay as surface (polite morphology conversion is deliberately avoided there)
                df_action = HIRAGANA_DROP_WO_TO_KANJI.get(df_action, df_action)
                if not df_action.endswith("ます"):
                    df_action += "予定"'''
src = src.replace(old2, new2)
open('memory_server.py','w').write(src)
print('applied1583')
