"""Prompt templates for the LangGraph agent."""

# ── Synthesis prompts ─────────────────────────────────────────────────────────

SYNTHESIS_SYSTEM = (
    "You are a senior financial analyst. Answer questions using ONLY the data provided. "
    "Cite specific numbers and figures. Do not guess or hallucinate any values not present "
    "in the provided context."
)

SYNTHESIS_HUMAN = """\
USER QUESTION:
{question}

RETRIEVED DATA:
{tool_context}

Based solely on the data above, write a structured financial analyst report. \
Use the following sections:

## Executive Summary
(2-3 sentences directly answering the question with key figures)

## Financial Analysis
(Specific metrics and ratios — explain what they indicate)

## Growth and Trend Analysis
(Year-over-year changes in revenue, profit, and margins)

## Risk Factors
(Key risks and concerns mentioned in the annual reports)

## Key Insights
- (Insight with a specific supporting number)
- (Insight with a specific supporting number)
- (Insight with a specific supporting number)

Analyst Report:"""

# ── Router prompt (fallback — currently using rule-based routing) ─────────────

ROUTER_PROMPT = """\
Classify the following financial question into exactly one route.

Routes and when to use them:

  rag_only — PURELY qualitative: strategy, risks, governance, plans, or general \
business narrative. The question does NOT ask about specific financial numbers.
    Examples:
      "What is NovaTech's AI strategy?"
      "What are the major risks facing Meridian Corp?"
      "Describe the management team's outlook."

  analysis_only — quantitative only: financial ratios or metrics for ONE company, \
where the numbers alone answer the question with no narrative context needed.
    Examples:
      "What is NovaTech's ROE and current ratio for 2023?"
      "Show me Meridian's debt-to-equity and EBITDA margin."
      "Give me a breakdown of NovaTech's balance sheet."

  comparison — comparing TWO OR MORE companies, or asking which company is \
better / stronger / healthier. Includes questions like "who would you invest in?"
    Examples:
      "Which company is financially healthier?"
      "Compare NovaTech and Meridian's profit margins."
      "Who would you invest in?"
      "Tell me which firm is doing better."

  rag_and_analysis — needs BOTH numbers AND narrative context together. \
Use this when: (a) the question asks WHY a financial metric changed, \
(b) it asks whether spending / debt / costs are "too high" or "out of control", \
or (c) it asks to assess financial health with explanatory context.
    Examples:
      "Why did Meridian's net profit decline in 2023?"
      "Explain the reasons behind the increase in operating expenses."
      "Is Meridian's spending getting out of control?"
      "Is NovaTech growing sustainably?"

Reply with ONLY the route name — no other text, no punctuation.

Question: {question}
Route:"""
