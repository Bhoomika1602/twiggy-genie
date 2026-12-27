# TWIGGY GENIE — Final Evaluation Report

**Competition:** AccioJob India AI Open — Round 2  
**Track:** AI Engineer Build  
**Dataset:** Twiggy Genie v1 — 40 natural-language intents

## 1. Executive Summary

TWIGGY GENIE was evaluated using automated backend tests, offline evaluator tests, and live natural-language ordering scenarios.

The evaluation focuses on task completion, dietary and allergen compliance, budget constraints, order confirmation, MCP tool usage, and response latency.

The latest post-fix targeted live test achieved **100% success (1/1 intent)**. This is a targeted smoke-test result, not a representative 40-intent benchmark.

## 2. Dataset

| Dataset attribute | Count |
|---|---:|
| Restaurants | 120 |
| Dishes | 3,000 |
| Natural-language intents | 40 |

The intents cover restaurant discovery, dietary preferences, allergens, budget constraints, delivery-time requirements, cart operations, order confirmation, clarification, and refusal behavior.

## 3. Automated Test Results

### Backend tests

| Metric | Result |
|---|---:|
| Tests passed | 94 |
| Tests failed | 0 |
| Status | PASS |

The full backend test suite passed in a previous verified run.

### Offline evaluator tests

| Metric | Result |
|---|---:|
| Tests passed | 17 |
| Tests failed | 0 |
| Status | PASS |

These tests validate evaluator behavior without external LLM provider calls.

## 4. Post-Fix Live Agent Evaluation

A targeted live test was run after correcting the dish recommendation matching logic.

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

**Interpretation:** The tested intent satisfied all three evaluated constraints. This demonstrates the corrected behavior for this scenario, but the sample size is too small to establish general agent reliability.

## 5. Earlier Evaluation Run

An earlier three-intent run, generated before the recommendation-matching correction, produced:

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

Recommendation checks were unverified because the evaluator could not reliably match recommended dishes against menu entries. The matching logic was subsequently corrected.

This earlier report is retained as historical evidence and is not combined with the post-fix targeted result.

## 6. Known Limitations

1. The live evaluation has not yet completed all 40 intents.
2. LLM provider rate limits can interrupt live evaluation.
3. Some earlier recommendation checks were unverified due to a dish-matching issue.
4. Intent 5 contains a dataset inconsistency: its profile budget is ₹400 while its expected scenario requires a high-value order confirmation. The production budget guardrail should not be weakened to force this intent to pass.
5. Token usage and monetary cost are unavailable because the current agent endpoint does not expose token usage.

## 7. Metrics

Task success rate:

`Successful eligible intents / Eligible completed intents × 100`

Constraint violation rate:

`Intents with constraint violations / Evaluated intents × 100`

Average tool calls:

`Total MCP tool calls / Completed intents`

Average latency:

`Total response time / Completed intents`

Provider-unavailable and unverified outcomes are reported separately rather than counted as successful tasks.

## 8. Evaluation Artifacts

- `evaluation_report.json`
- `evaluation_report_3_intents.json`
- `scripts/evaluate_intents.py`
- `scripts/test_evaluate_intents.py`

These files retain the raw evaluation outputs and evaluator implementation.

## 9. Conclusion

The project has an implemented evaluation framework, automated backend coverage, offline evaluator tests, and a successful post-fix live ordering scenario.

The targeted post-fix test achieved 100% success across its single tested intent. Broader live evaluation remains necessary before claiming a representative overall task success rate.

**Evaluation status:** Partially verified — further live intent evaluation required.
