from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
s=s.replace('照合係と7回確認した','母と7回確認した')
s=s.replace('# 確認/予約は stem lexicon 固定なので static grep 0 にできないが、照合係/点検票/7回確認/8回予約は insertion 前 grep 0。','# 確認/予約は stem lexicon 固定なので static grep 0 にできないが、母と7回/点検票/7回確認/8回予約は insertion 前 grep 0。')
old='''    "game1028_count_full_correction_ok": game1028_ok,
'''
new='''    "game1029_count_first_dual_suru_ok": game1029_ok,
    "game1028_count_full_correction_ok": game1028_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture fixed')
