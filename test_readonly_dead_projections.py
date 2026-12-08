import torch

import arch_compare as ac
import test_memory_scaling as ms
from test_write_only_update import build_model, write_state


class RaiseLinear(torch.nn.Linear):
    def forward(self, input):
        raise AssertionError("dead write projection was used in read-only forward")


@torch.no_grad()
def main():
    model, stoi = build_model()
    state = write_state(model, stoi, write_only=True, copy_write_force=True)
    ids = ms.encode("ユーザー: 好きな食べ物は？\n応答: ", stoi)
    x = torch.tensor([ids[-ac.BLOCK_SIZE:]], dtype=torch.long)
    block = model.blocks[4]
    model.train()
    reference = model(x, memory_state=state, update_memory=False, last_only=True)
    model.decode_cache = None
    block.chain_prev_batched = None
    model.eval()
    expected = model(x, memory_state=state, update_memory=False, last_only=True)
    assert torch.equal(reference, expected)

    for name in ("sk_proj", "sv_proj", "cv_proj", "cv_tok_proj", "theta_proj", "eta_proj", "alpha_proj"):
        module = getattr(block, name, None)
        if module is not None:
            replacement = RaiseLinear(module.in_features, module.out_features, bias=module.bias is not None)
            setattr(block, name, replacement)
    model.decode_cache = None
    block.chain_prev_batched = None
    actual = model(x, memory_state=state, update_memory=False, last_only=True)
    assert torch.equal(expected, actual)
    print("read-only eval path: fused exact, dead projections unused")


if __name__ == "__main__":
    main()
