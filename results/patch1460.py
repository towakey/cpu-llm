# #1460: REVERTED — negative result, pin violation
# scan 1056/1059 found `昨日じっくり泳がなかった`+`昨日泳がなかった？` false denial
# and negative-manner writes black-holing. initial fix (write validation relaxation
# + negative query manner strip) was implemented, then identified as a DIRECT
# VIOLATION of the pinned manner_adverb_negative_rejected design (scope-limit
# semantics: `楽しく泳がなかった` ≠ `泳がなかった` — manner-scoped negatives are
# intentionally honest-None since #1213). the query strip produces the same scope
# lie from the other direction. fully reverted; e2e verified uniform honest-None.
# lesson: grep polarity-family pins (negative/cancellation/completion) before any
# negative-side implementation, not only correction-family pins
print("no-op: reverted pin violation, see research-log")
