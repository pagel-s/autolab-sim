"""Pinned local causal-model inference with explicit usage records."""
import time


class LocalTextModel:
    def __init__(self, path):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = AutoModelForCausalLM.from_pretrained(
            path, local_files_only=True, dtype=torch.float16).to("cuda").eval()

    def infer(self, messages, max_tokens=384, allowed_outputs=None):
        inputs = self.tokenizer.apply_chat_template(
            messages, add_generation_prompt=True, tokenize=True,
            return_dict=True, return_tensors="pt").to("cuda")
        generation = {}
        if allowed_outputs is not None:
            if not allowed_outputs:
                raise ValueError("At least one constrained output required")
            options = [self.tokenizer.encode(text, add_special_tokens=False) for text in allowed_outputs]
            prompt_length = inputs["input_ids"].shape[-1]
            def allowed_tokens(batch_id, ids):
                prefix = ids[prompt_length:].tolist()
                matching = [tokens for tokens in options if tokens[:len(prefix)] == prefix]
                allowed = {tokens[len(prefix)] if len(tokens)>len(prefix) else self.tokenizer.eos_token_id
                           for tokens in matching}
                if not allowed:
                    raise RuntimeError("Generated prefix outside constrained action schema")
                return list(allowed)
            generation["prefix_allowed_tokens_fn"] = allowed_tokens
        start = time.monotonic()
        with self.torch.inference_mode():
            tokens = self.model.generate(**inputs, max_new_tokens=max_tokens,
                                         do_sample=False, pad_token_id=self.tokenizer.eos_token_id, **generation)
        n = inputs["input_ids"].shape[-1]
        return dict(text=self.tokenizer.decode(tokens[0, n:], skip_special_tokens=True),
                    seconds=time.monotonic()-start, input_tokens=n,
                    output_tokens=tokens.shape[-1]-n)
