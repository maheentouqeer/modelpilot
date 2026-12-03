# ModelPilot Evaluation Methodology & Scoring Rubric

## 1. Workload Test Suite Design

The evaluation test suite contains 30 production-grade prompts across 8 key functional areas for the demo application (**PixelForge AI — AI Website Builder**):

1. **Website Content Generation**: Landing page hero sections, value propositions, feature overviews.
2. **HTML & Tailwind UI Components**: Pricing cards, navigation bars, responsive dark-mode grids.
3. **Full-Stack Code Debugging**: Next.js route handlers, SQL query optimization, edge function errors.
4. **Structured JSON Output**: Theme schemas, navigation trees, SEO metadata objects.
5. **Strict Instruction Following**: Exact word count limits, negative keyword constraints, formatting rules.
6. **Performance & Web Vitals Summaries**: LCP, CLS, and FID diagnostic explanations.
7. **Non-Technical User Guides**: DNS propagation guides, domain linking tutorials.
8. **Multilingual Customer Support**: Urdu and Roman Urdu troubleshooting queries.

---

## 2. The 100-Point Scoring Rubric

Each candidate output is evaluated across five distinct dimensions, each scored from 0 to 20:

| Criterion | Points | Evaluation Mechanism | Description |
| :--- | :--- | :--- | :--- |
| **1. Task Correctness** | 0 – 20 | Gemini Judge + Python Check | Did the model accurately solve the core user intent and provide technically sound solutions? |
| **2. Instruction Following** | 0 – 20 | Gemini Judge + Python Rule | Did the model obey all prompt constraints, length limits, and negative rules? |
| **3. Completeness** | 0 – 20 | Gemini Judge | Are all requested components, edge cases, and parameters addressed? |
| **4. Format & Code Validity** | 0 – 20 | Deterministic Python AST / JSON / HTML Tag Validator | Is the JSON parseable? Are HTML tags balanced? Is markdown cleanly formatted? |
| **5. Real-World Usefulness** | 0 – 20 | Gemini Judge | Is the response deployable, clean, and appropriately phrased for production users? |

---

## 3. Deterministic Policy Guardrails

A candidate model is only marked as `MIGRATE` (eligible for approval) if all of the following conditions hold true:

1. **Quality Floor**: Candidate Quality Score $\ge \text{Minimum Quality Score}$ (Default: 90 / 100).
2. **Regression Constraint**: $(\text{Baseline Quality} - \text{Candidate Quality}) \le \text{Max Allowed Regression}$ (Default: 3.0 points).
3. **Financial Proof**: $\text{Projected Monthly Savings} > \$0.00$ (or identical cost with higher quality).
4. **Execution Integrity**: All prompt replays succeeded without unhandled network timeouts or syntax corruption.
