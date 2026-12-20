# #1376 refinement — apply AFTER battery144 completes:
# in the generative block, for stems whose final kana is in godan tails,
# ALSO generate the ichidan-style negative (stem+なかった unchanged) —
# both map to the same positive; nonexistent forms never match real input (safe overgeneration)
# covers 借りなかった/降りなかった/浴びなかった (currently missing — ichidan negatives unparsed)
# while keeping godan 借らなかった etc. replace the elif branch:
#
#     elif _positive_action.endswith(("た", "だ")) and not _positive_action.endswith(("い", "え")):
#         INTRANSITIVE_NEGATIVE_TO_POSITIVE.setdefault(_negative_stem + "なかった", _positive_action)
#         if _negative_tail:
#             # ichidan-negative overgeneration: stems in godan tails are ambiguous (借りる/降りる
#             # vs 割る/走る) — emit both negative forms for the same positive; the wrong one
#             # never matches a real surface
#             INTRANSITIVE_NEGATIVE_TO_POSITIVE.setdefault(_action_stem + "なかった", _positive_action)
print('prepared')
