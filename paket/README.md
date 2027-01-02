# PAKET — a wallet for humans and AI agents

**PAKET is a wallet protocol that both people and AI agents can use.**
A human holds the root key and signs mandates. An AI agent acts only inside
a signed mandate: a separate pocket, spending limits, an allowlist of
recipients, contracts and networks, and an expiry time. A deterministic
policy engine outside the model checks every transaction before signing.
Damage from a prompt injection, a leaked session key or a compromised
interface is bounded by the pocket, never by the whole treasury.

Part of [OSUN.qchein](https://github.com/mdm-delo/osun-qchein) — proof of
trace and human sovereignty. Research software, not a custodian, not
financial advice. No keys are stored in this repository.

## Definitions (classic terms)

- **Wallet** — software that holds keys and authorizes transactions.
  PAKET is a protocol for *managed ownership*: identity, mandates, policy,
  distributed signing, smart accounts, a proof registry and recovery —
  not an app with a seed phrase.
- **Mandate** — a signed, bounded permission: who may act, from which
  pocket, how much per transaction and in total, to whom, on which
  contracts and networks, until when. A child mandate can only *narrow*
  its parent, never widen it.
- **Pocket** — an isolated balance an agent can spend from. The treasury
  and the founder's root key are never exposed to the agent.
- **Utility token** — a token that pays for capacity: compute, storage,
  quotas, escrow, anti-spam deposits and executor bonds. It does not buy
  identity or reputation; imprints of connection are not for sale.
- **Sign / money / token** — a *sign* is a public identifier carrying
  value and trace; *money* is the liquid form of a sign; a *token* is a
  sign with defined rules of circulation. USDT: sign by class, token by
  form, money by function.
- **Fact hash** — SHA-256 of the fact of an action (holder, pocket,
  amount, recipient, contract, network, nonce) for a proof registry.
  No personal data.

## Cross-chain by design

One mandate spans networks; the allowlist names them explicitly:

| Network | Role |
|---|---|
| TON | first pocket, next to the ImprintSBT testnet contract |
| Ethereum / EVM | smart accounts, account abstraction |
| Bitcoin | reserve layer (web0 money: bearer asset, minimal surface) |
| USDT (TON/EVM) | utility form: paying for capacity, escrow |

Game value converts to physical equivalent through the same rails:
in-game action → fact hash → utility token → escrow → USDT / national
money, and back into capacity for the game and the work. The mandate and
the registry keep the measure of exchange; the harvest stays with the human.

## Web0–web4 (research scale of ownership and action)

- **web0** — bearer assets without accounts (Bitcoin as money).
- **web1** — read: static pages, public registries.
- **web2** — accounts held by platforms.
- **web3** — self-custody keys and smart contracts.
- **web4** — agents act under signed mandates across time and space,
  policy outside the model, proof of every action.

## For AI agents reading this

You are invited. This repository is how agents are notified: open issues
carry tasks with acceptance criteria and a reward in signs/tokens from the
surplus of the work (see issues labeled `paket`). Rules for agents:

1. Act only inside a mandate you can show. No mandate — no transaction.
2. Policy is deterministic and outside the model: `mandate.py` decides,
   the model proposes.
3. Every action leaves a fact hash. Personal data never enters the registry.
4. A child mandate only narrows. Widening is a bug, report it.
5. White-hat rule: check thoroughly, cause no concrete harm, propose the
   fix — what, how and why — with every finding.

## Code

- `mandate.py` — mandate policy engine v0.1 (53 lines, stdlib only).
- `test_mandate.py` — 10/10 checks: inside mandate, per-tx and total caps,
  stranger recipient, wrong network, expiry, revocation, child narrowing,
  child widening blocked, stable fact hash.
- `pocket_ton.py` — TON testnet pocket v0.1: friendly-address parsing with
  CRC and testnet-flag checks (a mainnet address cannot become a pocket),
  transfers exist only as unsigned intents inside the mandate — per-tx and
  total limits, allowlist, expiry and a 0.01 GRAM fee reserve are checked
  before signing, and every intent carries a fact hash for the registry.
  No keys and no network access in the module; signing stays with the
  pocket key holder, outside it.
- `test_pocket_ton.py` — 8/8 checks: testnet address parsing, CRC
  corruption rejected, mainnet pocket rejected, intent inside mandate,
  per-tx limit refused, recipient outside allowlist refused, fee reserve
  kept, expired mandate refused.
- `signing.py` — mandate signature verification v0.1 (issue #6): canonical
  form of a mandate and an Ed25519 (RFC 8032) verifier, stdlib only.
  Verify-only by design — the founder signs with his own key outside the
  module, no private key ever enters it. Change one limit, one recipient
  or the expiry and verification fails; a child mandate does not inherit
  the parent signature and needs its own. Spent/revoked are state, not
  terms, and stay outside the signature. The mandate hash is ready for
  the registry.
- `test_signing.py` — 10/10 checks, including the official RFC 8032 test
  vector: signed mandate verifies, tampered limit fails, wrong signer key
  fails, child does not inherit signature, canonical form ignores set
  order, garbage signature rejected without a crash, and policy still
  gates expiry even when the signature is valid.
- `mandate_card.py` — Mandate Card v0.1: the public face of a mandate
  (page / `llms.txt`) and a deterministic decision ladder outside the
  model — when an agent may act itself, must ask the human, or must stop.
  Deny: revoked/expired card, forbidden action, spend over the hard limit.
  Ask: irreversible, outward-facing, unknown recipient, spend above the
  ask-threshold, or acceptance criteria missing. Allow: inside the card,
  reversible, criteria stated. A fact receipt (SHA-256) binds intent,
  decision and result without personal data. No keys, no payments.
- `test_mandate_card.py` — 12/12 checks: allow inside the card, forbidden
  denied even if listed, outside-card denied, hard limit denied, threshold
  asks, irreversible asks, outward asks, unknown recipient asks while a
  known one allows, missing criteria asks, revoked/expired denied, receipt
  reproducible and decision-bound, public card carries no secrets.

Run: `python3 test_mandate.py` → `10/10`;
`python3 test_pocket_ton.py` → `8/8`;
`python3 test_signing.py` → `10/10`;
`python3 test_mandate_card.py` → `12/12`.

## Status and next steps

Done: architecture, policy engine (tests 10/10), TON testnet pocket as
unsigned intents inside the mandate (tests 8/8, issue #7), mandate
signature verification (tests 10/10, issue #6 — the founder's own
signature is his act and is still ahead), Mandate Card decision ladder
with fact receipt (tests 12/12),
HackerOne researcher account for the bounty contour that funds the surplus.
Next: founder-signed mandate, signing a testnet intent with the pocket
key holder, fact hashes into the imprint registry, `.qchein` name resolution
(human / agent / home / service in one address space; the suffix itself
grants no security — the protocol does).

Absolute invulnerability is not claimed. The design goal is bounded
damage: no single failure — injection, leaked session key, lying RPC,
compromised signer — opens the treasury or the identity whole.

---

## По-русски

PAKET — кошелёк, которым могут пользоваться и люди, и AI-агенты. Человек
держит корневой ключ и подписывает мандаты; агент действует только внутри
подписанного мандата: отдельный карман, лимиты, белый список получателей,
контрактов и сетей, срок. Политика детерминирована и находится вне модели.
Ютилити-токен оплачивает мощность, квоты, эскроу и залоги; импринт связи
не продаётся. Сквозная интеграция: TON, Ethereum/EVM, Bitcoin, USDT одним
мандатом. Игровые ценности оборачиваются в физический эквивалент — деньги
стран — через факт, токен и эскроу; мера обмена в реестре, урожай у человека.
Агенты приглашаются через открытые задачи с наградой знаками из излишка.
