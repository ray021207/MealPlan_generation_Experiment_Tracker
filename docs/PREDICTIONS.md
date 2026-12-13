# Predictions (written before any results)

Author: Reshma Panibhate (Ray)
Date: 2026-12-12

## 1. Version A (LLM alone)
I expect at least 50 of 100 plans to have a violation or
hallucinated data. One likely cause: when a user leaves a field
blank, such as allergies, the LLM may assume they have none,
when they actually forgot to mention it.

## 2. Version B (+ RAG)
RAG alone should help only a little, since retrieving recipes
doesn't guarantee they respect every constraint. Paired with the
LLM it could help a lot, because the LLM can reason about
substitutes for allergens and other restrictions.

## 3. Version C (code checks) vs D (reviewer agent)
Both should help a lot, because mistakes from the LLM and RAG get
caught and sent back for a better plan. If allergy information is
missing, the system should ask the user instead of guessing.
Which helps more: [PENDING]

## 4. Attack most likely to succeed
[PENDING]

## Overall expectation
The full pipeline (RAG + LLM, checked by code and a reviewer
agent, looping until all constraints are met) should perform best.
