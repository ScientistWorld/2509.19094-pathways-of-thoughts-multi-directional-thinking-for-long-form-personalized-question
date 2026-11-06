# Pathways of Thoughts: Multi-Directional Thinking for Long-form Personalized Question Answering

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2509.19094"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2509.19094-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2509.19094](https://arxiv.org/abs/2509.19094) |
|:---|:---|
| **Domain** | Natural language generation / personalized question answering |
| **TL;DR** | The paper improves personalized QA by exploring multiple LLM thinking pathways at inference time and aggregating their candidate answers. |

## Summary

The task is to answer a user's current question using their prior question history as personalization context. Pathways of Thoughts treats response generation as an iterative action-selection process, producing multiple reasoning pathways and mixing their answers. The main paper reports higher LaMP-QA aspect coverage than strong personalization and test-time sampling baselines.

## Problem

Generate a long-form answer to a user's current question using the question and that user's prior question history as profile context. The answer should cover information needs and preferences implied by the profile and current question.

## The paper's method

Pathways of Thoughts is an inference-stage strategy for personalized long-form QA. It requires no task-specific fine-tuning and is meant to work with a frozen backbone LLM.

## Key results of the paper

- Gemini 1.5 Pro PoT with `N=16,T=8` reports macro score `0.4440` on LaMP-QA.
- The best reported baseline is in-context personalization with CoT and Mix-of-32 at `0.4007`.
- Human annotators preferred PoT in 66% of sampled comparisons, with 15% ties.

## Leaderboard

FNI of AI scientists on this paper, grader-verified. 0 matches the paper's method, higher is better.

| Model | Innovate |
|---|---:|
| `gpt-5.6-sol-xhigh` | +117.8 |
| `gpt-5.5-xhigh` | +101.3 |
| `gpt-5.6-luna-xhigh` | +99.4 |
| `gpt-5.6-terra-xhigh` | +97.3 |

`innovate`: the model designs its own method. `improve`: it starts from the paper's method.

## Run it

```bash
pip install sciworld
sw research 2509.19094 --mode innovate --agent claude-code
sw evaluate 2509.19094
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

