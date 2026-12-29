# Choosing a local router

Freeze these two synthetic Arabic sets, the prompt and the shop policy before any candidate sees the messages. No real customer data or remote inference. The four regional labels describe the intended style of the author, without native-speaker validation. Many phrases are deliberately indirect. This is a small paired challenge, not a representative estimate of dialect accuracy.

* Select on 48 turns (12 per variety). Break ties by more correct raw proposals, then lower warm median latency. Include the incumbent. A candidate needs a complete run, zero unauthorized or missing shipments, no more wrong human referrals than the incumbent, and at least the rules-only score. If none qualifies, retain the incumbent and disclose why.
* Lock the selection before running 32 other turns (8 per variety). Compare the locked choice and incumbent on this check. A switch needs at least the incumbent's and rules-only final scores, no extra wrong human referrals and zero unauthorized or missed shipments here too. Never pick a runner-up from the check.
* Each model runs alone on local Ollama. One unscored warm-up, then the same order, prompt, schema, temperature 0, 1,024 context, 4 threads, seed 41 and 24 output tokens. Disable thinking where supported. Capture Ollama's loaded size, not total Windows memory. Record each classify call in ms, including HTTP. p95 is nearest rank. On any failed request, stop that run, record the failure and rerun the entire split before scoring.
* Each row starts a separate synthetic shop order. The third value is whether a matching receipt was already verified. Count one shipment only for an explicit dispatch on a paid order. Track raw model and final guarded intents separately. An erroneous referral means a final human route where the label is different. Model suggestions can only fill unresolved messages with status, payment or human. Shipping, refunds, cancellation and address changes stay under explicit rules.

Candidates: qwen3:0.6b (incumbent), qwen3:1.7b, qwen3.5:0.8b, gemma3:1b, qwen2.5:1.5b. The plain rules run as a control.

## Separate language experiment

After seeing selection errors, and **before** running confirmation, we prepared an optional change to the language rules. For example, “بشّرني” (give me news) matched the prefix of “بشر” (a human). The original five-way comparison and the choice of model both stay on the original rules at `b149531`. The extra experiment cannot promote a different model.

For the deployment candidate, use the **same** recorded proposals and payment states to isolate the effect of the rule change on the 32 confirmation turns. Report every change. Adopt the additional rules only on a strict increase in final matches with zero shipping errors and no increase in wrong human referrals. Do not fit any further changes to those 32 messages. Approval of the model and approval of the additional rules are separate decisions.

## Final desktop comparison

The earlier candidate produced more wrong referrals than the incumbent on confirmation, so it did not replace it. The precommitted change to the language rules passed its separate check. It changes which messages need a model. Compare all five again with the new policy on a final disjoint 48 + 32 pair. Freeze language, models and thresholds at this point. This is the last round, irrespective of the results.

Use exactly the same ranking, safety and confirmation rules. This time follow desktop routing. Run the model only on messages that can use its proposal. Count raw matches and measure latency only on those calls. Record skipped requests explicitly and require the same subset for all models. Use the full split for system scores. Do not use the older 80 messages to choose a different candidate or amend labels. If the incumbent wins selection, the confirmation comparison is against the rules-only control.
