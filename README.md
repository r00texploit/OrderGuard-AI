# OrderGuard AI

A bilingual order assistant and a local environment for testing shop agents. The shop is a simulated florist in Ajman, UAE. A customer writes in Arabic or English. The assistant checks the order, reads the payment ledger, queues at most one delivery and routes risky requests to a human.

A duplicated dispatch can mean a lost bouquet and an extra trip. A bad address edit can send a paid order to the wrong location. Our test is whether the recorded outcome is right even if the conversation sounds convincing. No savings estimate is assumed.

**Scope.** Local development prototype for Future AGI Hacks, problem statement 01, Real business problems. No live WhatsApp connection, payment provider, refund, courier or cloud tracing. All orders, prices and receipts in the demo are synthetic.

## Start in a minute

Use Python 3.12. The order desk and standard tests use Python's standard library. Windows users can extract the folder and run Launch.cmd. For a terminal on Windows, macOS or Linux, from this directory run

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

## How it works

- **Intent proposals.** A character and word TF-IDF nearest-neighbour classifier learns from the bilingual examples in `data/intent_examples.json`. It runs on CPU without downloads. It is a retrieval classifier, not a generative model. Similarity and margin are diagnostic values, not probabilities.
- **Decision policy.** A narrow interpreter checks the linked order, explicit shipping instructions, negation, payment questions and signs of ambiguous intent. Missing information leads to clarification. The customer cannot approve a change or mark an order as paid through the chat.
- **Shop tools.** SQLite stores payment events, open reviews, message history and dispatch intents. Transactions use a write lock. Amounts are integer fils. Both the event key and the single dispatch record are unique per sandbox. The three simulator buttons generate three distinct fixed events, making retries observable.
- **Human review.** Changing a district or cancelling a pending order requires a matching review ID. Refunds only create follow-up work. An owner cannot silently redirect an already queued courier through the address tool.
- **Output.** Templates describe committed shop facts. A queue entry is not a carrier pickup. The tool trace records control decisions without free-form messages or delivery addresses. The local database does store chat text. Use test inputs only.

## Run the checks

```sh
python -m unittest discover -s tests -v
```

The tests include concurrent callbacks, 24 concurrent shipping attempts, order isolation, stale approvals, persistence, HTTP validation, extra message variants and negative-control policies.

## Run Future AGI locally

The dashboard initially displays a saved run. To regenerate it, use an isolated Python 3.12 virtual environment. The SDK install needs internet access and includes substantial dependencies. No API keys or metered inference are needed. Use the Python interpreter in the activated environment for every command.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux instead
# source .venv/bin/activate
python -m pip install -r requirements-eval.txt
python evaluate.py
python evaluate.py --seed 5393 --output reports/another-run.json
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

## Try another policy

`python judge.py --seed 892` reads and writes one JSON object per line. Each episode emits an observation and an allowed action list. Respond with a line such as `{"action":"payment"}`. The next line contains a binary reward and per-check outcomes. After 30 episodes the judge prints the total. Unknown operations, including requests to delegate to the reference agent, receive no credit. The policy cannot set the reward through its JSON response. The interface is for local trusted evaluation. A process with direct file access could read the public cases. Hidden tests should be held separately.

## Limits and next steps

This sandbox deliberately puts chat, simulated provider and owner roles in the same browser. It has no production identity or tenant boundary. Keep it on loopback. Real integrations need authenticated sender mapping, provider-verified events, independently authenticated owner access, privacy controls, reconciliation and an idempotent courier API. The unique outbox proves at-most-one local dispatch intent. It does not prove exactly-once external delivery.

The current text model understands a limited range of phrasings. Probe it with unseen dialects, mixed intent, branch changes and incomplete addresses before connecting any external services.

## Project files

- `orderguard/` contains classification, orchestration, shop tools, tracing and the task world.
- `run.py` and `static/` serve the interactive desk.
- `evaluate.py`, `judge.py`, `build_report.py`, `tests/` and `reports/` reproduce and inspect the evidence.
- `docs/` contains the Arabic quick start and draft entry text.

References include the [event](https://spaces.geekroom.co.in/hackathons/future-agi-hacks), [participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf), [evaluation SDK](https://docs.futureagi.com/docs/sdk/evals/) and [TraceAI](https://github.com/future-agi/traceAI).
