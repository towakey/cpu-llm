# #1343 prep: solo-marker strip helper — applied after battery106 completes
# insertion site: adjunct_add/adjunct_fix application paths (~line 15487-15525)
# design: companion insertion (Xと) contradicts solo markers (一人で/独りで/一人っきりで/ひとりで)
# — strip them from new_event. numeric multi-person (2人で) stays: `母と2人で` is consistent.
SOLO_STRIP = '''
                # solo-marker contradiction (`一人で映画を見た` + `いや、母と` → `母と一人で` is
                # nonsense): a companion insertion retracts the solo claim — the correction
                # supersedes it. numeric multi-person markers (`2人で`) stay: `母と2人で` reads
                # consistently as "with mom, the two of us"
                if insertion.endswith("と"):
                    new_event = re.sub(r"(?:一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で)", "", new_event)
'''
print('prep written')
