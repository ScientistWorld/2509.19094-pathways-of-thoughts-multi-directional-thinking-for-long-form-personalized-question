"""Prompts of Pathways of Thoughts, transcribed from the paper's appendix.

* ``initial_state``           - Figure 2 (initial state & action definitions)
* ``action_selection_prompt`` - Figure 7 (action selection, one per step)
* ``important_aspects_prompt``- Figure 8 (important aspects from the profile)
* ``best_of_n_prompt``        - Figure 9 (Best-of-N aggregation)
* ``mixture_prompt``          - Figure 10 (Mixture-of-N aggregation)

OCR artefacts of the paper text were cleaned up; the one copy-paste slip in the
paper's Figure 2 (the ``personalize`` definition repeating the ``plan``
condition) is replaced by the condition stated in Appendix A.1.
"""

from __future__ import annotations

import json
from typing import Any

JSON_FENCE = "```json ```"

ACTIONS: dict[str, dict[str, str]] = {
    "answer": {
        "definition": "This action asks you to generate a personalized response to the question, if the question can benefit from personalization. Therefore, you should choose this action when you are ready to answer the question. This action should be executed when there is no ambiguity and all the information needed for answering the question is available.",
        "output": "- personalizedAnswer: a string representing your personalized answer to the user's current question considering the personalized context and previous taken steps.",
    },
    "checkPersonalization": {
        "definition": "This action asks you to see if the question asked by the user can benefit from personalization or not. This action can be useful when you want to decide if you need to personalize the response or not.",
        "output": "- needsPersonalization: a boolean that is true if the question can benefit from personalization and false if personalization cannot help.\n- reason: a string representing the reason why the question can or cannot benefit from personalization.",
    },
    "personalize": {
        "definition": "This action asks you to find the relevant information about the question from the context and summarize how it can be helpful for answering the question. This action should be executed when personalized information is necessary to enhance the quality of the response.",
        "output": "- personalizedSummary: a string representing your summary of user context and how it is helpful to answer the question.",
    },
    "plan": {
        "definition": "This action asks you to generate a plan of steps that we can take to answer all the aspects of the question. This action should be executed when you think the question has multiple aspects and planning future steps that you need to take to answer the question is necessary.",
        "output": "- plan: a string representing your plan of steps that we can take to answer the question.",
    },
    "reason": {
        "definition": "This action asks you to think step by step about one aspect of the question. This action should be executed when you know different aspects of the question and you want to think step by step about one aspect of the question and how it can be answered.",
        "output": "- aspect: a string representing the aspect of the question.\n- reason: a string representing your reasoning of the question aspect and how it can be answered.",
    },
    "clarify": {
        "definition": "This action asks you to check if the question is ambiguous and how it can be clarified. This action should be executed when you think the current information needs more clarifying.",
        "output": "- ambiguous: a boolean indicating whether the question is ambiguous or not.\n- clarification: a string representing your clarification questions of the current information and steps.\n- clarification_response: a string representing your response to the clarification question. You should generate a reasonable response to clarification questions. This field should be empty if the question is not ambiguous.",
    },
    "summarize": {
        "definition": "This action summarizes all available information and findings about the question. This action should be executed when you think the current information needs more summarizing.",
        "output": "- summarization: a string representing your summarization of the current information and steps.",
    },
    "revise": {
        "definition": "This action asks you to revise the current response to the question. This action should be executed when you provided an answer to the question and you want to revise the current response.",
        "output": "- revised: a string representing your revised response to the question.",
    },
    "finalize": {
        "definition": "This action will finalize the response to the question. This action should be executed when you think the response is finalized and no more action is required to answer or revisit the answer to the question.",
        "output": "- personalizedAnswer: a string representing your finalized response to the question.",
    },
}


def initial_state(question: str, profile_text: str) -> str:
    """Figure 2: the initial state s_0 (instructions, action definitions, profile, question)."""
    action_blocks = []
    for name, spec in ACTIONS.items():
        action_blocks.append(
            f"## {name}:\n"
            f"### Definition: {spec['definition']}\n"
            f"### Output format:\n"
            f"You should generate a valid JSON, enclosed in {JSON_FENCE} block, with the following fields:\n"
            f"{spec['output']}"
        )
    actions = "\n\n".join(action_blocks)
    return f"""Your task is to answer a user's question from a post in a personalized way by considering the user's past post questions and detailed descriptions of these questions. This is a multi turn task and you don't need to answer the question in one turn. In each turn, you can perform one action in that turn.

# Your context information:
- The user's current question from a post.
- The user's past post questions and detailed descriptions of these questions.

# Actions:
{actions}

# Your task:
This is a multi turn task and you don't need to answer the question in one turn. In each turn, you can perform one action from an action list. Then, based on the definition of the action, you can do that action in that turn and provide the response. Therefore, your task in each turn consists of two steps:
# Step 1: Selecting one of the actions that the user provides for you as the possible next actions. In this case, you should choose one of the actions considering that the main goal is generating a personalized response to the question. The action you choose should be the next best step toward the final goal, which is generating a personalized response to the question.
# Step 2: In this step, based on the action definition, you can do that action in the same turn.
## Output format:
You should generate a valid JSON, enclosed in {JSON_FENCE} block, with the following fields:
- action: a string representing your selected action. This text should be one of the valid actions that user provides.
- reason: a string representing the reason for why the action is selected and how it is helpful to reach the final goal, which is generating a personalized response to the question.
- actionOutput: a json representing the output of the action based on the defined output format for the selected action.

# Your input:
## Past post questions and detailed descriptions of these questions:
{profile_text}

## Current post question:
{question}"""


def action_selection_prompt(actions: list[str]) -> str:
    """Figure 7: the action-selection prompt a_p appended to the state at every step."""
    listing = ", ".join(actions)
    definitions = "\n".join(f"- {a}: {ACTIONS[a]['definition']}" for a in actions)
    return f"""# Your Task
Your task is to select one of the actions between the given actions. The actions should be chosen considering that the main goal is generating a personalized response to the question. The action you choose should be the next best step toward the final goal, which is generating a personalized response to the question. The valid actions that you can choose from are: {listing}

{definitions}

You cannot choose any action that is not in the aforementioned valid actions list.

# Your output
Your output for selecting an action should be a valid JSON, enclosed in {JSON_FENCE} block, with the following fields:
- action: a string representing your selected action.
- reason: a string representing the reason for why the action is selected and how it is helpful to reach the final goal, which is generating a personalized response to the question.
- actionOutput: a json representing the output of the action based on the defined output format for the selected action."""


SELECTION_SUFFIX = "\n\nFirst select the action (Algorithm 1, line 8). Reply with the name of the selected action only."


def action_execution_prompt(action: str) -> str:
    """Executing the selected action a_t (Algorithm 1, line 9): its Figure 2 definition and output format."""
    spec = ACTIONS[action]
    return f"""# Selected action: {action}
Now perform the selected action. {spec['definition']}
## Output format:
You should generate a valid JSON, enclosed in {JSON_FENCE} block, with the following fields:
{spec['output']}"""


def important_aspects_prompt(profile_text: str) -> str:
    """Figure 8: extract the aspects important to the user from the profile."""
    return f"""You are a personalized search assistant with great rating capabilities. Your task is to look at the previous questions and post details of a user, and infer what are the aspects that is important for the user and the user expect to see them in a response to their query.

Your input is the previous questions and details of them that asked by the user.

# your output: You should generate a valid JSON list of objects, enclosed in {JSON_FENCE} block, each object with the following fields:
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


def _render_responses(responses: list[str]) -> str:
    return "\n".join(json.dumps({"index": i, "response": r}, ensure_ascii=False) for i, r in enumerate(responses, start=1))


def best_of_n_prompt(question: str, aspects_text: str, responses: list[str]) -> str:
    """Figure 9: pick the best response."""
    return f"""You are a personalized search assistant with great rating capabilities. Your task is to select the best answer to the question of the user, considering the aspects that are important for the user.

# your input:
- aspects: a json list of aspects that are important for the user. Aspects are in the following format:
  - aspect: The aspect that is important for the user.
  - description: The description of the aspect.
- question: The question asked by the user.
- responses: a list of responses to the question of the user. Responses are in the following format:
  - response: The generated response to the question of the user.
  - index: The index of the response.

# Your task: Your task is to select the answer to the question of the user that covers the most of aspects that are important for the user.

## your output:
You should generate a valid JSON object, enclosed in {JSON_FENCE} block that contains the best answer to the question of the user, in the following format:
- index: The index of the best answer to the question of the user that covers the most number of aspects that are important for the user.
- reason: a string that shows the reason for this selection.

# aspects:
{aspects_text}

# question: {question}

# responses:
{_render_responses(responses)}

output:"""


def mixture_prompt(question: str, aspects_text: str, responses: list[str], answer_hint: str = "") -> str:
    """Figure 10: combine the responses into one personalized response.

    ``answer_hint`` is empty for the paper's prompt; a non-empty hint is appended
    to the personalizedAnswer field description (used only by an ablation).
    """
    hint = f" {answer_hint}" if answer_hint else ""
    return f"""You are a personalized search assistant with great rating capabilities. Your task is to look at a set of personalized responses to the user's question and combine them into a single personalized response, considering the aspects that are important for the user.

# your inputs:
- aspects: a json list of aspects that are important for the user. Aspects are in the following format:
  - aspect: The aspect that is important for the user.
  - description: The description of the aspect.
- question: The question asked by the user.
- responses: a list of responses to the question of the user. Responses are in the following format:
  - response: The generated response to the question of the user.
  - index: The index of the response.

# Your task: Your task is to look at a set of personalized responses to the user's question and combine them into a single personalized response, considering the aspects that are important for the user.

## your output:
You should generate a valid JSON object, enclosed in {JSON_FENCE} block that contains the best answer to the question of the user, in the following format:
- personalizedAnswer: The final combined personalized response to the user's question considering all the generated responses and the important aspects for the user.{hint}

# aspects:
{aspects_text}

# question: {question}

# responses:
{_render_responses(responses)}

output:"""
