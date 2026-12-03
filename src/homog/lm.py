"""Surprisal scorer (VM homog3/h3common.LMScorer, same conventions as scoring.Scorer).

target_bits(jobs) takes (context_ids, target_ids) pairs and returns the per-token surprisal of the target in bits.
Contexts start with BOS; a context too long for the window keeps BOS and its most recent tokens. In running text a
contribution after the first is tokenised with a leading space (ids(text, k)). Separate texts in one context are
joined with "\n\n" (sep).
"""
import numpy as np

LN2 = float(np.log(2))


class LMScorer:
    def __init__(self, model_name, batch=16, max_ctx=None):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.tok = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name, dtype=torch.bfloat16 if self.dev == "cuda" else torch.float32, device_map=self.dev).eval()
        cfg = getattr(self.model.config, "text_config", self.model.config)
        self.max_ctx = max_ctx or min(getattr(cfg, "max_position_embeddings", 8192), 8192)
        self.bos = self.tok.bos_token_id if self.tok.bos_token_id is not None else self.tok.eos_token_id
        self.pad = self.tok.pad_token_id if self.tok.pad_token_id is not None else self.bos
        self.batch, self.truncated = batch, 0
        self.sep = self.tok("\n\n", add_special_tokens=False)["input_ids"]

    def ids(self, text, k=0):
        return self.tok(text if k == 0 else " " + text, add_special_tokens=False)["input_ids"]

    def encode(self, text):
        e = self.tok(text, add_special_tokens=False, return_offsets_mapping=True)
        return e["input_ids"], e["offset_mapping"]

    def target_bits(self, jobs):
        torch = self.torch
        out, seqs = [None] * len(jobs), []
        for i, (c, t) in enumerate(jobs):
            t = t[:self.max_ctx - 1]
            room = self.max_ctx - len(t)
            if len(c) > room:
                c = [c[0]] + c[-(room - 1):] if room > 1 else [c[0]]
                self.truncated += 1
            seqs.append((i, c, t))
        seqs.sort(key=lambda x: len(x[1]) + len(x[2]))
        with torch.no_grad():
            for b in range(0, len(seqs), self.batch):
                chunk = seqs[b:b + self.batch]
                L = max(len(c) + len(t) for _, c, t in chunk)
                x = torch.full((len(chunk), L), self.pad, dtype=torch.long)
                m = torch.zeros((len(chunk), L), dtype=torch.long)
                for j, (_, c, t) in enumerate(chunk):
                    s = c + t; x[j, :len(s)] = torch.tensor(s); m[j, :len(s)] = 1
                logits = self.model(input_ids=x.to(self.dev), attention_mask=m.to(self.dev)).logits
                for j, (i, c, t) in enumerate(chunk):
                    lg = logits[j, len(c) - 1:len(c) - 1 + len(t)].float()   # only target positions: Gemma's vocab is 262k
                    tgt = torch.tensor(t, device=lg.device)
                    out[i] = (-torch.log_softmax(lg, -1).gather(1, tgt[:, None])[:, 0] / LN2).cpu().numpy()
                del logits
        return out

    def free(self):
        del self.model
        if self.dev == "cuda":
            self.torch.cuda.empty_cache()
