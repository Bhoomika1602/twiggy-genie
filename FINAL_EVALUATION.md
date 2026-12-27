# TWIGGY GENIE — Final Evaluation Report

**Competition:** AccioJob India AI Open — Round 2  
**Track:** AI Engineer Build  
**Dataset:** Twiggy Genie v1 — 40 natural-language intents

## 1. Executive Summary

TWIGGY GENIE is an AI-powered food-ordering agent evaluated through automated backend tests, offline evaluator tests, and live natural-language ordering scenarios.

The evaluation focuses on:

- Natural-language task completion
- Restaurant and dish discovery
- Dietary and allergen compliance
- Budget and delivery-time constraints
- Cart operations and order confirmation
- MCP tool usage
- Response latency and constraint violations

The project includes a dataset of 40 intents, an automated evaluation framework, and a post-fix live evaluation.

The latest targeted post-fix test achieved **100% task success (1/1 intent)**. An earlier exploratory live run achieved **80% success among 5 eligible intents**.

These results demonstrate working functionality across tested scenarios, but do not represent a completed 40-intent benchmark.

## 2. Dataset Overview

| Dataset attribute | Count |
|---|---:|
| Restaurants | 120 |
| Dishes | 3,000 |
| Natural-language intents | 40 |

The dataset covers restaurant discovery, dietary preferences, allergens, budget constraints, delivery-time requirements, cart operations, order confirmation, clarification, and refusal behavior.

## 3. Automated Test Results

### Backend test suite

| Metric | Result |
|---|---:|
| Tests passed | 94 |
| Tests failed | 0 |
| Status | PASS |

The complete backend test suite passed in a previously verified run.

### Offline evaluator tests

| Metric | Result |
|---|---:|
| Tests passed | 17 |
| Tests failed | 0 |
| Status | PASS |

These tests validate evaluator functionality independently of external LLM provider calls.

## 4. Live Agent Evaluation Results

Three separate evaluation runs are reported below. They are not combined because they were conducted at different stages and under different conditions.

### 4.1 Earlier exploratory evaluation

| Metric | Result |
|---|---:|
| Intents completed | 6 |
| Eligible intents | 5 |
| Successful eligible intents | 4 |
| Task success rate | **80%** |
| Provider rate-limit interruptions | 1 |
| Constraint violations | 0 |

**Interpretation:** Four of the five eligible intents were successful. One additional intent was interrupted by an LLM provider rate limit and excluded from the success-rate calculation.

This is an exploratory result, not a final post-fix benchmark. The original raw report should be retained where available.

### 4.2 Earlier three-intent evaluation

This run was generated before the recommendation-matching correction.

| Metric | Result |
|---|---:|
| Intents completed | 3 |
| Successful tasks | 0 |
| Constraint violations | 0 |
| Average latency | 7.58 seconds |
| Average tool calls | 3 |
| Checks passed | 1 |
| Checks failed | 0 |
| Unverified checks | 7 |

**Interpretation:** Recommendation checks were unverified because the evaluator could not reliably match recommended dishes against menu entries. The matching logic was subsequently corrected.

This run is retained as historical evidence and is not combined with later results.

### 4.3 Latest post-fix targeted evaluation

A targeted live test was conducted after correcting the dish recommendation matching logic.

| Metric | Result |
|---|---:|
| Intents completed | 1 |
| Successful intents | 1 |
| Targeted task success rate | **100%** |
| Dietary compliance | PASS |
| Allergen compliance | PASS |
| Budget compliance | PASS |
| MCP tool calls | 3 |
| Response latency | 6.6 seconds |
| Constraint violations | 0 |
| Unverified checks | 0 |

**Interpretation:** The tested scenario satisfied all three evaluated constraints. This validates the corrected behavior for this particular scenario, although the sample size is too small to establish overall agent reliability.

## 5. Evaluation Methodology

The evaluation framework measures:

| Metric | Measurement |
|---|---|
| Task success rate | Successful eligible intents divided by eligible completed intents |
| Constraint violations | Intents violating one or more specified constraints |
| Average tool calls | Total MCP tool calls divided by completed intents |
| Average latency | Total response time divided by completed intents |
| Unverified checks | Checks that cannot be conclusively evaluated |

Provider-unavailable outcomes and unverified checks are reported separately rather than being counted as successful tasks.

## 6. Known Limitations

1. All 40 dataset intents have not yet completed live evaluation.
2. External LLM provider rate limits can interrupt evaluation runs.
3. Earlier recommendation checks were affected by a dish-matching issue that was subsequently corrected.
4. Intent 5 contains a dataset inconsistency: its profile budget is ₹400, while its expected scenario requires a high-value order confirmation. The production budget guardrail should not be weakened to force this intent to pass.
5. Token usage and monetary cost are unavailable because the current agent endpoint does not expose token usage.
6. The earlier exploratory 80% result should be treated as historical evidence until its raw evaluation output is recovered.

## 7. Evaluation Artifacts

The project includes:

- `evaluation_report.json`
- `evaluation_report_3_intents.json`
- `scripts/evaluate_intents.py`
- `scripts/test_evaluate_intents.py`
- `dataset/twiggy_genie_v1/intents.json`

These artifacts provide the evaluation implementation, dataset, and available raw evaluation outputs.

## 8. Conclusion

TWIGGY GENIE demonstrates an implemented AI food-ordering workflow supported by a seeded restaurant and dish dataset, backend commerce APIs, an MCP tool server, and a natural-language agent.

The project has passed its previously verified backend and offline evaluator test suites. Live testing has demonstrated successful ordering scenarios, including a post-fix targeted test with no unverified checks or constraint violations.

Further live evaluation across the complete 40-intent dataset is required to establish a representative overall task success rate.

**Evaluation status:** Partially verified — core automated tests passed; broader live evaluation remains in progress.