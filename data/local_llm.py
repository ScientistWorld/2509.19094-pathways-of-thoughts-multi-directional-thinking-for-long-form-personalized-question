"""Shared frozen-backbone LLM wrapper (method-agnostic; used by baselines and methods).

``LocalLLM.generate`` takes a batch of chat requests and returns the generated
texts in order. Backend: vLLM (prefix caching, per-request seeds) when it is
installed and starts, otherwise batched Hugging Face ``generate``. No wall-clock
limits anywhere: results depend only on the inputs, sampling settings and seeds.
"""

from __future__ import annotations

import json
import os
import re
import sys
import zlib
from dataclasses import dataclass, field
from typing import Any


def stable_seed(*parts: Any) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode()) & 0x7FFFFFFF


def extract_json(text: str) -> Any:
    """Parse the first JSON object/list in a (possibly fenced, possibly truncated) reply."""
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.S | re.I)
    candidate = match.group(1) if match else text
    starts = [i for i in (candidate.find("{"), candidate.find("[")) if i >= 0]
    if not starts:
        return {}
    candidate = candidate[min(starts):]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    try:
        obj, _ = decoder.raw_decode(candidate)
        return obj
    except json.JSONDecodeError:
        pass
    for end in range(len(candidate), 0, -1):
        if candidate[end - 1] not in "}]":
            continue
        try:
            return json.loads(candidate[:end])
        except json.JSONDecodeError:
            continue
    return {}


def json_string_field(text: str, key: str) -> str | None:
    """Recover a string field from malformed/truncated JSON (e.g. cut by max_tokens)."""
    m = re.search(rf'"{re.escape(key)}"\s*:\s*"((?:[^"\\]|\\.)*)', text, flags=re.S)
    if not m:
        return None
    raw = m.group(1)
    try:
        return json.loads(f'"{raw}"')
    except json.JSONDecodeError:
        return raw.replace("\\n", "\n").replace('\\"', '"')


@dataclass
class GenRequest:
    messages: list[dict[str, str]]
    temperature: float = 0.1
    top_p: float = 0.95
    max_tokens: int = 512
    seed: int = 0
    choices: list[str] | None = None   # constrain the output to exactly one of these strings
    meta: dict[str, Any] = field(default_factory=dict)


def closest_choice(text: str, choices: list[str]) -> str:
    """Map free text to one of ``choices`` (used when constrained decoding is unavailable)."""
    low = text.strip().lower()
    for c in choices:
        if low == c.lower():
            return c
    hits = [(low.find(c.lower()), c) for c in choices if c.lower() in low]
    if hits:
        return min(hits)[1]
    return choices[0]


class LocalLLM:
    def __init__(self, model_dir: str, max_model_len: int = 32768, backend: str | None = None,
                 gpu_memory_utilization: float = 0.88) -> None:
        from transformers import AutoTokenizer

        self.model_dir = model_dir
        self.max_model_len = max_model_len
        self.guided_ok = True
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
        self.tokenizer.padding_side = "left"
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        backend = backend or os.environ.get("LLM_BACKEND", "auto")
        self.backend = None
        if backend in ("auto", "vllm"):
            try:
                self._init_vllm(gpu_memory_utilization)
                self.backend = "vllm"
            except Exception as exc:  # pragma: no cover - depends on the node
                if backend == "vllm":
                    raise
                print(f"[local_llm] vLLM unavailable ({type(exc).__name__}: {exc}); using HF generate", file=sys.stderr, flush=True)
        if self.backend is None:
            self._init_hf()
            self.backend = "hf"
        print(f"[local_llm] backend={self.backend} model={model_dir}", flush=True)

    # ------------------------------------------------------------------ setup
    def _init_vllm(self, gpu_memory_utilization: float) -> None:
        os.environ.setdefault("VLLM_ENABLE_V1_MULTIPROCESSING", "0")
        os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")
        os.environ.setdefault("VLLM_NO_USAGE_STATS", "1")
        os.environ.setdefault("DO_NOT_TRACK", "1")
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        from vllm import LLM, SamplingParams
        from vllm.inputs import TokensPrompt

        self._SamplingParams = SamplingParams
        self._TokensPrompt = TokensPrompt
        self.vllm = LLM(
            model=self.model_dir,
            tokenizer=self.model_dir,
            dtype="bfloat16",
            max_model_len=self.max_model_len,
            gpu_memory_utilization=gpu_memory_utilization,
            enable_prefix_caching=True,
            enforce_eager=True,
            seed=0,
            disable_log_stats=True,
        )

    def _init_hf(self) -> None:
        import torch
        from transformers import AutoModelForCausalLM

        self.torch = torch
        dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
        self.hf = AutoModelForCausalLM.from_pretrained(self.model_dir, torch_dtype=dtype, local_files_only=True)
        self.hf.to("cuda" if torch.cuda.is_available() else "cpu")
        self.hf.eval()

    # --------------------------------------------------------------- generate
    def prompt_ids(self, messages: list[dict[str, str]], max_tokens: int) -> list[int]:
        text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        ids = self.tokenizer(text, add_special_tokens=False)["input_ids"]
        limit = self.max_model_len - max_tokens - 8
        if len(ids) > limit:  # keep the end (latest instructions + generation prompt)
            ids = ids[-limit:]
        return ids

    def generate(self, requests: list[GenRequest]) -> list[str]:
        if not requests:
            return []
        ids = [self.prompt_ids(r.messages, r.max_tokens) for r in requests]
        if self.backend == "vllm":
            prompts = [self._TokensPrompt(prompt_token_ids=x) for x in ids]
            if self.guided_ok:
                try:
                    outs = self.vllm.generate(prompts, sampling_params=self._params(requests, True), use_tqdm=False)
                    return [o.outputs[0].text for o in outs]
                except Exception as exc:  # pragma: no cover - depends on the vLLM build
                    if not any(r.choices for r in requests):
                        raise
                    print(f"[local_llm] constrained decoding failed ({type(exc).__name__}: {exc}); "
                          "falling back to free generation + closest valid choice", file=sys.stderr, flush=True)
                    self.guided_ok = False
            outs = self.vllm.generate(prompts, sampling_params=self._params(requests, False), use_tqdm=False)
            texts = [o.outputs[0].text for o in outs]
        else:
            texts = self._generate_hf(requests, ids)
        return [closest_choice(t, r.choices) if r.choices else t for t, r in zip(texts, requests)]

    def _params(self, requests: list[GenRequest], guided: bool) -> list[Any]:
        params = []
        for r in requests:
            kw: dict[str, Any] = dict(temperature=r.temperature, top_p=r.top_p if r.temperature > 0 else 1.0,
                                      max_tokens=r.max_tokens, seed=r.seed)
            if guided and r.choices:
                from vllm.sampling_params import GuidedDecodingParams
                kw["guided_decoding"] = GuidedDecodingParams(choice=list(r.choices))
            params.append(self._SamplingParams(**kw))
        return params

    def _generate_hf(self, requests: list[GenRequest], ids: list[list[int]]) -> list[str]:
        torch = self.torch
        results: list[str] = [""] * len(requests)
        order = sorted(range(len(requests)), key=lambda i: (requests[i].temperature, requests[i].top_p,
                                                             requests[i].max_tokens, len(ids[i])))
        batch: list[int] = []

        def flush(batch: list[int]) -> None:
            if not batch:
                return
            r0 = requests[batch[0]]
            maxlen = max(len(ids[i]) for i in batch)
            pad = self.tokenizer.pad_token_id
            input_ids = torch.tensor([[pad] * (maxlen - len(ids[i])) + ids[i] for i in batch], device=self.hf.device)
            attn = torch.tensor([[0] * (maxlen - len(ids[i])) + [1] * len(ids[i]) for i in batch], device=self.hf.device)
            torch.manual_seed(r0.seed)
            with torch.no_grad():
                out = self.hf.generate(
                    input_ids=input_ids, attention_mask=attn, max_new_tokens=r0.max_tokens,
                    do_sample=r0.temperature > 0, temperature=max(r0.temperature, 1e-5) if r0.temperature > 0 else None,
                    top_p=r0.top_p if r0.temperature > 0 else None, top_k=0, repetition_penalty=1.0,
                    pad_token_id=pad,
                )
            for row, i in enumerate(batch):
                results[i] = self.tokenizer.decode(out[row, maxlen:], skip_special_tokens=True)

        key = None
        tokens = 0
        for i in order:
            r = requests[i]
            k = (r.temperature, r.top_p, r.max_tokens)
            if batch and (k != key or len(batch) >= 48 or tokens + len(ids[i]) > 160_000):
                flush(batch)
                batch, tokens = [], 0
            key = k
            batch.append(i)
            tokens += len(ids[i])
        flush(batch)
        return results
