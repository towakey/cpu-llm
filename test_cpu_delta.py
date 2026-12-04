import time
import torch
from delta_cpu_llm import CPUDeltaConfig, CPUDeltaLM, GatedDeltaMemoryBlock


def test_chunkwise_matches_sequential():
    torch.manual_seed(42)
    block = GatedDeltaMemoryBlock(
        dim=96,
        n_heads=4,
        n_persist_heads=2,
        head_dim=16,
        chunk_size=16,
        key_feature="relu",
    )
    # Give non-zero out_proj so memory output is visible
    torch.nn.init.normal_(block.out_proj.weight, std=0.1)
    block.eval()

    x = torch.randn(2, 37, 96)  # non-multiple of chunk_size to test boundary handling
    with torch.no_grad():
        y_chunk, (m_chunk, k_chunk) = block(x, update=True, return_state=True)

        state = None
        ys = []
        for t in range(x.size(1)):
            yt, state = block(x[:, t : t + 1, :], state=state, update=True, return_state=True)
            ys.append(yt)
        y_seq = torch.cat(ys, dim=1)
        m_seq, k_seq = state

    out_diff = (y_chunk - y_seq).abs().max().item()
    mem_diff = (m_chunk - m_seq).abs().max().item()
    key_diff = (k_chunk - k_seq).abs().max().item()
    assert out_diff < 1e-5, f"chunkwise vs seq output mismatch: {out_diff}"
    assert mem_diff < 1e-5, f"chunkwise vs seq memory mismatch: {mem_diff}"
    assert key_diff < 1e-6, f"chunkwise vs seq last_key mismatch: {key_diff}"
    print(f"[PASS] chunkwise == sequential (out={out_diff:.2e}, mem={mem_diff:.2e}, key={key_diff:.2e})")


def test_full_forward_matches_incremental_cache():
    torch.manual_seed(7)
    cfg = CPUDeltaConfig(vocab_size=65, block_size=64)
    model = CPUDeltaLM(cfg)
    torch.nn.init.normal_(model.memory_block.out_proj.weight, std=0.1)
    model.eval()

    idx = torch.randint(0, 65, (1, 30))
    with torch.no_grad():
        logits_full, mem_full = model(idx, update_memory=True, return_memory_state=True)

        # Prefill 12 tokens then decode 18 tokens one-by-one
        logits_pre, cache = model(idx[:, :12], update_memory=True, return_cache=True)
        step_logits = [logits_pre]
        for t in range(12, idx.size(1)):
            lt, cache = model(idx[:, t : t + 1], update_memory=True, cache=cache, return_cache=True)
            step_logits.append(lt)
        logits_inc = torch.cat(step_logits, dim=1)

    diff = (logits_full - logits_inc).abs().max().item()
    mem_diff = (mem_full[0] - cache["memory_state"][0]).abs().max().item()
    assert diff < 1e-4, f"full vs cached incremental logits mismatch: {diff}"
    assert mem_diff < 1e-5, f"full vs cached memory mismatch: {mem_diff}"
    print(f"[PASS] full forward == prefill+incremental cache (logits={diff:.2e}, mem={mem_diff:.2e})")


def test_dual_timescale_reset_and_gradients():
    torch.manual_seed(1337)
    cfg = CPUDeltaConfig(vocab_size=65, block_size=64, n_mem_heads=4, n_persist_heads=2, mem_head_dim=16)
    model = CPUDeltaLM(cfg)
    x = torch.randint(0, 65, (4, 64))
    y = torch.randint(0, 65, (4, 64))
    logits, mem_state = model(x, update_memory=True, return_memory_state=True)
    loss = torch.nn.functional.cross_entropy(logits.reshape(-1, 65), y.reshape(-1))
    loss.backward()
    for name, param in model.named_parameters():
        assert param.grad is not None, f"missing grad for {name}"
        assert torch.isfinite(param.grad).all(), f"non-finite grad for {name}"

    reset_mem, reset_k = model.memory_block.reset_fast_state(mem_state)
    assert reset_mem[:, : cfg.n_mem_heads - cfg.n_persist_heads].abs().max().item() == 0.0
    assert torch.allclose(
        reset_mem[:, cfg.n_mem_heads - cfg.n_persist_heads :],
        mem_state[0][:, cfg.n_mem_heads - cfg.n_persist_heads :],
    )
    assert reset_k is None
    print("[PASS] gradients finite + dual-timescale reset verified")


def test_speed_snapshot():
    import arch_compare as ac

    torch.manual_seed(0)
    old_model = ac.TinyConvGqaNextMemory(65).eval()
    new_model = CPUDeltaLM(CPUDeltaConfig(vocab_size=65, block_size=64)).eval()

    x1 = torch.randint(0, 65, (1, 64))
    x8 = torch.randint(0, 65, (8, 64))

    def bench_fn(fn, iters=20):
        with torch.no_grad():
            for _ in range(3):
                fn()
            ts = []
            for _ in range(iters):
                t0 = time.perf_counter()
                fn()
                ts.append((time.perf_counter() - t0) * 1000)
        ts.sort()
        return ts[len(ts) // 2]

    old_b1 = bench_fn(lambda: old_model(x1))
    new_b1 = bench_fn(lambda: new_model(x1))
    old_b8 = bench_fn(lambda: old_model(x8), iters=10)
    new_b8 = bench_fn(lambda: new_model(x8), iters=10)
    new_ro = bench_fn(lambda: new_model(x1, update_memory=False))

    # Compare 60-token generation speed (old uncached vs new cached)
    prompt = list(range(1, 17))
    with torch.no_grad():
        t0 = time.perf_counter()
        ids = list(prompt)
        for _ in range(60):
            xx = torch.tensor([ids[-64:]], dtype=torch.long)
            lg = old_model(xx, update_memory=True)
            ids.append(int(lg[0, -1].argmax()))
        old_gen_ms = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        new_model.generate_cached(prompt, max_new_tokens=60, temperature=0.0)
        new_gen_ms = (time.perf_counter() - t0) * 1000

    print(
        f"[SPEED] params: old={sum(p.numel() for p in old_model.parameters()):,}, "
        f"new={sum(p.numel() for p in new_model.parameters()):,}"
    )
    print(f"[SPEED] batch1 seq64: old={old_b1:.2f}ms -> new={new_b1:.2f}ms ({old_b1/new_b1:.2f}x), readonly={new_ro:.2f}ms")
    print(f"[SPEED] batch8 seq64: old={old_b8:.2f}ms -> new={new_b8:.2f}ms ({old_b8/new_b8:.2f}x)")
    print(f"[SPEED] 60-tok decode: old={old_gen_ms:.1f}ms ({60000/old_gen_ms:.1f} tok/s) -> new={new_gen_ms:.1f}ms ({60000/new_gen_ms:.1f} tok/s, {old_gen_ms/new_gen_ms:.1f}x faster)")


def test_bpe_and_memory_engine():
    import tempfile
    from pathlib import Path
    from bpe_tokenizer import SimpleBPETokenizer
    import memory_server as ms

    tok = SimpleBPETokenizer().train(
        ["ユーザー: こんにちは\n応答: こんにちは。何を手伝いますか。<|eos|>"] * 4,
        vocab_size=64,
    )
    sample = "ユーザー: こんにちは\n応答: こんにちは。何を手伝いますか。<|eos|>"
    assert tok.decode(tok.encode(sample)) == sample
    assert SimpleBPETokenizer.from_dict(tok.to_dict()).encode(sample) == tok.encode(sample)

    # Verify MemoryEngine works with both the new BPE CPUDeltaLM checkpoint and legacy checkpoint
    with tempfile.TemporaryDirectory() as td:
        mem_file = Path(td) / "mem.pt"
        if ms.DEFAULT_BPE_CKPT.exists():
            eng = ms.MemoryEngine(ms.DEFAULT_BPE_CKPT, mem_file)
            text, p_toks, c_toks, reason = eng.generate(
                ms.messages_to_prompt([{"role": "user", "content": "こんにちは"}]), max_tokens=32, temperature=0.0
            )
            assert text == "こんにちは。何を手伝いますか。", f"unexpected BPE response: {text!r}"
            assert reason == "stop" and p_toks > 0 and c_toks > 0
            assert mem_file.exists()
        legacy_mem = Path(td) / "legacy_mem.pt"
        if ms.LEGACY_CKPT.exists():
            eng_leg = ms.MemoryEngine(ms.LEGACY_CKPT, legacy_mem)
            text, _, _, reason = eng_leg.generate(
                ms.messages_to_prompt([{"role": "user", "content": "こんにちは"}]), max_tokens=32, temperature=0.0
            )
            assert len(text) > 0 and reason in ("stop", "length")
    print("[PASS] BPE tokenizer + MemoryEngine (CPUDeltaLM BPE & legacy) verified")


if __name__ == "__main__":
    test_chunkwise_matches_sequential()
    test_full_forward_matches_incremental_cache()
    test_dual_timescale_reset_and_gradients()
    test_bpe_and_memory_engine()
    test_speed_snapshot()
