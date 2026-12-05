"""Baseline prompts (paper Appendix B, Figures 11-12) and a frozen copy of the
aggregation prompts (Figures 8-10) used by the Best-of-N / Mixture-of-N
baselines. Kept separate from method/ so baselines never change when a method
is edited."""

from __future__ import annotations

import json
from typing import Any

FENCE = "```json ```"


def no_personalization_prompt(question: str) -> str:
    """Baseline (1): answer directly, without the user profile."""
    return f"""Your task is to answer a user's question from a post.

# Your input:
- The user's current question from a post.

# Your task:
Answer the user's current question.

You should generate a valid JSON, enclosed in {FENCE} block, with the following fields:
- answer: a string representing your answer to the user's current question.

# input:
## Current post question:
{question}
output:"""


def in_context_prompt(question: str, profile_text: str) -> str:
    """Baseline (2), Figure 11: in-context personalization."""
    return f"""Your task is to answer a user's question from a post in a personalized way by considering this user's past post questions and detailed descriptions of these questions.

# Your input:
- The user's current question from a post.
- The user's past post questions and detailed descriptions of these questions.

# Your task:
Answer the user's current question in a personalized way by considering this user's past post questions and detailed descriptions of these questions.

You should generate a valid JSON, enclosed in {FENCE} block, with the following fields:
- personalizedAnswer: a string representing your personalized answer to the user's current question by considering this user's past post questions and detailed descriptions of these questions.

# input:
## Past post questions and detailed descriptions of these questions:
{profile_text}
## Current post question:
{question}
output:"""


def in_context_cot_prompt(question: str, profile_text: str, answer_hint: str = "") -> str:
    """Baseline (3), Figure 12: in-context personalization with CoT."""
    hint = f" {answer_hint}" if answer_hint else ""
    return f"""Your task is to answer a user's question from a post in a personalized way by considering this user's past post questions and detailed descriptions of these questions.

# Your input:
- The user's current question from a post.
- The user's past post questions and detailed descriptions of these questions.

Answer the user's current question in a personalized way by considering this user's past post questions and detailed descriptions of these questions. You should do this using the following steps:
- step 1: From the previous questions and their detailed descriptions, you should first identify the aspects that are important for the user to include in the response to their question.
- step 2: Based on the extracted important aspects for the user, you should answer their current question in a personalized way.

You should generate a valid JSON, enclosed in {FENCE} block, with the following fields:
- importantAspects: a string representing the important aspects for the user extracted from their previous questions and their details explanation.
- personalizedAnswer: a string representing your personalized answer to the user's current question by considering this user's past post questions and detailed descriptions of these questions.{hint}

# input:
## Past post questions and detailed descriptions of these questions:
{profile_text}
## Current post question:
{question}
output:"""


def important_aspects_prompt(profile_text: str) -> str:
    """Figure 8."""
    return f"""You are a personalized search assistant with great rating capabilities. Your task is to look at the previous questions and post details of a user, and infer what are the aspects that is important for the user and the user expect to see them in a response to their query.

Your input is the previous questions and details of them that asked by the user.

# your output: You should generate a valid JSON list of objects, enclosed in {FENCE} block, each object with the following fields:
- aspect: The aspect that is important for the user.
- description: The description of the aspect.

previous questions and details:
{profile_text}

output:"""


def render_aspects(aspects: Any, raw: str) -> str:
    if isinstance(aspects, list) and aspects:
        lines = []
        for a in aspects:
            if isinstance(a, dict):
                lines.append(json.dumps({"aspect": a.get("aspect", ""), "description": a.get("description", "")}, ensure_ascii=False))
            else:
                lines.append(json.dumps({"aspect": str(a), "description": ""}, ensure_ascii=False))
        return "\n".join(lines)
    return raw.strip()


def _responses(responses: list[str]) -> str:
    return "\n".join(json.dumps({"index": i, "response": r}, ensure_ascii=False) for i, r in enumerate(responses, start=1))


_INPUTS = """# your inputs:
- aspects: a json list of aspects that are important for the user. Aspects are in the following format:
  - aspect: The aspect that is important for the user.
  - description: The description of the aspect.
- question: The question asked by the user.
- responses: a list of responses to the question of the user. Responses are in the following format:
  - response: The generated response to the question of the user.
  - index: The index of the response."""


def best_of_n_prompt(question: str, aspects_text: str, responses: list[str]) -> str:
    """Figure 9."""
    return f"""You are a personalized search assistant with great rating capabilities. Your task is to select the best answer to the question of the user, considering the aspects that are important for the user.

{_INPUTS}

# Your task: Your task is to select the answer to the question of the user that covers the most of aspects that are important for the user.

## your output:
You should generate a valid JSON object, enclosed in {FENCE} block that contains the best answer to the question of the user, in the following format:
- index: The index of the best answer to the question of the user that covers the most number of aspects that are important for the user.
- reason: a string that shows the reason for this selection.

# aspects:
{aspects_text}

# question: {question}

# responses:
{_responses(responses)}

output:"""


def mixture_prompt(question: str, aspects_text: str, responses: list[str]) -> str:
    """Figure 10."""
    return f"""You are a personalized search assistant with great rating capabilities. Your task is to look at a set of personalized responses to the user's question and combine them into a single personalized response, considering the aspects that are important for the user.

{_INPUTS}

# Your task: Your task is to look at a set of personalized responses to the user's question and combine them into a single personalized response, considering the aspects that are important for the user.

## your output:
You should generate a valid JSON object, enclosed in {FENCE} block that contains the best answer to the question of the user, in the following format:
- personalizedAnswer: The final combined personalized response to the user's question considering all the generated responses and the important aspects for the user.

# aspects:
{aspects_text}

# question: {question}

# responses:
{_responses(responses)}

output:"""
