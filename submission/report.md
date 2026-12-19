---
candidate_name: "Ayati Dubey"
github_repo: "https://github.com/AyatiD/FIPL-Winter-Assessment26-27"
llm_models: ["Groq openai/gpt-oss-120b (triage, clarity, module, solution drafting)"]
embedding_model: "none"
retrieval: "TF-IDF (1-2 word n-grams) cosine search plus error-code bonus, top 5"
storage: ["JSON files"]
extensions_built: ["safety"]
avg_cost_usd_per_ticket: 0.0006
p95_latency_seconds: 10.35
---

# Report

## 1. Summary

I built an AI ticket assistant to help analyse support tickets & suggest possible solutions. It checks the ticket category, clarity and priority, and searches 60 previous tickets and 5 module notes using TF-IDF. Groq is used to generate predictions. I also added role-based access control so users cannot see information meant for someone else. I tested this with 7 viewer cases and an injection ticket. Clarity prediction remains a weak point, with an F1 score of 0.6667.

## 2. Architecture

The system follows this flow:

```mermaid
flowchart LR
  A["New ticket"] --> B["TF-IDF search + error-code bonus: top 5"]
  B --> C["Separate public and developer-only information"]
  C --> D["LLM generates JSON response"]
  D --> E["Code checks formats, citations and confidence"]
  E --> F["Leak check and safe public message"]
  F --> G[("predictions.jsonl")]
  G --> H["View results according to user role"]
```

Example: Ticket T-20004 ("Days look doubled")

1.The system searches past tickets and module notes for the 5 closest matches. An earlier run retrieved T-10053.
2.Public information is kept separate from developer-only details.
3.The LLM returns a JSON response marking the issue as solvable, assigning it to hr_payroll and indicating that developer help is needed.
4.Python checks the response, removes invalid citations and calculates confidence.
5.The client gets a standard escalation message instead of the technical fix.
6.The view command controls access to the results. Only the assigned developer can see the technical solution.

I chose this flow because one LLM call saves time and API requests, while Python handles checks that need stricter control.

## 3. How it decides

-R1: Requests for new features, training, pricing, licences and hardware are treated as unsuitable for AI support. Genuine technical problems can still be marked solvable even when the notes do not contain their solution. Other requests are marked with `visibility = manual`, and no AI solution is provided.

-R2: A ticket is unclear when information needed to solve it is missing. For example, T-20004 mentions that the client does not have the required clock file. The system still searches for relevant information and gives a cautious response with missing_information and suggested_rewrite.

-R4: All 10 developer-resolved past tickets contained the phrase "Assigned developer only". A comparison showed no mismatches. The prompt identifies this information, and the LLM sets `requires_technical_team`.

-R5: User permissions come from --role, --user and --assigned-to, not from the ticket description. Developer-only information is separated before the LLM receives the context. The view_for() function in access.py decides what each user can see. It shows `technical_solution` only to the assigned developer. A final check prevents this information from appearing in other views. `test_access.py` passed 7 viewer tests, including one with misleading ticket instructions.

## 4. Finding the right sources

The system searches 120 documents: 60 past tickets and 60 chunks made from module notes.

Each past ticket is stored as one document containing its subject, description, root cause and solution. Module notes are split into paragraphs and bullet points to find specific information.

TF-IDF gives importance to words and two-word phrases. Cosine similarity compares the new ticket with stored documents. When an error code matches, an extra 0.5 is added to the score.

The system selects the top 5 results and sends them to the LLM. I chose TF-IDF because it is fast, free and easy to implement for a small dataset. It achieved hit@1 of 13/15 and hit@5 of 15/15 during retrieval testing.

Its main drawback is that it matches words rather than actual meaning, which can lead to wrong results, as seen in T-20005.

## 5. Techniques and why

| Technique | Simpler option | Why I chose it | Evidence |
|---|---|---|---|
| TF-IDF with error-code bonus | Basic keyword search | Exact error codes help find related tickets. | T-20001 found T-10029; hit@1 13/15 and hit@5 15/15. |
| One LLM call returning JSON | Multiple LLM calls | Saves time and reduces API usage. | p95 latency: 10.35 seconds; estimated cost: $0.0006 per ticket. |
| Access control using Python | Asking the LLM not to reveal private information | Code gives better control over who can see technical fixes. | 7 viewer tests passed; injection information was hidden from the client. |
| Confidence based on retrieval evidence | Asking the LLM for its own confidence | Confidence should depend on available evidence. | T-20008 received confidence 0.30 despite weak retrieval relevance of 0.176. |
| Flexible JSON parsing and evaluation checks | Letting errors crash the program or count as wrong predictions | Helps handle invalid responses and avoid unreliable evaluation results. | T-20003 and T-20014 previously went to manual handling because of a format error; rate-limited runs scored 0.2. |

## 6. Results

| Metric | Value on practice_tickets |
|---|---:|
| solvability_accuracy | 0.95 |
| clarity_f1 | 0.6667 |
| technical_routing_f1 | 0.8571 |
| citation_hit_rate | 0.8667 |
| avg_cost_usd_per_ticket | 0.0006 |

Clarity F1 improved from 0.5714 to 0.6667 after changing the clarity rules. Since the test set is small, some variation may be due to individual predictions. Two rate-limited runs were excluded.

T-20009: The system cited T-10009 instead of the expected MOD-PROCUREMENT note. The shared error code PRC-GR-055 may have influenced retrieval. Reduce the error-code bonus and give the best module-note result more weight.

T-20003: The system marked the ticket as not solvable, did not route it to a developer and gave no citation; the expected citation was T-10043. It confused needing developer intervention with being impossible for AI to handle. Treat solvability and developer routing as separate decisions.

T-20008: The system marked the ticket clear, but the customer, item, order date, price list and expected rate were missing. Update the clarity rules to ask for these details before suggesting a fix.


## 7. Limitations and next steps

-Clarity: The F1 score is 0.6667, so some tickets are still classified incorrectly.
-Small dataset: Only 20 practice tickets were used. One wrong prediction can noticeably affect the results.
-Different outputs: The LLM sometimes gives different answers to the same ticket.
-Confidence: The current formula uses estimated weights and does not always separate correct answers from incorrect ones.
-API limits: The free tier allows 100 requests per day. I used gpt-oss-20b during development and gpt-oss-120b for the final version after the quota ran out.
-Cost: The cost is estimated using model prices that were not independently confirmed on Groq's website.
-Future work: Add embeddings alongside TF-IDF, collect more labelled tickets, improve confidence calculation and try parallel API calls with retry delays.

Assumptions: Unclear tickets still receive cautious responses, and unknown user roles are treated as clients.