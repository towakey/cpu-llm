"""#1420: adjunct_fix partial-chain same-particle replacement.

movement events carry に/へ destination segments outside the と/で chain charset —
full segmentation fails and the fallback PREPENDS the correction companion, fusing
`父と母と計測館に行った` (both parents claimed — replacement intent violated, write-ack
lying). fix: when full segmentation fails but exactly one same-particle segment exists
in the chain, replace it in place; prepend only when no same-type segment exists.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                    def fix_chain(chain_text):
                        segs = re.findall(seg_full_re, chain_text)
                        if not segs or "".join(segs) != chain_text:
                            return insertion + chain_text'''
new = '''                    def fix_chain(chain_text):
                        segs = re.findall(seg_full_re, chain_text)
                        if not segs or "".join(segs) != chain_text:
                            # partial segmentation (movement destinations use に/へ, outside
                            # the chain charset): a same-particle segment still identifies
                            # the replacement target — prepending would fuse both companions
                            # (`父と母と`) under the いや replacement license, a write-ack lie.
                            # ambiguous multi-segment chains stay additive-conservative
                            same = re.findall(r"[^をはがにへ、。とで]{1,10}?" + particle, chain_text)
                            if len(same) == 1:
                                return chain_text.replace(same[0], insertion, 1)
                            return insertion + chain_text'''
assert old in text and new not in text
text = text.replace(old, new, 1)
p.write_text(text)
print("patch applied")
