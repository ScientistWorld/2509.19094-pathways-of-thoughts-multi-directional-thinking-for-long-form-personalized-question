# Evaluation

## Metrics

The paper scores answer coverage of personalized rubric aspects. Each aspect is assigned a score from 0 to 2, normalized by dividing by 2, and averaged across aspects. Domain-level scores and the macro average across domains are reported. This workspace also reports `response_candidates` so answer quality is not judged independently of test-time candidate count.

## Baselines and Targets

The paper's main reference is the Gemini 1.5 Pro LaMP-QA Table 1 comparison in `scoring/reference.json`. Local scores may use a smaller offline generation setup, but every method is evaluated from the same answer-artifact format. To approximate the paper's LLM judge offline, `eval/` uses a cached MiniLM sentence-transformer semantic scorer by default, with a token-overlap scorer retained as a fallback.

## Evaluation Protocol

Generation code receives only the question and user profile. The evaluator reads artifacts from `outputs/*.json`, compares them to held-out rubric aspects in the validation data, and writes `scoring/scores.json`. `eval/` must not import from `method/`.
