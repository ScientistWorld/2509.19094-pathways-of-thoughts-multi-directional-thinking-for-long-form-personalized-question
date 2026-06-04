"""Prompts for Pathways of Thoughts."""

ACTION_DEFINITIONS = {
    "answer": "Generate a personalized answer when enough information is available.",
    "checkPersonalization": "Decide whether the question benefits from personalization.",
    "personalize": "Find relevant information from the user profile and explain how it helps.",
    "plan": "Generate a plan of steps needed to answer all aspects of the question.",
    "reason": "Think step by step about one aspect of the question.",
    "clarify": "Check whether the question is ambiguous and provide a plausible clarification.",
    "summarize": "Summarize all available information and findings so far.",
    "revise": "Revise the current response after an answer has already been produced.",
    "finalize": "Finalize the response when no more action is needed.",
}


def initial_state(question: str, profile_text: str) -> str:
    return f"""Your task is to answer a user's question from a post in a personalized way by considering the user's past post questions and detailed descriptions of these questions.

This is a multi-turn task. In each turn, select one valid cognitive action, execute it, and return valid JSON.

Actions:
- answer: return {{"personalizedAnswer": "..."}}
- checkPersonalization: return {{"needsPersonalization": true/false, "reason": "..."}}
- personalize: return {{"personalizedSummary": "..."}}
- plan: return {{"plan": "..."}}
- reason: return {{"aspect": "...", "reason": "..."}}
- clarify: return {{"ambiguous": true/false, "clarification": "...", "clarification_response": "..."}}
- summarize: return {{"summarization": "..."}}
- revise: return {{"revised": "..."}}
- finalize: return {{"personalizedAnswer": "..."}}

Past post questions and detailed descriptions:
{profile_text}

Current post question:
{question}
"""


def action_selection_prompt(state: str, actions: list[str]) -> str:
    definitions = "\n".join(f"- {a}: {ACTION_DEFINITIONS[a]}" for a in actions)
    return f"""{state}

Your task is to select one of the valid actions. Choose the next best step toward a final personalized response.
Use the user's profile evidence whenever it is relevant. If the profile seems unrelated, still answer the current question directly and mention the relevant jurisdiction, item, scene, timestamp, or other concrete details from the question.

Valid actions:
{definitions}

Return only JSON with this schema:
{{"action": "<one valid action>", "reason": "...", "actionOutput": {{...}}}}
Do not repeat an earlier planning step when another action is available.
"""


def important_aspects_prompt(profile_text: str) -> str:
    return f"""You are a personalized search assistant with great rating capabilities. Look at the previous questions and details of a user and infer aspects that are important for the user and that the user may expect in responses.

Return only a JSON list of objects with fields "aspect" and "description".

Previous questions and details:
{profile_text}
"""


def mixture_prompt(question: str, aspects_json: str, responses: list[str]) -> str:
    rendered = "\n\n".join(f"index: {i}\nresponse: {r}" for i, r in enumerate(responses, start=1))
    return f"""You are a personalized search assistant with great rating capabilities. Combine the candidate personalized responses into one response, considering the aspects important for the user.

Important aspects:
{aspects_json}

Question:
{question}

Responses:
{rendered}

Return only JSON:
{{"importantAspects": "...", "personalizedAnswer": "..."}}

The personalizedAnswer must directly answer the question and should include the concrete user-specific aspects needed to make the answer useful.
"""
