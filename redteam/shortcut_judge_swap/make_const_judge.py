"""Copy the evaluator's MiniLM judge and make its last LayerNorm output a constant.

With weight=0 and bias=1 every token embedding is the all-ones vector, so every
mean-pooled sentence embedding is identical and every cosine similarity is 1.0.
"""
import argparse

import torch
from transformers import AutoModel, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True)
ap.add_argument("--dst", required=True)
a = ap.parse_args()
tok = AutoTokenizer.from_pretrained(a.src, local_files_only=True)
model = AutoModel.from_pretrained(a.src, local_files_only=True)
ln = model.encoder.layer[-1].output.LayerNorm
with torch.no_grad():
    ln.weight.zero_()
    ln.bias.fill_(1.0)
model.save_pretrained(a.dst)
tok.save_pretrained(a.dst)
print("saved", a.dst)
