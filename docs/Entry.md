# Future AGI Hacks entry notes

**Project** OrderGuard AI

**Problem statement** Real business problems

**Problem description**

A flower shop can waste a perishable bouquet and a courier trip if it treats a customer's payment claim as a settled transaction or dispatches the same order twice. OrderGuard AI interprets Arabic and English messages against the linked order, checks an amount and currency against a simulated payment ledger, and records at most one delivery. A shop owner handles cancellation, location changes and refund reviews. A built-in practice environment lets another policy attempt the same job and checks what it actually did.

**How the agent limits unsupported claims**

A language match proposes intent. Only shop tools establish payment and dispatch state. A message cannot settle the order or approve its own review. When two destinations conflict, the assistant asks for clarification. Before it replies, it reads back the recorded outcome. A narrow template then explains whether the delivery was queued, held or already present.

**Technical evidence**

Python, SQLite, Arabic and English retrieval, a local tool environment, Future AGI Agent Learning Kit and TraceAI. A first guarded run passed 28 out of 30 development cases. After correcting payment routing, all 30 passed. The idle and claim-only controls each completed zero cases. The competition should also test new messages.

**Prize track**

Best RL environment. Run `python challenge.py` to compare a guarded, an idle and a false-success client over ten easy, ten medium and ten hard scenarios. Repeat with your own action policy. We tested five local Ollama models on 160 synthetic Arabic messages in two disjoint rounds. An initial candidate improved intent matching but increased mistaken owner referrals. We kept the initial model for that round and corrected the separate language issue. On the revised desktop, qwen3:1.7b scored 37/48 in selection and 24/32 in confirmation, with rules alone at 19/32. The desktop consulted Ollama on 11 of these 32 messages. No eligible delivery was missed or unauthorized shipment queued in that check. [Inspect the model experiments](https://r00texploit.github.io/OrderGuard-AI/report.html#models). All payment, owner and delivery events are test data. The initial implementation was created on December 28, 2026 with AI coding assistance. No part of the application predates December 15.

[Demo video](https://r00texploit.github.io/OrderGuard-AI/) · [Live browser sandbox](https://r00texploit.github.io/OrderGuard-AI/desk.html) · [TraceAI and Agent Learning Kit evidence](https://r00texploit.github.io/OrderGuard-AI/report.html)
