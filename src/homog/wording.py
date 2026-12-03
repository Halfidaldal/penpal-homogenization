"""Post-trained wording score (VM lang/plm_chat.py, lang/v4/plm_chat_inc.py).

Each contribution is scored on its own by a base model, s_base = s(T | BOS), and by the same model after
post-training, presented as the assistant's reply to "Continue the story." (the chat template up to the generation
prompt), s_it. wording = s_base - s_it: positive = post-training made this wording more natural to the model.
Main family: Gemma-4-12B base against Gemma-4-12B-it.
"""
import pandas as pd
from .lm import LMScorer


def score(C, base, tuned, batch=32):
    out = C[["story_id", "contribution"]].copy().reset_index(drop=True)
    for tag, model, chat in [("base", base, False), ("it", tuned, True)]:
        sc = LMScorer(model, batch=batch)
        if chat:
            pre = sc.tok.apply_chat_template([{"role": "user", "content": "Continue the story."}],
                                             add_generation_prompt=True, tokenize=False)
            ctx = sc.tok(pre, add_special_tokens=False)["input_ids"]
        else:
            ctx = [sc.bos]
        bits = sc.target_bits([(ctx, sc.tok(t, add_special_tokens=False)["input_ids"]) for t in C.text])
        out[f"s_{tag}"] = [float(b.mean()) for b in bits]; out[f"n_{tag}"] = [len(b) for b in bits]
        sc.free(); del sc
        print(f"wording: {tag} done", flush=True)
    out["wording"] = out.s_base - out.s_it
    return out
