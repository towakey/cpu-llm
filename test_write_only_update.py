import os
from pathlib import Path

import torch

import arch_compare as ac
import test_memory_scaling as ms

ROOT = Path(__file__).parent
CHECKPOINT = ROOT / os.environ.get("CHECKPOINT", "checkpoints/japanese_greedy640_mem64_v7_seed1337.pt")


def build_model():
    checkpoint = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    meta = checkpoint["meta"]
    itos = meta["itos"]
    model = ac.TinyConvGqaNextMemory(
        meta["vocab_size"], memory_dim=checkpoint.get("memory_dim", 32),
        alpha_scale=checkpoint.get("alpha_scale", 0.001), theta_scale=checkpoint.get("theta_scale", 0.2),
        adaptive=checkpoint.get("adaptive", True), token_key=checkpoint.get("token_key", False),
        memory_after_attention=checkpoint.get("memory_after_attention", False),
        ngram_key=checkpoint.get("ngram_key", False), trigram_key=checkpoint.get("trigram_key", False),
        token_value=checkpoint.get("token_value", False), sparse_key=checkpoint.get("sparse_key", False),
        random_key_dim=checkpoint.get("random_key_dim", 0), multiscale_key=checkpoint.get("multiscale_key", False),
        sparse_order=checkpoint.get("sparse_order", 2), hybrid_key=checkpoint.get("hybrid_key", False),
        repeat_key=checkpoint.get("repeat_key", False), copy_dim=checkpoint.get("copy_dim"),
        context_key=checkpoint.get("context_key", False), length_key=checkpoint.get("length_key", False),
        token_lengths=[len(itos[i]) for i in range(meta["vocab_size"])],
        copy_cache=checkpoint.get("copy_cache", False), cache_gate=checkpoint.get("cache_gate", False),
        hidden_key=checkpoint.get("hidden_key", False), hidden_key_dim=checkpoint.get("hidden_key_dim"),
        split_key_score=checkpoint.get("split_key_score", False), memory_kind=checkpoint.get("memory_kind", "fast"),
    )
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    return model, meta["stoi"]


def configure_episode_eviction(model, stoi, max_entries):
    for block in model.blocks:
        if hasattr(block, "copy_episode_compaction"):
            block.copy_episode_eviction = True
            block.copy_episode_compaction = True
            block.copy_rewrite_boost = 1.0
            block.max_copy_entries = max_entries
            block.copy_episode_eos_token_id = stoi.get("◆", -1)
            block.copy_episode_prompt_end_token_id = stoi.get("は？\n応答: ", -1)
            block.copy_episode_prompt_start_token_id = stoi.get("ユーザー: ", -1)
            block.copy_episode_separator_token_id = stoi.get("\n", -1)


@torch.no_grad()
def write_state(model, stoi, write_only, copy_write_force):
    state = None
    texts = [
        "ユーザー: 好きな食べ物は？\n応答: すしです。◆\n",
        "ユーザー: 東京とは？\n応答: 日本の首都です。◆\n",
    ]
    for text in texts:
        ids = ms.encode(text, stoi)
        for start in range(0, len(ids), ac.BLOCK_SIZE - 1):
            x = torch.tensor([ids[start:start + ac.BLOCK_SIZE]], dtype=torch.long)
            _, state = model(x, memory_state=state, update_memory=True, return_memory_state=True, copy_write_force=copy_write_force, write_only=write_only)
    return state


def assert_same(left, right, path="state"):
    if isinstance(left, torch.Tensor):
        assert torch.equal(left, right), path
    elif isinstance(left, (tuple, list)):
        assert len(left) == len(right), path
        for index, (a, b) in enumerate(zip(left, right)):
            assert_same(a, b, f"{path}.{index}")
    elif left is None:
        assert right is None, path
    else:
        assert left == right, path


@torch.no_grad()
def main():
    model, stoi = build_model()
    for force in (False, True):
        baseline = write_state(model, stoi, write_only=False, copy_write_force=force)
        fast = write_state(model, stoi, write_only=True, copy_write_force=force)
        assert_same(baseline, fast)
    configure_episode_eviction(model, stoi, max_entries=96)
    for force in (False, True):
        baseline = None
        fast = None
        texts = [
            "ユーザー: 好きな食べ物は？\n応答: すしです。◆\n",
            "ユーザー: 東京とは？\n応答: 日本の首都です。◆\n",
        ] * 4
        for text in texts:
            ids = ms.encode(text, stoi)
            for start in range(0, len(ids), ac.BLOCK_SIZE - 1):
                x = torch.tensor([ids[start:start + ac.BLOCK_SIZE]], dtype=torch.long)
                _, baseline = model(x, memory_state=baseline, update_memory=True, return_memory_state=True, copy_write_force=force, write_only=False)
        for text in texts:
            ids = ms.encode(text, stoi)
            for start in range(0, len(ids), ac.BLOCK_SIZE - 1):
                x = torch.tensor([ids[start:start + ac.BLOCK_SIZE]], dtype=torch.long)
                _, fast = model(x, memory_state=fast, update_memory=True, return_memory_state=True, copy_write_force=force, write_only=True)
        assert_same(baseline, fast)
    print("write-only state: exact match")


if __name__ == "__main__":
    main()
