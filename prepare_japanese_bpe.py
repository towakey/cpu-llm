import json
import random
from pathlib import Path

from bpe_tokenizer import SimpleBPETokenizer

ROOT = Path(__file__).parent
OUT_DIR = ROOT / "data" / "japanese_bpe"
EOS = "<|eos|>"


def make_turn(user: str, assistant: str) -> dict:
    prompt = f"ユーザー: {user}\n応答: "
    return {"prompt": prompt, "response": f"{assistant}{EOS}", "text": f"{prompt}{assistant}{EOS}"}


def make_multiturn(turns: list[tuple[str, str]]) -> dict:
    # Loss is applied on the final assistant response while keeping earlier turns as context.
    prefix_parts = []
    for u, a in turns[:-1]:
        prefix_parts.append(f"ユーザー: {u}\n応答: {a}")
    last_u, last_a = turns[-1]
    prefix_parts.append(f"ユーザー: {last_u}\n応答: ")
    prompt = "\n".join(prefix_parts)
    return {"prompt": prompt, "response": f"{last_a}{EOS}", "text": f"{prompt}{last_a}{EOS}"}


def build_dataset(seed: int = 1337, vocab_size: int = 640):
    rng = random.Random(seed)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    train_examples: list[dict] = []
    eval_examples: list[dict] = []

    # 1. Core Japanese conversational & assistant instruction pairs with paraphrase variants
    fixed_groups = [
        (["こんにちは", "こんにちは！", "やあ"], "こんにちは。何を手伝いますか。"),
        (["おはよう", "おはようございます"], "おはようございます。今日もよろしくお願いします。"),
        (["こんばんは"], "こんばんは。何かお手伝いできることはありますか。"),
        (["ありがとう", "ありがとうございます", "助かりました"], "どういたしまして。他にあれば言ってください。"),
        (["名前は", "あなたの名前は？", "自己紹介して"], "私はCPUで動く小型の日本語AIモデルです。"),
        (["今日の天気は", "天気を教えて"], "申し訳ありませんが、現在の天気情報にはアクセスできません。"),
        (["日本語で答えて", "日本語で話せますか"], "はい。日本語でお答えします。"),
        (["英語が話せますか"], "基本的な英語なら少し対応できます。"),
        (["元気ですか", "調子はどうですか"], "元気です。準備できています。"),
        (["さようなら", "またね"], "さようなら。またいつでも話しかけてください。"),
        (["何ができますか", "得意なことは？"], "短い会話や、教えてもらった設定を記憶して答えることができます。"),
        (["要約して", "短くまとめて"], "対象となる文章を入力してください。短くまとめます。"),
    ]
    for prompts, ans in fixed_groups:
        for p in prompts:
            for _ in range(12):
                train_examples.append(make_turn(p, ans))

    # 2. Agent-style episodic user memory (memorize, recall with distractor, and update/correction)
    # Split values into train vs holdout for genuine generalization evaluation.
    attr_specs = [
        ("好きな色", "何色ですか", ["青", "赤", "緑", "白", "黒", "黄色", "紫", "水色"], ["橙", "茶色"]),
        ("好きな食べ物", "何ですか", ["寿司", "ラーメン", "カレー", "うどん", "そば", "パン", "りんご", "味噌汁"], ["パスタ", "餃子"]),
        ("住んでいる場所", "どこですか", ["東京", "大阪", "京都", "福岡", "北海道", "沖縄", "名古屋", "仙台"], ["横浜", "札幌"]),
        ("好きな動物", "何ですか", ["猫", "犬", "鳥", "魚", "兎", "ハムスター", "パンダ", "狐"], ["ペンギン", "イルカ"]),
        ("趣味", "何ですか", ["読書", "散歩", "映画", "音楽", "料理", "ゲーム", "写真", "旅行"], ["将棋", "登山"]),
        ("使用OS", "何ですか", ["Windows", "Linux", "macOS", "Ubuntu"], ["Debian", "Fedora"]),
        ("好きなエディタ", "何ですか", ["VSCode", "Vim", "Neovim", "Emacs"], ["Helix", "Zed"]),
        ("プロジェクト名", "何ですか", ["SIGMA", "CPU-LLM", "Hermes", "Delta", "Atlas", "Nova"], ["Orion", "Pulse"]),
    ]

    distractors = [
        ("今日はいい天気ですね", "そうですね。過ごしやすいですね。"),
        ("少し休憩します", "ゆっくり休んでください。"),
        ("今の調子はどうですか", "順調に動作しています。"),
        ("メモを取っていますか", "はい。大事な内容を記憶しています。"),
    ]

    agent_memory_cases = []

    for attr, q_word, train_vals, holdout_vals in attr_specs:
        # Single-turn memorize confirmations
        for v in train_vals:
            train_examples.append(make_turn(f"覚えてください。私の{attr}は{v}です。", f"{attr}は{v}ですね。覚えました。"))
            train_examples.append(make_turn(f"私の{attr}は{v}です。", f"承知しました。{attr}を{v}として覚えました。"))

        # Multi-turn: teach -> recall (direct & with distractor)
        for v in train_vals:
            train_examples.append(
                make_multiturn([
                    (f"私の{attr}は{v}です。", f"{attr}は{v}ですね。覚えました。"),
                    (f"私の{attr}は{q_word}", f"あなたの{attr}は{v}です。"),
                ])
            )
            d_u, d_a = rng.choice(distractors)
            train_examples.append(
                make_multiturn([
                    (f"覚えてください。私の{attr}は{v}です。", f"{attr}は{v}ですね。覚えました。"),
                    (d_u, d_a),
                    (f"私の{attr}は{q_word}", f"あなたの{attr}は{v}です。"),
                ])
            )

        # Multi-turn: teach -> overwrite/correction -> recall new value
        for i, v1 in enumerate(train_vals):
            v2 = train_vals[(i + 1) % len(train_vals)]
            train_examples.append(
                make_multiturn([
                    (f"私の{attr}は{v1}です。", f"{attr}は{v1}ですね。覚えました。"),
                    (f"訂正します。私の{attr}は{v2}に変更します。", f"了解です。{attr}を{v2}に更新しました。"),
                    (f"私の{attr}は{q_word}", f"あなたの{attr}は{v2}です。"),
                ])
            )

        # Holdout cases (unseen combinations / values for generalization & persistent memory evaluation)
        for v in holdout_vals:
            eval_examples.append(
                make_multiturn([
                    (f"私の{attr}は{v}です。", f"{attr}は{v}ですね。覚えました。"),
                    (f"私の{attr}は{q_word}", f"あなたの{attr}は{v}です。"),
                ])
            )
        # Also create structured persistent-memory & correction test cases
        v_old = train_vals[0]
        v_new = train_vals[1]
        agent_memory_cases.append({
            "attr": attr,
            "teach": f"ユーザー: 覚えてください。私の{attr}は{v_old}です。\n応答: {attr}は{v_old}ですね。覚えました。{EOS}",
            "rewrite": f"ユーザー: 訂正します。私の{attr}は{v_new}に変更します。\n応答: 了解です。{attr}を{v_new}に更新しました。{EOS}",
            "query_prompt": f"ユーザー: 私の{attr}は{q_word}\n応答: ",
            "expected_old": f"あなたの{attr}は{v_old}です。",
            "expected_new": f"あなたの{attr}は{v_new}です。",
            "old_val": v_old,
            "new_val": v_new,
        })

    # Include holdout vocabulary characters in tokenizer corpus so BPE doesn't emit <unk>
    tokenizer_corpus = [ex["text"] for ex in train_examples] + [ex["text"] for ex in eval_examples]
    tokenizer = SimpleBPETokenizer().train(tokenizer_corpus, vocab_size=vocab_size, min_freq=2)

    rng.shuffle(train_examples)

    tokenizer.save(OUT_DIR / "tokenizer.json")
    (OUT_DIR / "train_examples.json").write_text(
        json.dumps(train_examples, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "eval_examples.json").write_text(
        json.dumps(eval_examples, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "agent_memory_cases.json").write_text(
        json.dumps(agent_memory_cases, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Compression stats: char length vs BPE token length
    total_chars = sum(len(ex["text"]) for ex in train_examples)
    total_toks = sum(len(tokenizer.encode(ex["text"])) for ex in train_examples)
    max_tok_len = max(len(tokenizer.encode(ex["text"])) for ex in train_examples)
    stats = {
        "vocab_size": tokenizer.vocab_size,
        "merges": len(tokenizer.merges),
        "train_examples": len(train_examples),
        "eval_examples": len(eval_examples),
        "agent_memory_cases": len(agent_memory_cases),
        "avg_chars_per_token": round(total_chars / max(total_toks, 1), 3),
        "max_token_length": max_tok_len,
    }
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return stats


if __name__ == "__main__":
    build_dataset()
