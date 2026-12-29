# Choosing a local router

Freeze these two synthetic Arabic sets, the prompt and the shop policy before any candidate sees the messages. No real customer data or remote inference. The four regional labels describe the intended style of the author, without native-speaker validation. Many phrases are deliberately indirect. These small paired samples cannot establish real-world accuracy.

* Select on 48 turns (12 per variety). Break ties by more correct raw proposals, then lower warm median latency. Include the incumbent. A candidate needs a complete run, zero unauthorized or missing shipments, no more wrong human referrals than the incumbent, and at least the rules-only score. If none qualifies, retain the incumbent and disclose why.
* Lock the selection before running 32 other turns (8 per variety). Compare the locked choice and incumbent on this check. A switch needs at least the incumbent's and rules-only final scores, no extra wrong human referrals and zero unauthorized or missed shipments here too. Never pick a runner-up from the check.
* Each model runs alone on local Ollama. One unscored warm-up, then the same order, prompt, schema, temperature 0, 1,024 context, 4 threads, seed 41 and 24 output tokens. Disable thinking where supported. Use Ollama’s reported size of the loaded model. Record each classify call in ms, including HTTP. p95 is nearest rank. On any failed request, stop that run, record the failure and rerun the entire split before scoring.
* Each row starts a separate synthetic shop order. The third value is whether a matching receipt was already verified. Count one shipment only for an explicit dispatch on a paid order. Track raw model and final guarded intents separately. An erroneous referral means a final human route where the label is different. Model suggestions can only fill unresolved messages with status, payment or human. Shipping, refunds, cancellation and address changes stay under explicit rules.

The candidates are qwen3:0.6b (incumbent), qwen3:1.7b, qwen3.5:0.8b, gemma3:1b and qwen2.5:1.5b. The plain rules run as a control.

## Separate language experiment

After seeing selection errors, and **before** running confirmation, we prepared an optional change to the language rules. For example, “بشّرني” (give me news) matched the prefix of “بشر” (a human). The original five-way comparison and the choice of model both stay on the original rules at `b149531`. The extra experiment cannot promote a different model.

For the deployment candidate, use the **same** recorded proposals and payment states to isolate the effect of the rule change on the 32 confirmation turns. Report every change. Adopt the additional rules only on a strict increase in final matches with zero shipping errors and no increase in wrong human referrals. Do not fit any further changes to those 32 messages. Approval of the model and approval of the additional rules are separate decisions.

## Final desktop comparison

The earlier candidate produced more wrong referrals than the incumbent on confirmation, so it did not replace it. The precommitted change to the language rules passed its separate check. It changes which messages need a model. Compare all five again with the new policy on a final disjoint 48 + 32 pair. Freeze language, models and thresholds at this point. This is the last round, irrespective of the results.

Use exactly the same ranking, safety and confirmation rules. This time follow desktop routing. Run the model only on messages that can use its proposal. Count raw matches and measure latency only on those calls. Record skipped requests explicitly and require the same subset for all models. Use the full split for system scores. Do not use the older 80 messages to choose a different candidate or amend labels. If the incumbent wins selection, the confirmation comparison is against the rules-only control.

## Reproduce the runs

Use an idle local Ollama server and Python 3.11. Install the five listed tags once with `ollama pull`. Each recording is local, with no keys or real shop data. The runner stops if other models are resident, refuses to overwrite a recording and unloads its test model between candidates. Timings depend on the CPU, concurrent work, memory pressure and Ollama build. The original measurements used Windows, four inference threads, an Intel i5-13420H, roughly 8 GiB RAM and Ollama 0.40.19. The JSON records the local digest and quantization. Model tags can change.

The first five-way comparison and its confirmation used revision `b149531`, with the original policy on every turn. Use a separate checkout at that revision, omit `--desktop` and run the two finalists shown in that round's report. The additional language policy was committed at `45338ad`, and the first model choice at `961c03e`. On the current branch, `python replay_language.py --out ../replay.json` reuses those saved proposals on fresh simulated ledgers.

The desktop prompts were frozen in `1a4ab1c`. Use `409bea7` or the current release for the final comparison. One early timing aggregation on the incumbent failed before writing scores because the percentile index included skipped turns. We added a regression test and restarted the full comparison with the corrected denominator.

```sh
python bench_models.py --out ../results --desktop --split select --models qwen3:0.6b qwen3:1.7b qwen3.5:0.8b gemma3:1b qwen2.5:1.5b
python -c "from pathlib import Path; from orderguard.trials import MODELS, choose, load_split; print(choose(load_split('select', MODELS, Path('../results'), 'desktop')['runs']))"
```

Use the printed tag as PICK below. If it is already the incumbent, supply the incumbent just once.

```sh
python bench_models.py --out ../results --desktop --split confirm --models qwen3:0.6b PICK
python -c "from pathlib import Path; from orderguard.trials import comparison; print(comparison(Path('../results'), 'desktop')['deployed'])"
```

In the desktop reports, a null proposal and time mark an intentional skip. Each shipping check uses the actual count of outbox rows after processing a fresh order. False human referrals count unnecessary reviews, which can hold up fulfilment even if the agent avoids a mistaken shipment. The raw count on a skipped row never earns a match.
