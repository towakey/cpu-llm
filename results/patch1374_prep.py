# #1374: scan fallback negative-stem variants — bare query negative-echo consistency
# apply AFTER battery142 completes (edit freeze)
# in the #1368/#1370 scan fallback (~line 16701), extend bare_verb_variants with negative stems:
#   godan stem-final り→ら, き→か, ぎ→が, ち→た, し→さ, に→な, び→ば, み→ま, い→わ
#   mapping identical to POLITE_NEGATIVE_GODAN_ENDINGS (line 3895)
# so `釣った？` matches `釣らなかった` surfaces → negative echo instead of denial
# ichidan needs nothing (stem == negative base); 行く irregular: 行か
# regex endings already include なかった/ませんでした — variants only
print('prepared — see research-log #1374 when applied')
