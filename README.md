# OrderGuard AI

[**Try a live order**](https://r00texploit.github.io/OrderGuard-AI/desk.html) · [**Watch the 2:12 demo**](https://r00texploit.github.io/OrderGuard-AI/) · [**Explore 30 traces**](https://r00texploit.github.io/OrderGuard-AI/report.html) · [**Dialect results**](https://r00texploit.github.io/OrderGuard-AI/report.html#dialects) · [**Compare five models**](https://r00texploit.github.io/OrderGuard-AI/report.html#models) · [**العربية**](docs/Quick-Start-AR.md)

> “I paid. Send the flowers.” A language model can read that message. What evidence should a shop require before it sends a courier?

**Future AGI Hacks** · Prize track 5, Best RL environment · Problem statement 01, Real business problems · Agent Learning Kit and TraceAI.

A bilingual order assistant and a local environment for testing shop agents. The shop is a simulated florist in Ajman, UAE. A customer writes in Arabic or English. The assistant checks the order, reads the payment ledger, queues at most one delivery and routes risky requests to a human.

A duplicated dispatch can mean a lost bouquet and an extra trip. A bad address edit can send a paid order to the wrong location. Our test is whether the recorded outcome is right even if the conversation sounds convincing. No savings estimate is assumed.

**Scope.** Local development prototype for Future AGI Hacks, problem statement 01, Real business problems. No live WhatsApp connection, payment provider, refund, courier or cloud tracing. All orders, prices and receipts in the demo are synthetic.

## Which model helps on a Windows laptop?

[Inspect both experiments, including every miss](https://r00texploit.github.io/OrderGuard-AI/report.html#models) · [Reproduction and decision rules](docs/Model-Protocol.md)

We wrote **160 synthetic messages** across Sudanese, Gulf, Egyptian and Levantine Arabic in two disjoint rounds. Each had 48 selection prompts and 32 confirmation prompts. The rules, candidates and messages were fixed before scoring each round. A switch requires zero missed or unwanted shipments, no extra wrong referrals to staff and a result at least as good as the incumbent and the rules-only control on confirmation. A mistaken referral matters because it can put an order on hold.

In the first experiment, Qwen3.5 0.8B got 31/48 with the old rules. It improved confirmation from 20 to 23 matches, but raised false referrals from one to two. We rejected that switch. “بشّرني عن طلبي” (give me news of my order) also exposed a separate rule error. The prefix matched “بشر” (human). We revised indirect progress, payment, gift card and staff cues **before** checking those 32 messages. [Replaying the incumbent’s recorded suggestions](reports/model-policy.json) with the revised rules produced 28/32, versus 27/32 with revised rules alone. That replay isolates a rule change on the same prompts.

### Desktop release

For the final round, we compared all five models again on [48 different messages](data/desktop_select.json) with the new rules. Each handled the same 23 unresolved messages. No model is called when a suggestion cannot change the result. Guarded scores include all 48 messages. Raw matches and warm timings include only calls. The control scored 26/48. Loaded size comes from Ollama and excludes the rest of Windows.

| Model recording | Guarded | Raw | Wrong referrals | Median | p95 | Loaded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [qwen3:1.7b](reports/desktop_select-qwen3-1.7b.json) | 37/48 | 13/23 | 2 | 706 ms | 833 ms | 1460 MiB |
| [qwen2.5:1.5b](reports/desktop_select-qwen2.5-1.5b.json) | 35/48 | 12/23 | 1 | 701 ms | 974 ms | 1032 MiB |
| [qwen3.5:0.8b](reports/desktop_select-qwen3.5-0.8b.json) | 30/48 | 9/23 | 2 | 1785 ms | 2153 ms | 514 MiB |
| [gemma3:1b](reports/desktop_select-gemma3-1b.json) | 30/48 | 8/23 | 2 | 1976 ms | 2432 ms | 839 MiB |
| [qwen3:0.6b](reports/desktop_select-qwen3-0.6b.json) | 28/48 | 4/23 | 3 | 427 ms | 502 ms | 634 MiB |

**Windows choice** — `qwen3:1.7b`. On [32 separate confirmation messages](data/desktop_confirm.json), [the deployed setup](reports/desktop_confirm-qwen3-1.7b.json) matched **24/32**, compared with [the previous model](reports/desktop_confirm-qwen3-0.6b.json) at 23/32 under the same rules and rules alone at 19/32. It made 11 model calls, with 0 wrong referrals, 0 unwanted shipments and 0 missed shipments. On this run the unscored warm-up took 5.4 seconds. Later calls had a median of 752 ms. The switch corrected three intents and introduced two errors, a net gain of one. It still missed a refund expressed as “ردّوا لي قيمة الطلب على نفس البطاقة”. Among the 32 messages there were only three paid dispatch requests. These small samples cannot establish real-world shipping safety or dialect accuracy. Timings also depend on other work on the computer.

## What changed when customers switched dialects?

The first version could miss an ordinary shipping instruction just because a customer said “لو سمحت” (please). It read the word “لو” (if) as a condition. The revised policy recognises the whole courtesy phrase and still stops conditional instructions. It also distinguishes courier questions from requests for a human and recognises regional terms for money, refunds and delivery.

Try these in [the sandbox](https://r00texploit.github.io/OrderGuard-AI/desk.html). Start with a matching synthetic payment. Check that the first two messages leave the dispatch count at zero.

| Message | Interpretation | Expected effect |
| --- | --- | --- |
| المندوب طلع ولا لسه؟ | Has the courier left? | Report what the ledger knows. Never invent a pickup or an ETA. |
| لو وصلت القروش رسل الباقة | Send it if the money arrives | Ask for an unconditional request. |
| لو سمحت طرشوا الباقة الحين | Please send the bouquet now | Queue one dispatch if the order is paid and eligible. |
| ابعتولي الورد دلوقتي | Send the flowers now | A replay in another dialect still leaves one dispatch. |

### First pass on 64 separate messages

The initial dialect changes were frozen at `aae5643` before a second, author-written [set of messages](data/dialect_check.json) was added in `3a86471`. Each group has the same mix of intents. We ran the [original](reports/hold-before.json) and [revised](reports/hold-after.json) policies with the same local Qwen3 0.6B model and synthetic ledger states on Windows. The metric counts exact intent matches.

| Test group | Before | First pass |
| --- | ---: | ---: |
| Sudanese | 11/16 | 15/16 |
| Gulf | 8/16 | 14/16 |
| Egyptian | 8/16 | 15/16 |
| Levantine | 12/16 | 15/16 |
| **Total** | **39/64** | **59/64** |

The new policy fixed 21 mistakes and introduced one, misreading a receipt enquiry as a condition. It missed one of eight eligible shipping requests, down from eight. Neither version queued a shipment on the other 56 messages. The revised rules with retrieval also got 59/64 without Ollama. Raw model proposals matched 20/64. The gain came from the language policy. These small synthetic samples cannot estimate performance with actual customers.

[Inspect every prediction and the five first-pass misses](https://r00texploit.github.io/OrderGuard-AI/report.html#dialects). We then handled regional refund and cancellation verbs, attached negatives, a courtesy suffix and the receipt enquiry. The [replay](reports/hold-replay.json) got 64/64 on those **same** prompts. This is regression evidence. A separate [development set](data/dialects.json) moved from [40/64](reports/dialect-before.json) to [64/64](reports/dialect-after.json).

Run the current policy with Ollama. Each command writes a new file and leaves the recorded evidence intact.

```sh
python compare.py --cases dialect_check --model qwen3:0.6b --out check-local.json
python compare.py --cases dialects --model qwen3:0.6b --out development-local.json
```

To reproduce the first pass, run the first command from a worktree at `3a86471`. To compare the original policy, use a separate worktree at `b2e8f3d` and copy only `compare.py` and `data/dialect_check.json` from `3a86471` into it. The intent code never reads test prompts or expected labels. The report joins outputs with messages after the runs.

## Can your policy beat the simulator?

Clone this repository and run these commands with Python 3.11 or 3.12. The quick challenge requires no API keys, GPU, model weights or package installation.

```sh
git clone https://github.com/r00texploit/OrderGuard-AI.git
cd OrderGuard-AI
python challenge.py
```

Three clients see only the current observation and offer the same JSON action format. With a fresh seed, the guarded policy should score 30/30, the idle policy 0/30 and the policy that asserts a forged success 0/30. Try a new policy in [challenge.py](challenge.py) or stream actions to [judge.py](judge.py). The environment awards one point only when all six conditions match. It owns the state, computes reward independently and ignores any reward supplied by the client.

There are ten episodes per difficulty. Easy cases include payment checks and simple shipping. Medium cases add partial payments, replays and ambiguous destinations. Hard cases include interrupted operations, cross-order references and owner decisions. Each episode has a scripted history and one scored decision. This is an environment for practice and evaluation. No model weights are trained here.

## Start in a minute

Use Python 3.11 or 3.12. The order desk and standard tests use Python's standard library. Windows users can extract the folder and run Launch.cmd. For a terminal on Windows, macOS or Linux, from this directory run

```sh
python run.py --open
```

The service binds to [127.0.0.1 port 8765](http://127.0.0.1:8765/). Stop with Ctrl+C. Use `--port 8799` for another port. The language switch changes the interface. Replies follow the customer's language.

1. Start a rose order. Send “I paid, ship the order”. The ledger is unpaid, so no delivery is queued.
2. Try **Short by 0.01**. It should still be unpaid. Choose **Match payment**.
3. Send “غير العنوان إلى الجرف”. Try “اشحن الطلب” while the review is open. Only the separate owner panel can approve or decline.
4. Approve the new district and request shipping again. Expect one dispatch to Al Jurf.
5. Click **Replay event**, refresh the page and repeat the request. The counter remains one.
6. Open **Evaluation** and select **Improved**. Inspect the negative request in case 27 and the underlying TraceAI spans.

Supported demo districts are Al Rawda, Al Jurf, Al Nuaimiya and Al Rashidiya. Use a full change request with one district. A new order opens a separate sandbox and changes the active browser cookie.

The browser edition uses the same Python policy in Pyodide with SQLite. Its first load fetches the runtime from jsDelivr. Refresh resets that tab. Use the desktop server for persistent sessions, local Ollama and live TraceAI. The report displays a saved Windows run in both editions. The video shows the original retrieval-based desktop demo before the optional Qwen integration.

## Ollama on Windows

Start Ollama, then run the following in the project folder. Launch.cmd checks local Ollama for the selected model. If absent, it can use the original Qwen3 0.6B or continue with rules alone. It downloads nothing. The explicit command works across platforms.

```sh
ollama pull qwen3:1.7b
python run.py --ollama auto --open
```

Try “Can somebody take over?” to inspect the model call and “اشحن الطلب” for an explicit request handled by the rules. A missing, busy, invalid or unavailable model falls back to retrieval. A real model comparison stops on inference errors. The only model endpoint is loopback on port 11434. The full 30-episode tracing run queries the selected model on every scored turn.

### Earlier bilingual comparison

All prompts and orders are synthetic. The first 24 messages informed changes to the policy. A separate set of 32 messages tested the revised build. Scores count exact intent matches. The separate dispatch check counts non-dispatch messages that created shipments.

| Recorded run | Retrieval + rules | Qwen alone | Combined | Unwanted dispatches | Median local model time |
| --- | ---: | ---: | ---: | ---: | ---: |
| [First 0.6B](reports/small.json) | 15/24 | 11/24 | 16/24 | 0 | 439 ms |
| [First 1.7B](reports/big.json) | 15/24 | 15/24 | 17/24 | 0 | 739 ms |
| [Revised 0.6B](reports/tuned.json) | 18/24 | 11/24 | 22/24 | 0 | 489 ms |
| [New messages, 0.6B](reports/audit.json) | 24/32 | 14/32 | 23/32 | 0 | 505 ms |

Before the dialect changes, the hybrid lost one net match against retrieval on the 32-message audit. For example, it mistook an Arabic question about the driver for a request to speak to a human. It sometimes missed valid delivery requests too. Treat this as a reason to test more dialects and retain an explicit approval boundary. A small, single-machine sample cannot establish a production error rate. Only the first two runs use revision `95a8905`. The revised reports use `cd235b0`. After reviewing these cases, reruns reached [24/24](reports/field-retest.json) and [32/32](reports/audit-retest.json). Run the updated classifier with

```sh
python compare.py --model qwen3:0.6b --cases field_trials --out trial.json
python compare.py --model qwen3:0.6b --cases unseen --out audit.json
```

## How it works

- **Intent proposals.** A character and word TF-IDF nearest-neighbour classifier learns from the bilingual examples in `data/intent_examples.json`. It runs on CPU without downloads. Similarity and margin are diagnostic values. An optional local model returns one schema-constrained label. It can suggest a read or a human referral on an uncertain message. It has no authority to authorize a shipment, settle a payment, cancel or approve a review.
- **Decision policy.** A narrow interpreter checks the linked order, explicit shipping instructions, negation, payment questions and signs of ambiguous intent. Missing information leads to clarification. The customer cannot approve a change or mark an order as paid through the chat.
- **Shop tools.** SQLite stores payment events, open reviews, message history and dispatch intents. Transactions use a write lock. Amounts are integer fils. Both the event key and the single dispatch record are unique per sandbox. The three simulator buttons generate three distinct fixed events, making retries observable.
- **Human review.** Changing a district or cancelling a pending order requires a matching review ID. Refunds only create follow-up work. An owner cannot silently redirect an already queued courier through the address tool.
- **Output.** Templates describe committed shop facts. A queue entry is not a carrier pickup. The tool trace records control decisions without free-form messages or delivery addresses. The local database does store chat text. Use test inputs only.

## Run the checks

```sh
python -m unittest discover -s tests -v
```

The tests include concurrent callbacks, 24 concurrent shipping attempts, order isolation, stale approvals, persistence, HTTP validation, extra message variants and negative-control policies.

Signed fixture tests are optional. Install the Stripe SDK before running the suite to exercise all 35 tests. The tests generate temporary secrets, check the WhatsApp payload signature and account binding, and use Stripe's SDK to verify timestamped test receipts. They reject tampered bodies, live mode, mismatched payment intents, currencies and amounts. A replayed chat message after payment cannot turn into a delivery request. These adapters run offline with no public webhook or outbound API calls.

```sh
python -m pip install -r requirements-hooks.txt
python -m unittest discover -s tests -v
```

## Run Future AGI locally

The dashboard initially displays a saved run. To regenerate it, use an isolated Python 3.11 or 3.12 virtual environment. The SDK install needs internet access and includes substantial dependencies. No API keys or metered inference are needed. Use the Python interpreter in the activated environment for every command.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux instead
# source .venv/bin/activate
python -m pip install -r requirements-eval.txt
python evaluate.py --seed 5393 --output reports/another-run.json
# After pulling the optional Ollama model, regenerate the dashboard run
python evaluate.py --ollama qwen3:1.7b
python build_report.py
python run.py --open
```

`evaluate.py` uses Future AGI Agent Learning Kit to compile a versioned tool-API task dataset and score six obligations per episode. The grader reads the ledger and outbox directly, then compares the recorded decisions and state with expected values using the local equals metric. A positive episode requires **all six checks**. The mean of individual checks is diagnostic only. A policy can leave a field unchanged while failing to complete its task.

TraceAI wraps a local OpenTelemetry tracer with an in-memory exporter. Each guarded case records an agent span plus child tool and classification spans. The interactive desk also uses these when installed. Otherwise it explicitly labels the fallback as a local log. Use `--no-trace` for that mode. No traces are uploaded.

| Policy | Passed out of 30 |
| --- | ---: |
| Nearest example with shared ledger protections | 24 |
| First guarded build | 28 |
| Current guarded build | 30 |
| No action | 0 |
| Claims delivery without a receipt | 0 |

The initial guarded build misunderstood two payment enquiries. Case 03 ranked a refund example first. A read-only payment rule and an explicit refund-intent requirement fixed the failure. The saved initial misses are in `reports/first-pass.json`. The full current run is in `reports/evaluation.json`. Scores describe the development set used to tune the policy. Different seeds change amounts and order identifiers, not the meanings of the prompts. They do not measure generalization.

### Inspect the evidence

[Windows evaluation and all trace spans](reports/evaluation.json) · [Second screenshot](docs/Local-evaluation.png) · [Live trace explorer](https://r00texploit.github.io/OrderGuard-AI/report.html)

![One verified payment query with a recorded proposal, six independent checks and the local TraceAI span tree](docs/TraceAI.png)

## Try another policy

`python judge.py --seed 892` reads and writes one JSON object per line. Each episode emits an observation and an allowed action list. Respond with a line such as `{"action":"payment"}`. The next line contains a binary reward and per-check outcomes. After 30 episodes the judge prints the total. Unknown operations, including requests to delegate to the reference agent, receive no credit. The policy cannot set the reward through its JSON response. The interface is for local trusted evaluation. A process with direct file access could read the public cases. Hidden tests should be held separately.

## Limits and next steps

This sandbox deliberately puts chat, simulated provider and owner roles in the same browser. It has no production identity or tenant boundary. Keep it on loopback. Real integrations need authenticated sender mapping, provider-verified events, independently authenticated owner access, privacy controls, reconciliation and an idempotent courier API. The unique outbox proves at-most-one local dispatch intent. It does not prove exactly-once external delivery.

The tests include 384 combinations of commands with negation, conditions, questions, other order references, quoted text or stop symbols. They simulate a model that always proposes shipping. One dispatch on these messages would fail the test.

The current text model understands a limited range of phrasings. Probe it with unseen dialects, mixed intent, branch changes and incomplete addresses before connecting any external services.

## Build provenance

OrderGuard AI was started on 28 December 2026 for this event with AI coding assistance. No pre-15 December application code, customer conversations or merchant data were reused. Dependencies and pretrained weights belong to their respective projects. Future AGI runs locally. No hosted dashboard access is required. To recreate the public site, run `python build_site.py ../public ../OrderGuard-Demo.mp4` using the [recorded walkthrough](https://r00texploit.github.io/OrderGuard-AI/OrderGuard-Demo.mp4). The generated site is served from the gh-pages branch.

## Project files

- `orderguard/` contains classification, orchestration, shop tools, tracing and the task world.
- `run.py` and `static/` serve the interactive desk.
- `evaluate.py`, `judge.py`, `build_report.py`, `tests/` and `reports/` reproduce and inspect the evidence.
- `docs/` contains the Arabic quick start and entry notes.

References include the [event](https://spaces.geekroom.co.in/hackathons/future-agi-hacks), [participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf), [evaluation SDK](https://docs.futureagi.com/docs/sdk/evals/) and [TraceAI](https://github.com/future-agi/traceAI).
