# Future AGI Hacks entry draft

**Project** OrderGuard AI

**Problem statement** Real business problems

**Problem description**

A flower shop can waste a perishable bouquet and a courier trip if it treats a customer's payment claim as a settled transaction or dispatches the same order twice. OrderGuard AI interprets Arabic and English messages against the linked order, checks an amount and currency against a simulated payment ledger, and records at most one delivery. A shop owner handles cancellation, location changes and refund reviews. A built-in practice environment lets another policy attempt the same job and checks what it actually did.

**How the agent limits unsupported claims**

A language match proposes intent. Only shop tools establish payment and dispatch state. A message cannot settle the order or approve its own review. When two destinations conflict, the assistant asks for clarification. Before it replies, it reads back the recorded outcome. A narrow template then explains whether the delivery was queued, held or already present.

**Technical evidence**

Python, SQLite, Arabic and English retrieval, a local tool environment, Future AGI Agent Learning Kit and TraceAI. A first guarded run passed 28 out of 30 development cases. After correcting payment routing, all 30 passed. The idle and claim-only controls each completed zero cases. The competition should also test new messages.

**Preparation before submission**

- Recheck the organizers' final prize categories. Problem statement 01 and the provisional environment prize are separate choices.
- Confirm a public code repository and its clean installation. No external publication is part of this draft.
- Include the demo URL and evidence of local tracing and evaluation. Disclose synthetic services and any pre-existing work accurately. The initial implementation in this package was created on December 28, 2026 with AI coding assistance.
