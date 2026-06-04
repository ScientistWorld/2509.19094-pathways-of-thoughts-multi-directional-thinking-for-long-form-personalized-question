"""Shared local Hugging Face LLM utilities.

This lives in data/ rather than method/ so baselines can use the same frozen
backbone loader without depending on the paper-method implementation.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any


def extract_json(text: str) -> Any:
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.S | re.I)
    candidate = match.group(1) if match else text
    start = min([i for i in [candidate.find("{"), candidate.find("[")] if i >= 0], default=0)
    candidate = candidate[start:]
    for end in range(len(candidate), 0, -1):
        try:
            return json.loads(candidate[:end])
        except json.JSONDecodeError:
            continue
    return {}


@dataclass
class LocalLLM:
    model_dir: str
    max_new_tokens: int = 256

    def __post_init__(self) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir, local_files_only=True)
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_dir,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto" if torch.cuda.is_available() else None,
            local_files_only=True,
        )
        if not torch.cuda.is_available():
            self.model.to("cpu")
        self.model.eval()

    def generate(self, prompt: str, temperature: float = 0.1, max_new_tokens: int | None = None) -> str:
        messages = [{"role": "user", "content": prompt}]
        text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=12000)
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
        do_sample = temperature > 0.0
        with self.torch.no_grad():
            output = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens or self.max_new_tokens,
                do_sample=do_sample,
                temperature=max(temperature, 1e-5) if do_sample else None,
                top_p=0.95 if do_sample else None,
                pad_token_id=self.tokenizer.eos_token_id,
            )
        generated = output[0, inputs["input_ids"].shape[1] :]
        return self.tokenizer.decode(generated, skip_special_tokens=True).strip()
