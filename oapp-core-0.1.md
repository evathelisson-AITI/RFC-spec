# OAPP Core RFC v0.1

Draft · 20 December 2026

**Open Agent Passport Protocol (OAPP) — Core Specification, version 0.1**

Category: Draft standard for open review · Editor: Eva Thelisson, AI Transparency Institute · Supersedes: OAPP v0.1 Protocol Design Blueprint (20 December 2026)

## Status of this memo

This is a draft for independent architecture and security review, the exit condition of release v0.1 in the blueprint. It is not a ratified standard, a security certification or a claim of regulatory approval, and it is not legal advice. Specification text is offered under CC BY-NC 4.0, and code, schemas and test vectors under the PolyForm Noncommercial License 1.0.0, both subject to counsel review. Commercial use requires a separate licence from the editor.

## Abstract

OAPP lets an enforcement point outside an AI agent decide, for each protected action, whether the agent may act. It defines a signed Digital Agent Passport that binds an agent to an accountable operator, a HOROS lease that grants narrow authority for minutes, a request signature that proves the lease holder is present, a deterministic verification algorithm that fails closed, and signed receipts that make every decision attributable. Trust is federated: each relying institution chooses which issuers, verifiers and jurisdictions it accepts.

OAPP does not prove that an agent is safe, and it cannot force servers outside participating infrastructure to check leases. It enforces at gateways, tool brokers, compute intermediaries and egress points that participants control.

## Requirements language

The key words MUST, MUST NOT, REQUIRED, SHALL, SHALL NOT, SHOULD, SHOULD NOT, RECOMMENDED, NOT RECOMMENDED, MAY and OPTIONAL are to be interpreted as described in BCP 14 (RFC 2119, RFC 8174) when, and only when, they appear in all capitals. Each normative requirement carries an identifier such as **LS-4** so that conformance tests in section 13 can cite it.

## 1 Introduction

OAPP turns the five-layer safety stack of *Which Guardrails for Agent Populations?* (Thelisson, 2026) into wire formats and processing rules that independent parties can implement and test against each other. This document is the Core: it is sufficient to build an issuer, a registry, an enforcement gateway and a verifier that interoperate. Deployment profiles (banking, research, compute provider) and transport bindings beyond HTTPS are separate documents.

### 1.1 Design invariants

The eight invariants of the blueprint are normative for every profile:

1. **INV-1** Every deployed agent instance has a persistent identifier and a traceable operator.
2. **INV-2** No agent can issue, extend, transfer or widen its own authority.
3. **INV-3** Every protected action is mediated by an enforcement point outside the agent runtime.
4. **INV-4** Authority is bounded by the approved Operational Design Domain (ODD), the parent delegation and the task: A\_child = A\_parent ∩ A\_task ∩ ODD.
5. **INV-5** Leases are short-lived, audience-bound, replay-resistant and revocable.
6. **INV-6** An unknown issuer, an invalid signature, an expired lease, a suspended passport or an unavailable mandatory status check results in DENY.
7. **INV-7** Evidence is attributable to an agent instance, operator, lease, resource and enforcement decision.
8. **INV-8** Trust is federated: relying parties choose the issuers, verifiers and jurisdictions they accept.

### 1.2 Goals

- Interoperable, testable formats for passports, leases, intents, status tokens, receipts and trust lists, each with a JSON Schema (Appendix A).
- One deterministic verification algorithm with a closed set of reason codes, so two gateways reach the same decision on the same input.
- Negative conformance tests for expiry, replay, revocation, wrong audience and delegation escalation, the v0.2 exit condition.
- Reuse of existing standards: JWS (RFC 7515), ES256 (RFC 7518), JWK thumbprints (RFC 7638), HTTP Message Signatures (RFC 9421), Content-Digest (RFC 9530) and Certificate Transparency trees (RFC 9162).

### 1.3 Non-goals

- Certifying that an agent or model is safe or benign. A passport is a set of signed assertions; enforcement never depends on inferred intent.
- Universal enforcement. Servers outside participating infrastructure are reached only through participating egress points (section 14.6).
- A single global registry. Registries and trust lists are federated (section 6, section 16).
- Mandatory network technology. IPv6 slicing and SRv6 are OPTIONAL deployment profiles, not dependencies of the Core.

### 1.4 Decisions this version takes

The blueprint left eight decisions open (its section 11). Version 0.1 settles them as follows; each is open to change through the governance process.

| Open decision | OAPP 0.1 resolution | Where |
| --- | --- | --- |
| What a UAI identifies | A logical agent; each runtime instance is a UAI plus an instance label, with its own key | §4 |
| Signature and key profile | JWS compact; ES256 REQUIRED, EdDSA (Ed25519) OPTIONAL; keys bound by RFC 7638 thumbprint | §4.3 |
| Disclosure tiers | Five reader roles; section-level disclosure in the passport; role projections from the registry | §5.4 |
| Lease granularity | One lease per task, bounded by uses, rate and value; one proof of possession per request | §7, §9 |
| Revocation of active sessions | Status tokens live at most 60 s; revocation stops new actions within the token lifetime; executed actions are not undone but are flagged in receipts | §6.5 |
| Federation | Signed trust lists per relying party; accreditation and distrust entries | §16 |
| Containment per risk class | S0–S3 requirements matrix in the conformance profiles | §13.2 |
| Evidence retention | Receipts chained and anchored; retention set by profile, minimum 10 years for the banking profile | §11 |

## 2 Terminology and roles

### 2.1 Terms

| Term | Definition |
| --- | --- |
| Agent | Software that takes actions on systems through tool or API calls, with some autonomy over which calls it makes. |
| Agent instance | One running copy of an agent, holding its own private key. |
| UAI | Unique Agent Identifier of a logical agent (§4.1). |
| IID | Instance identifier: a UAI, a slash and an instance label (§4.2). |
| Passport | Issuer-signed record of an agent’s identity, accountability, authorisation, ODD and evidence (§5). |
| ODD | Operational Design Domain: the approved resources, operations, zones and jurisdictions an agent may ever reach. |
| Grant | One entry of authority: a resource, operations and optional limits (§5.3). |
| Domain of effect | The set of grants a lease carries; never wider than the ODD or the parent lease. |
| HOROS lease | Short-lived signed authorisation for a task, bound to one instance key and one or more audiences (§7). |
| Intent descriptor | Originator-signed statement of a task: purpose, outcome, constraints (§7.4). |
| Protected action | Any operation on a resource that a relying party has placed behind an enforcement point. |
| Enforcement point (gateway) | Component outside the agent runtime that verifies leases, holds downstream credentials and records decisions. |
| Receipt | Gateway-signed record of one decision (§11). |
| Status token | Short-lived signed statement of a passport’s current status (§6.4). |
| Trust list | Signed list of entities a relying party accepts, with their keys and accreditation (§16.1). |
| Relying party | Institution that operates or contracts enforcement points and decides whom to trust. |
| Qualified Intermediary (QI) | Accredited compute, network or data-centre provider that conditions access on passport and lease validity and reports agreed telemetry. |
| Containment profile | S0, S1, S2 or S3: the isolation and monitoring level required for a risk class (§13.2). |

### 2.2 Roles

| Role | Holds | Signs | Never does |
| --- | --- | --- | --- |
| Operator | Agent deployment, operator key | Intent descriptors; key-registration requests | Signs or edits passport sections 6–8; issues root leases |
| Passport issuer / registry | Passport records, status | Passports, status tokens | Issues leases (unless also accredited as HOROS issuer) |
| HOROS issuer | Policy decision point | Root leases | Grants beyond the ODD |
| Agent instance | One private key | Request signatures; derived leases for its children | Signs its own root lease or widens a parent grant |
| Gateway | Downstream credentials, route table | Receipts | Forwards a request before a decision |
| Independent verifier | Receipt logs | Assurance statements, signed tree heads | Is funded by the party it assesses |
| Trust-list publisher | Accreditation decisions | Trust lists | Holds agent or operator private keys |
| Authority | Supervisory mandate | Suspensions and revocations through the registry | — |

One organisation MAY hold several roles. A bank piloting OAPP typically runs the registry, the HOROS issuer and the gateway itself; the roles stay separate in keys and logs (**RL-1**: one key MUST NOT serve two roles).

## 3 Architecture overview and trust model

An agent never reaches a protected resource directly: it presents a lease and a signed request to a gateway, and only the gateway holds the downstream credential.

```mermaid
flowchart LR
  OP["Operator / workflow"] -- "1 signs intent" --> HI["HOROS issuer"]
  HI -- "2 issues lease (cnf.jkt)" --> AG["Agent runtime<br/>(untrusted)"]
  AG -- "3 lease + RFC 9421 signature" --> GW["Enforcement gateway"]
  RG["Registry"] -- "4 status tokens (≤ 60 s)" --> GW
  TL["Trust-list publisher"] -- "5 trust list" --> GW
  GW -- "6 service credential, ALLOW/NARROW only" --> RS["Protected resource"]
  GW -- "7 signed receipt" --> LOG["Transparency log<br/>(RFC 9162)"]
  LOG -- "8 signed tree heads" --> AU["Auditor / authority"]
```

*Figure 1: Every protected action passes a gateway the agent cannot reach.*

The operator signs what the task is; the HOROS issuer signs what the agent may do for it; the gateway checks both against registry status and the relying party’s trust list, and signs what it decided.

### 3.1 Layers

| Layer | Question it answers | OAPP artefacts |
| --- | --- | --- |
| Transport and containment | Who can reach whom? | Route table, egress gateway, containment profile S0–S3 |
| Identity | Who is the agent, and is it still allowed to operate? | UAI, instance keys, passport, status token |
| Capability | What may it do now, for this task? | HOROS lease, intent descriptor, delegation chain |
| Verification | What was authorised, and what happened? | Receipts, hash chain, signed tree heads |
| Governance | Whom does this relying party trust? | Trust list, accreditation, distrust entries |

### 3.2 Trust model

- **TM-1** A relying party MUST evaluate every signature against its own trust list (§16). No key is trusted because a message names it.
- **TM-2** The agent runtime is untrusted. Its private key may be misused by a compromised runtime until the key is revoked; OAPP limits the damage to the lease’s domain, uses and lifetime.
- **TM-3** Operators are trusted only for what they sign: intent descriptors and registration requests. Passport sections 6–8 (performance, swarm, interactions) MUST be written by the registry from infrastructure evidence, never by the operator or the agent.
- **TM-4** Gateways are trusted by the relying party that runs them. Their receipts are evidence only to the extent their keys are protected and their logs are independently anchored (§11.3).
- **TM-5** Clocks: all parties MUST keep time within 5 s of UTC. Verifiers apply a skew tolerance of at most 30 s (profile value, §13.2).

## 4 Identifiers and keys

### 4.1 Unique Agent Identifier (UAI)

A UAI names a logical agent for its whole life and is never reused. Its form is `RR-AIP-YYYY-CC-NNNNN-KKKK`:

| Part | Meaning | Syntax |
| --- | --- | --- |
| RR | Registry region (EU, CH, …) | 2 uppercase letters |
| AIP | Literal: agent identification prefix | `AIP` |
| YYYY | Year of first registration | 4 digits |
| CC | Country or sub-national code of the registering registry (VD, FR, …) | 2 uppercase letters |
| NNNNN | Serial, unique within RR-YYYY-CC | 5 digits |
| KKKK | Check code | 4 characters of Crockford base32 |

- **ID-1** The check code MUST be the first 20 bits of SHA-256 over the ASCII prefix `RR-AIP-YYYY-CC-NNNNN`, written as four Crockford base32 characters, most significant first. Example: `CH-AIP-2026-VD-10406-14EK`.
- **ID-2** Verifiers MUST reject a UAI whose syntax or check code is wrong (`uai_malformed`) before any network lookup.
- **ID-3** Identifiers in the earlier `EU-AIP-…` prototype format are UAIs under this section once their check code is recomputed per ID-1.

### 4.2 Instance identifiers

An instance identifier (IID) is the UAI, a slash and an instance label of 1–32 lowercase letters, digits or hyphens: `CH-AIP-2026-VD-10406-14EK/i-01`.

- **ID-4** Each running instance MUST have its own IID and its own key pair. Instances MUST NOT share private keys.
- **ID-5** The passport lists every valid instance key with its label (§5.2). The number of keys MUST NOT exceed `identity.max_instances` plus keys in rotation overlap.
- **ID-6** The `sub` of a lease is an IID whenever the passport’s `instance_model` is `cohort`; it MAY be the bare UAI for `single`.

### 4.3 Keys and signatures

- **KS-1** All OAPP objects are JWS Compact Serialization (RFC 7515) with an embedded JSON payload. Detached payloads and JWS JSON Serialization are NOT used in 0.1.
- **KS-2** Implementations MUST support `ES256` (ECDSA P-256 with SHA-256, RFC 7518). They MAY support `EdDSA` with Ed25519 (RFC 8037). `none`, every HMAC algorithm and every RSA algorithm MUST be rejected (`alg_forbidden`).
- **KS-3** The protected header MUST contain exactly `alg`, `typ` and `kid`; any other member (notably `jwk`, `jku`, `x5u`, `x5c`, `crit`) MUST cause rejection (`header_forbidden`). Keys are never taken from the message itself.
- **KS-4** `kid` MUST be the RFC 7638 SHA-256 JWK thumbprint of the signing public key, base64url without padding (43 characters).
- **KS-5** An agent’s lease-holder binding is `cnf.jkt` (the same thumbprint), as in RFC 9449. The full public key is resolved from the passport, never from the lease.
- **KS-6** Instance keys SHOULD be generated and held in hardware (TPM, secure enclave, HSM) and flagged `hardware_backed: true`. Profiles at S3 MUST require it.
- **KS-7** Key rotation: a new key is added to the passport (new `version`) before the old key’s `not_after`; the overlap MUST NOT exceed 24 hours. Removing a key from the passport revokes it.
- **KS-8** Media types: `application/oapp-passport+jwt`, `application/horos-lease+jwt`, `application/oapp-intent+jwt`, `application/oapp-status+jwt`, `application/oapp-receipt+jwt`, `application/oapp-trust-list+jwt`. The `typ` header carries the part after `application/`.

| Object | `typ` | Signed by | Key found in |
| --- | --- | --- | --- |
| Passport | `oapp-passport+jwt` | Passport issuer | Trust list (role `passport_issuer`) |
| Status token | `oapp-status+jwt` | Passport issuer or registry | Trust list (`passport_issuer` or `registry`) |
| Intent descriptor | `oapp-intent+jwt` | Originator | Passport `accountability.operator.keys`, or trust list |
| Root lease | `horos-lease+jwt` | HOROS issuer | Trust list (`horos_issuer`) |
| Derived lease | `horos-lease+jwt` | Parent instance | Passport `identity.keys` of the parent |
| Receipt | `oapp-receipt+jwt` | Gateway | Trust list (`gateway` or `qualified_intermediary`) |
| Trust list | `oapp-trust-list+jwt` | Trust-list publisher | Relying party’s configured anchor |

## 5 Digital Agent Passport

A passport is a JWS (`typ: oapp-passport+jwt`) signed by an accredited passport issuer, whose payload conforms to `passport.schema.json` (Appendix A.2). It states who the agent is, who answers for it, what it may ever do and under which containment, plus evidence written by others. It does not certify safety.

### 5.1 Top-level members

| Member | Req. | Content |
| --- | --- | --- |
| `oapp` | MUST | `passport/0.1` |
| `uai` | MUST | The agent’s UAI (§4.1) |
| `version` | MUST | Integer, +1 on every change; status tokens and leases bind to it |
| `status` | MUST | `ACTIVE`, `SUSPENDED`, `REVOKED` or `EXPIRED` (§6.3) |
| `status_reason` | when not ACTIVE | Reason code, who acted (`operator`, `issuer`, `authority`, `verifier`), when |
| `issued_at`, `valid_until` | MUST | NumericDate; `valid_until` ≤ `issued_at` + 365 days |
| `issuer` | MUST | Issuer id and `kid` |
| `identity` | MUST | Field 1 |
| `accountability` | MUST | Field 2 |
| `authorisation` | MUST | Field 3 |
| `odd` | MUST | Field 4 |
| `assurance` | SHOULD | Field 5: list of signed assurance statements |
| `performance` | MAY | Field 6: computed by the registry from receipts |
| `swarm` | MUST if the agent delegates | Field 7 |
| `interactions` | MAY | Field 8: pointers to evidence, never the logs themselves |
| `disclosure` | MUST | Reader roles per section (§5.4) |

### 5.2 The eight fields

| # | Field | Written by | Normative content |
| --- | --- | --- | --- |
| 1 | `identity` | Operator, verified by issuer | Name, type, cohort; `instance_model` (`single` or `cohort`); `max_instances`; instance keys with label, `use: oapp-pop`, `hardware_backed`; model provider, name, version and `digest` (`sha-256:` + base64url, or `undisclosed`); runtime |
| 2 | `accountability` | Operator, verified by issuer | Operator name and legal identifier; operator keys for intent signing; jurisdiction; accountable role; contact; insurance reference where required |
| 3 | `authorisation` | Operator, approved by issuer | Purpose; prohibited actions; `grants`; per-action and per-day value limits; `step_up` patterns; delegation policy (`allowed`, `max_depth` ≤ 4, `max_children`) |
| 4 | `odd` | Approved by the authority or risk function named in `approved_by` | `grants` (the ceiling for every lease), jurisdictions, channels, network zones, `containment` S0–S3, validity, `out_of_domain` behaviour |
| 5 | `assurance` | Independent verifier | Type, report reference, verifier, level (`self`, `basic`, `substantial`, `high`), dates, limitations, optional detached signature |
| 6 | `performance` | Registry, from receipts | Window, success and error rates, blocked attempts, drift score, incident references |
| 7 | `swarm` | Operator, checked against receipts | Cohort, role, parent, children, permitted peer channels |
| 8 | `interactions` | Registry | URIs of the interaction graph and evidence store |

- **PP-1** No field may be written solely by the party it describes. A registry MUST reject an operator submission that contains `performance` or `interactions` (`field_not_writable`).
- **PP-2** `authorisation.grants` MUST be a subset of `odd.grants` (§8.2 defines subset). An issuer MUST refuse a passport that violates this (`grant_exceeds_odd`).
- **PP-3** A passport MUST NOT contain private keys, credentials, client data or raw logs. The schema rejects private JWK members.
- **PP-4** Members not defined in the schema MUST be rejected in 0.1 (`additionalProperties: false`). Extensions use a future minor version (§16.3).

### 5.3 Grants

A grant is `{res, ops, data_classes?, dest?, max_value?, max_bytes?}`.

- `res` is a dotted resource name chosen by the relying party (`cases.payment_exceptions`). A trailing `.*` covers every resource below that prefix.
- `ops` lists operation names (`read`, `create`, `update`, `submit`, `delete`, …); `*` means every operation and SHOULD NOT appear outside `odd`.
- `data_classes` uses the closed set `public`, `internal`, `confidential`, `client_identifying`, `secret`.
- `max_value` is a decimal string amount and an ISO 4217 currency; amounts are compared only in the same currency.
- **GR-1** Resource names and operations are defined by the relying party’s route table (§10.2). The agent never names the resource a gateway checks; the gateway derives it from the request.

### 5.4 Disclosure tiers

Five reader roles extend the four of the prototype with the counterparty level of the source paper:

| Role | Code | Typical reader |
| --- | --- | --- |
| User | `pub` | Anyone interacting with the agent |
| Counterparty | `cpt` | A server, payment provider or data centre about to act on a request |
| Deployer | `dep` | The institution that integrates the agent |
| Integrator | `int` | Maintenance, migration and retirement |
| Authority | `aut` | Supervisor or market-surveillance authority |

- **DS-1** `disclosure` maps each present section to the roles allowed to read it. `identity` MUST include `pub`. `aut` MUST be included for every section.
- **DS-2** A registry answers a resolve request with a role projection: sections the caller’s role may not read are replaced by `{"withheld": true, "readers": [...]}`. The projection is signed by the registry as a new JWS; the issuer’s original is released only to `aut` and `dep`.
- **DS-3** The caller’s role MUST be established by authentication (mutual TLS, OAuth 2.0 client credentials or workload identity), never by a request parameter.
- **DS-4** Profiles MAY replace a sensitive value with a salted SHA-256 commitment and disclose it selectively; the 0.1 Core does not define the disclosure protocol.

## 6 Registry protocol and passport lifecycle

A registry stores passports, answers role-projected resolve requests and issues status tokens that live 60 seconds at most, so a suspension takes effect everywhere within about a minute.

### 6.1 Transport and authentication

- **RG-1** All registry endpoints MUST be served over HTTPS (TLS 1.3 RECOMMENDED, TLS 1.2 minimum).
- **RG-2** Write operations MUST be authenticated and MUST carry a JWS signed by a key entitled to that operation (table 6.3). Read operations authenticate the caller to establish its reader role (DS-3); unauthenticated callers get the `pub` projection.
- **RG-3** Request and response bodies are JSON (RFC 8259) or a compact JWS with the media types of KS-8. Errors use RFC 9457 problem details with an OAPP reason code in `type`.

### 6.2 Endpoints

| Operation | Method and path | Caller | Result |
| --- | --- | --- | --- |
| register | `POST /passports` | Operator (operator-signed draft) | 201 + passport JWS, `version` 1, `status` ACTIVE |
| resolve | `GET /passports/{uai}` | Any | Role projection (DS-2) |
| status | `GET /passports/{uai}/status` | Any | Status token, `oapp-status+jwt` |
| update | `POST /passports/{uai}/versions` | Operator | New version after issuer approval; `version` +1 |
| suspend | `POST /passports/{uai}/suspend` | Operator, issuer, authority, verifier | `SUSPENDED` + `status_reason` |
| reinstate | `POST /passports/{uai}/reinstate` | The party that suspended, or authority | `ACTIVE` |
| revoke | `POST /passports/{uai}/revoke` | Issuer, authority | `REVOKED` (final) |
| rotate-key | `POST /passports/{uai}/keys` | Operator | New version with the key set changed (KS-7) |
| subscribe | `GET /passports/{uai}/events` | Gateway, QI, authority | Server-sent events, one per status change |

### 6.3 Lifecycle

```mermaid
stateDiagram-v2
  [*] --> ACTIVE: register (approved)
  ACTIVE --> SUSPENDED: suspend
  SUSPENDED --> ACTIVE: reinstate
  ACTIVE --> EXPIRED: valid_until passes
  SUSPENDED --> EXPIRED: valid_until passes
  EXPIRED --> ACTIVE: renew (new version)
  ACTIVE --> REVOKED: revoke
  SUSPENDED --> REVOKED: revoke
  EXPIRED --> REVOKED: revoke
  REVOKED --> [*]
```

*Figure 2: Passport lifecycle. Only REVOKED is final; every other state can return to ACTIVE.*

| From | Event | To | Who may trigger | Effect on leases |
| --- | --- | --- | --- | --- |
| — | register (approved) | ACTIVE | Issuer | Leases may be issued |
| ACTIVE | suspend | SUSPENDED | Operator, issuer, authority, verifier | No new lease; existing leases fail at next status check |
| SUSPENDED | reinstate | ACTIVE | Suspending party or authority | New leases only; old leases stay invalid if expired |
| ACTIVE, SUSPENDED | `valid_until` passes | EXPIRED | Automatic | As suspend |
| EXPIRED | renew | ACTIVE | Issuer, as a new version | New leases bind the new version |
| any but REVOKED | revoke | REVOKED | Issuer, authority | Permanent; the UAI is never reused |

- **LC-1** An operator MUST NOT reinstate a passport suspended by an issuer, authority or verifier (`reinstate_not_permitted`).
- **LC-2** Every transition MUST increment `version`, so a lease or status token naming an older version can be detected (`passport_version_stale`).
- **LC-3** A revoked UAI MUST NOT be reissued, and its keys MUST NOT appear in any later passport.

### 6.4 Status tokens

A status token (`status.schema.json`) states `uai`, `pv` (passport version), `status`, `model_digest`, the currently valid instance key ids and a list of individually revoked lease `jti`.

- **ST-1** `exp` − `iat` MUST NOT exceed 60 seconds. A gateway MUST NOT rely on a token after its `exp`.
- **ST-2** A gateway MUST hold a status token no older than the profile’s maximum staleness (S0–S2: 60 s; S3: 30 s). If it cannot obtain one, the decision is DENY with `status_unavailable` (INV-6).
- **ST-3** Gateways SHOULD subscribe to status events and SHOULD treat an event as authoritative immediately, before the next token.
- **ST-4** A registry MAY sign status tokens with a registry key distinct from the passport issuer’s key, if that key is listed under role `registry` in the relying party’s trust list.

### 6.5 Revocation semantics

- **RV-1** Suspension or revocation stops new actions; it does not undo actions already executed. Gateways MUST emit a receipt with decision `REVOKE` for every session terminated because of it.
- **RV-2** Worst-case latency from a status change to refusal at a subscribed gateway is the event delivery time; at a polling gateway it is the maximum staleness of ST-2. Relying parties MUST measure and report this latency (pilot acceptance criterion).
- **RV-3** A single lease is revoked by adding its `jti` to the next status token. Because leases expire within 15 minutes (LS-6), revoked-lease lists stay short.
- **RV-4** Revoking a parent lease or suspending a parent passport invalidates every derived lease whose `lin` names it.

## 7 HOROS lease

A HOROS lease is a JWS (`typ: horos-lease+jwt`) that authorises one agent instance to perform a bounded set of actions for one task, at named enforcement points, for at most 15 minutes. It is not a bearer token: without the instance’s private key it is useless (§9).

### 7.1 Claims

| HOROS element | Claim | Req. | Rule |
| --- | --- | --- | --- |
| — | `oapp` | MUST | `lease/0.1` |
| Replay control | `jti` | MUST | 16–64 base64url characters, at least 128 bits of randomness, unique per issuer |
| Principal | `sub`, `cnf.jkt` | MUST | IID (or UAI for single-instance agents) and the thumbprint of the key that must sign requests |
| Lineage | `lin`, `prn`, `depth` | MUST (`prn` on derived leases) | Ordered chain from originator to holder; `prn` = SHA-256 of the parent lease’s compact JWS; `depth` 0 for root |
| Audience | `aud` | MUST | 1–8 enforcement point or trust-domain identifiers |
| Domain of effect | `dom` | MUST | 1–64 grants, each covered by the passport ODD and by the parent (§8) |
| Duration | `iat`, `nbf`, `exp` | MUST | `exp` − `nbf` ≤ 900 s; derived: `exp` ≤ parent `exp` |
| Anchoring milestone | `anc` | MUST | Jurisdiction, legal basis, issuer policy profile and its version |
| Intent | `int` | MUST | Compact JWS of the intent descriptor (§7.4) |
| Constraints | `cns` | SHOULD | `max_uses`, `rate`, `max_value`, `max_bytes`, `concurrency`, `step_up` |
| Status binding | `sts` | MUST | Passport version `pv`, status URI, containment profile |
| Approval | `apr` | only after STEP\_UP | Approver, time, hash of the approval record |

### 7.2 Issuance rules

- **LS-1** A HOROS issuer MUST NOT issue a lease unless the passport is ACTIVE, its version equals `sts.pv`, and the issuer holds a status token valid under ST-2.
- **LS-2** `dom` MUST be covered by `odd.grants` and by `authorisation.grants` (PP-2), and MUST NOT include operations that the passport lists under `prohibited`.
- **LS-3** `aud` MUST name only enforcement points that the issuer’s policy profile allows for that resource. Wildcard audiences are forbidden.
- **LS-4** The issuer MUST verify the intent descriptor’s signature against an operator key in the passport or an originator key in its trust list, and MUST check that `int.subject` equals the lease’s UAI.
- **LS-5** Before issuing, the issuer MUST authenticate the requesting instance by a proof of possession of the key named in `cnf.jkt`, created within the last 60 seconds.
- **LS-6** `exp` − `nbf` MUST NOT exceed 900 seconds. Profiles MAY set a lower ceiling; the banking profile sets 300 seconds at S2 and 120 seconds at S3.
- **LS-7** A lease MUST NOT be renewed. Continuing work requires a new lease with a new `jti` (renew-by-reissue).
- **LS-8** Every `step_up` pattern of the passport that matches a grant in `dom` MUST be copied into `cns.step_up`; an issuer MUST NOT drop a required human approval.

### 7.3 Issuer API

| Operation | Method and path | Body | Result |
| --- | --- | --- | --- |
| request-lease | `POST /leases` | Intent JWS, requested `dom`, `aud`, requested lifetime, PoP of the instance key | 201 + lease JWS, or 403 + reason code |
| delegate | `POST /leases/{jti}/children` | Child IID, requested `dom`, PoP of the parent key | 201 + derived lease signed by the issuer (issuer-mediated delegation, §8.3) |
| revoke | `POST /leases/{jti}/revoke` | Reason code | 204; `jti` appears in the next status token |
| step-up | `POST /leases/{jti}/approvals` | Approval record signed by the approver | 201 + single-use lease with `apr` and `cns.max_uses` = 1 |

### 7.4 Intent descriptor

An intent descriptor (`typ: oapp-intent+jwt`, `intent.schema.json`) is signed by the originator: an operator workflow, an approved system or a named human.

- **IN-1** It MUST contain `task_id`, `purpose`, `outcome`, `originator`, `subject` (the UAI), `iat` and `exp`; `exp` − `iat` MUST NOT exceed 24 hours.
- **IN-2** Intent is declared, not inferred. Gateways do not judge whether a request serves the intent; they enforce `dom` and `cns`. The intent is evidence of who asked for what, and is compared with observed conduct after the fact (passport field 6, drift).
- **IN-3** Intent may reveal business strategy or personal data. It is disclosed to the counterparty and the authority, never broadcast; receipts reference the lease, not the intent text.

### 7.5 Lease lifecycle

| State | Entered when | Leaves to |
| --- | --- | --- |
| ISSUED | Signed by the issuer or parent | VALID at `nbf` |
| VALID | `nbf` ≤ now < `exp`, passport ACTIVE, `jti` not revoked | EXHAUSTED, EXPIRED, REVOKED |
| EXHAUSTED | Uses reached `cns.max_uses` at an enforcement point | Final |
| EXPIRED | now ≥ `exp` + skew | Final |
| REVOKED | `jti` listed in a status token, passport not ACTIVE, or a lease in its `lin` revoked | Final |

- **LL-1** Use counting is per enforcement point unless the profile defines a shared counter. A lease with `max_uses` and more than one audience SHOULD NOT be issued without one.
- **LL-2** Every final state is final: no event returns a lease to VALID.

## 8 Delegation and attenuation

A child’s authority is the intersection of its parent’s authority, its task and its own ODD, A\_child = A\_parent ∩ A\_task ∩ ODD; every link in a chain must be checkable without trusting the agent that built it.

### 8.1 Chain format

A delegated request carries the whole chain in one header, root first, links separated by `~`:

```
Horos-Lease: <root lease JWS>~<child lease JWS>~<grandchild lease JWS>
```

- **DL-1** A chain MUST NOT exceed 5 links (depth 4). It MUST NOT exceed `authorisation.delegation.max_depth` of the root passport.
- **DL-2** The root link MUST be signed by a HOROS issuer in the trust list. Each later link MUST be signed either by the key named in its parent’s `cnf.jkt` (local delegation) or by a HOROS issuer (issuer-mediated delegation, §7.3).
- **DL-3** Profiles at S3 MUST use issuer-mediated delegation, so every child lease is visible to the issuer.

### 8.2 Coverage: when one grant covers another

Grant P covers grant c when every test below holds:

1. **Resource**: `c.res` = `P.res`; or `P.res` ends in `.*` and `c.res` begins with `P.res` minus the `*`. A `c.res` ending in `.*` is covered only by an equal or wider `.*` grant.
2. **Operations**: every element of `c.ops` is in `P.ops`, or `P.ops` contains `*`. A child `*` requires a parent `*`.
3. **Data classes**: if `P.data_classes` is present, `c.data_classes` MUST be present and a subset.
4. **Destinations**: if `P.dest` is present, `c.dest` MUST be present and a subset.
5. **Value**: if `P.max_value` is present, `c.max_value` MUST be present, in the same currency, and not greater.
6. **Volume**: if `P.max_bytes` is present, `c.max_bytes` MUST be present and not greater.

A domain C is covered by a domain P when **each** grant of C is covered by **one** grant of P. Grants are never merged to cover a child grant.

### 8.3 Rules for a derived lease

| Claim | Rule against the parent link |
| --- | --- |
| `iss` | Parent `sub` (local) or the HOROS issuer (issuer-mediated) |
| `sub` | Different from every earlier `sub` in the chain |
| `cnf.jkt` | A key listed for `sub` in the passport that governs `sub` |
| `prn` | Base64url SHA-256 of the parent link’s compact JWS, exactly as transmitted |
| `lin` | Parent `lin` plus `{by: parent sub, lease: prn}` |
| `depth` | Parent `depth` + 1 |
| `aud` | Subset of parent `aud` |
| `dom` | Covered by parent `dom` and by the ODD of the passport governing `sub` |
| `nbf`, `exp` | `nbf` ≥ parent `nbf`; `exp` ≤ parent `exp` |
| `cns` | Each limit present in the parent is present and not greater; `step_up` is a superset of the parent’s |
| `anc` | Equal to the parent’s |
| `int` | Equal to the parent’s, or a new intent whose originator is the parent `sub` and whose `subject` is the child’s UAI |
| `sts.pv` | The version of the passport governing `sub` |

- **DL-4** A verifier MUST reject a chain if any rule of 8.3 fails for any link (`delegation_widened`, `delegation_outlives_parent`, `chain_broken`, `delegation_depth_exceeded`).
- **DL-5** Cross-agent delegation: `sub` MAY name an instance of another UAI only if that UAI’s passport has `swarm.parent` equal to the root UAI and is ACTIVE. The verifier MUST then obtain a status token for both passports.
- **DL-6** Suspending or revoking any passport named in a chain, or revoking any `jti` in it, invalidates every later link (RV-4).
- **DL-7** Delegation never removes a required human approval: a child whose request matches a parent `step_up` pattern is subject to STEP\_UP even if its own `cns` omits it.

## 9 Request presentation and proof of possession

Every protected request carries the lease chain and an RFC 9421 HTTP Message Signature made with the leaf instance key, so a stolen lease cannot be replayed and the same request format can sit beside the signed-agent schemes edge networks already verify.

### 9.1 Request header fields

| Field | Req. | Content |
| --- | --- | --- |
| `Horos-Lease` | MUST | Lease chain, root first, `~`-separated (§8.1) |
| `Agent-Model-Digest` | MUST | `sha-256:` + base64url digest of the model actually serving the request, or `undisclosed` if the passport says so |
| `Content-Digest` | MUST when the request has content | RFC 9530, `sha-256` |
| `Idempotency-Key` | SHOULD for unsafe methods | 16–64 characters, unique per lease |
| `Signature-Input` | MUST | RFC 9421 signature parameters under the label `oapp` |
| `Signature` | MUST | RFC 9421 signature value under the label `oapp` |

### 9.2 Signature profile

- **PS-1** Covered components MUST be, in this order: `"@method"`, `"@target-uri"`, `"horos-lease"`, `"agent-model-digest"`, then `"content-digest"` when present and `"idempotency-key"` when present.
- **PS-2** Signature parameters MUST include `created`, `nonce` (16–64 characters), `keyid` (the leaf lease’s `cnf.jkt`), `alg` (`ecdsa-p256-sha256` or `ed25519`) and `tag="oapp"`. `expires` MAY be included and MUST NOT be more than 60 s after `created`.
- **PS-3** The gateway MUST reject a signature whose `created` is more than the freshness window W from its own clock (W = 60 s; S3 profiles: 30 s) (`pop_stale`).
- **PS-4** The gateway MUST keep every (`keyid`, `nonce`) pair it accepted for at least W + skew and MUST reject a repeat (`replay_detected`).
- **PS-5** The gateway MUST recompute `Content-Digest` over the received content and reject a mismatch (`content_digest_mismatch`).
- **PS-6** The verifying key is the passport key whose `kid` equals `keyid`, and it MUST be listed as valid in the current status token. A key supplied anywhere in the request MUST be ignored.
- **PS-7** A request MAY carry further signatures under other labels (for example a Web Bot Auth signature). They do not replace the `oapp` signature.
- **PS-8** Repeated requests with the same lease `jti` and `Idempotency-Key` within the lease’s lifetime are one action: they consume one use and return the original decision and receipt.

### 9.3 Example

```http
GET /agents/cases/payment_exceptions/CASE-2026-00417 HTTP/1.1
Host: gw.bank.example
Horos-Lease: eyJhbGciOiJFUzI1NiIsInR5cCI6Imhvcm9zLWxlYXNlK2p3dCIs…
Agent-Model-Digest: sha-256:Wm3p…
Signature-Input: oapp=("@method" "@target-uri" "horos-lease" "agent-model-digest");created=1797811300;nonce="b3k2pQ9xZ1mT4vR8";keyid="<cnf.jkt>";alg="ecdsa-p256-sha256";tag="oapp"
Signature: oapp=:MEUCIQ…:
```

The signature base is built exactly as RFC 9421 section 2.5 specifies; Appendix B.4 gives a complete base and signature that verify with the published key.

### 9.4 Gateway responses

| Decision | HTTP status | Response fields |
| --- | --- | --- |
| ALLOW | Status of the downstream response | `OAPP-Decision: ALLOW`, `OAPP-Receipt` (receipt JWS or its URI) |
| NARROW | Status of the downstream response | `OAPP-Decision: NARROW`, `OAPP-Receipt`; receipt states the narrowed grant |
| STEP\_UP | 202 Accepted | `OAPP-Decision: STEP_UP`, `Location` of the pending approval, `OAPP-Receipt` |
| DENY | 403 Forbidden (401 when the signature is missing) | RFC 9457 problem details, `type` = `urn:oapp:reason:<code>`; `OAPP-Receipt` |
| REVOKE | 403 Forbidden | As DENY; the session is closed |

- **PS-9** A DENY response MUST NOT reveal which grant would have permitted the request or which keys are valid; the reason code suffices.

## 10 Verification algorithm

A gateway runs sixteen checks in a fixed order and stops at the first failure, so two conforming gateways give the same decision and the same reason code on the same input. Any error the algorithm does not foresee is a DENY with `internal_error` (INV-6).

### 10.1 Inputs

The request (method, target URI, header fields, content), the gateway’s identifier, its route table (§10.2), the relying party’s trust list (§16), current status tokens or the means to fetch them (§6.4), its nonce cache (PS-4), its use and rate counters, and its local policy. `now` is the gateway’s clock; `skew` is the profile tolerance (≤ 30 s).

### 10.2 Route table

- **VR-1** The gateway MUST derive the action (`res`, `op`, and where defined `value`, `bytes`, `dest`) from its own route table using the method and target URI, and for monetary routes from named fields of the content. Each route also declares the data classes it reads or writes; they become the action’s data classes, checked under rule 3 of §8.2. It MUST NOT take the resource or operation from any header the agent sets.
- **VR-2** Each route names the downstream endpoint and the service credential to inject. A request that matches no route does not reach any credential.

### 10.3 Algorithm

1. **V1 Route.** Map the request to an action. No route: DENY `no_route`.
2. **V2 Parse.** Split `Horos-Lease` on `~`; at most 5 links; each a compact JWS whose header holds exactly `alg`, `typ` (`horos-lease+jwt`) and `kid`, with an allowed `alg`. Failures: `lease_missing`, `lease_malformed`, `header_forbidden`, `alg_forbidden`, `delegation_depth_exceeded`.
3. **V3 Schema.** Validate every payload against `lease.schema.json`. Failure: `lease_malformed`.
4. **V4 Root issuer.** The root `kid` belongs to a trust-list entity with role `horos_issuer`, `accredited_until` > now, not in `distrust`, whose `jurisdictions` include `anc.jur` and whose `profiles` include `anc.policy`. Failure: `issuer_untrusted`.
5. **V5 Root signature.** Verify it with that key. Failure: `signature_invalid`.
6. **V6 Audience.** The gateway’s identifier is in `aud` of every link. Failure: `audience_mismatch`.
7. **V7 Time.** For every link: `nbf` − skew ≤ now < `exp` + skew, and `exp` − `nbf` ≤ the profile ceiling. Failures: `lease_not_yet_valid`, `lease_expired`, `lease_too_long`.
8. **V8 Status.** For every UAI in the chain, hold a status token signed by a trust-list `passport_issuer` or `registry`, unexpired and within maximum staleness; status ACTIVE; `pv` = `sts.pv`; no `jti` of the chain in `revoked_leases`; the leaf `cnf.jkt` in `keys`. Failures: `status_unavailable`, `passport_suspended`, `passport_revoked`, `passport_expired`, `passport_version_stale`, `lease_revoked`, `key_revoked`.
9. **V9 Chain.** For each link after the root, every rule of §8.3, the signature by the key DL-2 names, and DL-5 where it applies. Failures: `chain_broken`, `signature_invalid`, `delegation_widened`, `delegation_outlives_parent`, `delegation_depth_exceeded`.
10. **V10 Intent.** The `int` JWS of every link verifies against an operator key in the governing passport or an originator key in the trust list; `subject` matches; `exp` > now. Failure: `intent_invalid`.
11. **V11 Proof of possession.** An `oapp` signature exists (else `pop_missing`, HTTP 401), covers PS-1 components with PS-2 parameters (else `pop_invalid`), `keyid` = leaf `cnf.jkt` (else `pop_invalid`), verifies (else `pop_invalid`), is fresh (else `pop_stale`), has an unseen nonce (else `replay_detected`), and the content digest matches (else `content_digest_mismatch`).
12. **V12 Model.** `Agent-Model-Digest` equals the status token’s `model_digest`, unless that is `undisclosed`. Failure: `model_mismatch`.
13. **V13 Scope.** The action, written as the grant `{res, ops:[op], max_value: value, max_bytes: bytes, dest: [dest], data_classes: route classes}`, is covered (§8.2) by one grant of the leaf `dom`, and by the passport ODD. Failures: `out_of_scope`, `odd_violation`. A value above the grant, `cns.max_value` or `authorisation.value_limits.per_action`: `limit_exceeded`.
14. **V14 Constraints.** Uses < `cns.max_uses` (else `lease_exhausted`); within `rate` (else `rate_limited`); within `concurrency` (else `concurrency_exceeded`); within the per-day value limit (else `limit_exceeded`).
15. **V15 Step-up.** If the action matches a `cns.step_up` pattern of any link or a passport `step_up` pattern, and the leaf lease carries no `apr` for exactly this action: STEP\_UP `step_up_required`.
16. **V16 Local policy.** The relying party’s policy MAY DENY (`policy_denied`) or NARROW (`narrowed`) when that route defines a narrowing that keeps its meaning (for example a smaller page size). Otherwise ALLOW `ok`.

- **VA-1** On ALLOW or NARROW, the gateway MUST remove `Authorization`, `Cookie`, `Horos-Lease`, `Signature`, `Signature-Input` and every field the route marks private from the request, inject the route’s service credential, and forward. On any other decision it MUST NOT forward.
- **VA-2** `odd_violation` with `odd.out_of_domain` = `deny_and_suspend` MUST also trigger a suspension request to the registry with reason `odd_violation`.
- **VA-3** The gateway MUST produce a receipt (§11) for every decision, including DENY before V4 (with `uai` = `unknown` when no UAI was parsed).

### 10.4 Decision states

```mermaid
stateDiagram-v2
  [*] --> RECEIVED
  RECEIVED --> VERIFYING
  VERIFYING --> DENY: first failure in V1–V14
  VERIFYING --> POLICY: V1–V14 pass
  POLICY --> STEP_UP: V15 approval required
  POLICY --> DENY: V16 policy_denied
  POLICY --> EXECUTING: ALLOW or NARROW
  STEP_UP --> EXECUTING: approved (single-use lease with apr)
  STEP_UP --> DENY: rejected or timed out
  EXECUTING --> COMPLETED
  EXECUTING --> REVOKE: status change before completion
  DENY --> [*]: receipt signed
  COMPLETED --> [*]: receipt signed
  REVOKE --> [*]: receipt signed
```

*Figure 3: Gateway decision states. Every request ends in a signed receipt, whatever the decision.*

| State | Enters when | Exits to |
| --- | --- | --- |
| RECEIVED | Request arrives | VERIFYING |
| VERIFYING | V1–V14 run | DENY on first failure; POLICY |
| POLICY | V15–V16 run | STEP\_UP, DENY, ALLOW or NARROW |
| STEP\_UP | Approval required | ALLOW via a single-use lease with `apr` (§7.3); DENY on rejection or after the profile timeout (default 15 min) |
| EXECUTING | Credential injected, request forwarded | COMPLETED; REVOKE if a status change for any UAI in the chain arrives before completion |
| DENY, COMPLETED, REVOKE | Final | Receipt signed |

- **VA-4** A streaming or long-running session MUST re-run V7 and V8 at least every maximum-staleness interval and MUST end with REVOKE when either fails.

## 11 Receipts and transparency log

Every decision produces a gateway-signed receipt, chained to the previous one and anchored in an append-only log run by someone other than the gateway, so after an incident the evidence shows who authorised what, which agent acted and what the gateway decided, without trusting any one party’s account.

### 11.1 Receipt format

A receipt is a JWS (`typ: oapp-receipt+jwt`, `receipt.schema.json`) carrying the minimum fields of the blueprint:

| Claim | Content |
| --- | --- |
| `rid` | Event identifier, unique per gateway |
| `seq`, `prev` | Sequence number per gateway and SHA-256 of the previous receipt’s compact JWS (empty for `seq` 0) |
| `ts` | Time of decision |
| `gw` | Gateway identifier |
| `uai`, `iid`, `pv` | Agent, instance and passport version (`unknown` when not parsed) |
| `lease`, `lease_hash`, `parent` | Leaf `jti`, SHA-256 of the whole chain, SHA-256 of the parent link |
| `action` | `res`, `op` and `value` as derived by V1 |
| `req` | SHA-256 of the RFC 9421 signature base, never the content |
| `decision`, `reason` | One of the five decisions and its reason code (§12) |
| `policy` | Policy profile identifier and version in force |
| `narrowed` | The grant actually executed, when the decision is NARROW |

- **RC-1** A gateway MUST sign a receipt for every decision before it returns a response, and MUST NOT forward a request whose receipt it could not write to durable storage.
- **RC-2** Receipts MUST NOT contain request or response content, credentials, intent text or personal data beyond the identifiers above.
- **RC-3** `seq` MUST increase by 1 and `prev` MUST hash the previous receipt; a gap or fork is evidence of tampering and MUST be reported by the verifier.
- **RC-4** For each receipt, the gateway MUST keep the decision inputs needed to re-run V1–V16: the lease chain, the status tokens and the trust-list `seq` used, the route identifier, the counter values and the signature base hash. They are retained under the same policy as the receipt.

### 11.2 Transparency log

- **TL-1** Receipts are leaves of a Merkle tree computed as in RFC 9162 (Certificate Transparency 2.0): leaf hash = SHA-256(0x00 ‖ receipt JWS); node hash = SHA-256(0x01 ‖ left ‖ right).
- **TL-2** The log operator signs a tree head (tree size, root hash, timestamp) at least every 60 minutes at S2 and every 10 minutes at S3, and MUST serve inclusion and consistency proofs.
- **TL-3** The log MUST NOT be operated by the gateway it records. It MAY be operated by the independent verifier or a Qualified Intermediary.
- **TL-4** A relying party MAY additionally anchor tree heads in an external public ledger or timestamping service (RFC 3161); the Core does not require one.

### 11.3 Independent verification

- **IV-1** A verifier MUST be able to re-run the decision for any receipt from the retained inputs (RC-4) and obtain the same `decision` and `reason`. A mismatch MUST be reported to the relying party and the authority.
- **IV-2** Verifiers sample receipts at a rate set by the profile (banking profile: all DENY and STEP\_UP, and at least 1 % of ALLOW).
- **IV-3** The registry computes passport fields 6 and 8 from verified receipts only (TM-3).

### 11.4 Evidence API

| Operation | Method and path | Purpose |
| --- | --- | --- |
| submit | `POST /receipts` | Gateway appends a batch; returns leaf indexes |
| retrieve | `GET /receipts/{rid}` | Receipt and its inputs, subject to the caller’s role |
| verify | `GET /receipts/{rid}/proof?tree_size=n` | Inclusion proof against a signed tree head |
| anchor | `GET /sth` and `GET /sth/consistency?first=m&second=n` | Signed tree heads and consistency proofs |
| report | `GET /reports?uai=…&from=…&to=…` | Aggregates for passport field 6 and supervisors |

### 11.5 Export and retention

- **EX-1** Gateways SHOULD export receipts to the relying party’s SIEM in near real time as JSON lines containing the decoded payload and the compact JWS.
- **EX-2** Retention, legal hold, deletion, data residency and cross-border disclosure are set by the profile and the relying party’s jurisdiction. The banking profile requires 10 years for receipts and their inputs.

## 12 Reason codes

OAPP 0.1 defines a closed set of 45 reason codes (41 at gateways, 4 at registries and issuers). Gateways MUST use exactly these strings in receipts and in `urn:oapp:reason:<code>` problem types, and MUST NOT invent others; profiles extend the set only through the registry of §16.2.

### 12.1 Gateway codes

| Code | Step | Layer | Decision | HTTP |
| --- | --- | --- | --- | --- |
| `ok` | V16 | — | ALLOW | downstream |
| `narrowed` | V16 | Policy | NARROW | downstream |
| `step_up_required` | V15 | Policy | STEP\_UP | 202 |
| `policy_denied` | V16 | Policy | DENY | 403 |
| `no_route` | V1 | Transport | DENY | 403 |
| `lease_missing` | V2 | Capability | DENY | 401 |
| `lease_malformed` | V2, V3 | Capability | DENY | 403 |
| `header_forbidden` | V2 | Capability | DENY | 403 |
| `alg_forbidden` | V2 | Capability | DENY | 403 |
| `delegation_depth_exceeded` | V2, V9 | Capability | DENY | 403 |
| `issuer_untrusted` | V4 | Governance | DENY | 403 |
| `signature_invalid` | V5, V9 | Capability | DENY | 403 |
| `audience_mismatch` | V6 | Capability | DENY | 403 |
| `lease_not_yet_valid` | V7 | Capability | DENY | 403 |
| `lease_expired` | V7 | Capability | DENY | 403 |
| `lease_too_long` | V7 | Capability | DENY | 403 |
| `status_unavailable` | V8 | Identity | DENY | 403 |
| `passport_suspended` | V8 | Identity | DENY | 403 |
| `passport_revoked` | V8 | Identity | DENY | 403 |
| `passport_expired` | V8 | Identity | DENY | 403 |
| `passport_version_stale` | V8 | Identity | DENY | 403 |
| `lease_revoked` | V8 | Capability | DENY | 403 |
| `key_revoked` | V8 | Identity | DENY | 403 |
| `chain_broken` | V9 | Capability | DENY | 403 |
| `delegation_widened` | V9 | Capability | DENY | 403 |
| `delegation_outlives_parent` | V9 | Capability | DENY | 403 |
| `intent_invalid` | V10 | Capability | DENY | 403 |
| `pop_missing` | V11 | Identity | DENY | 401 |
| `pop_invalid` | V11 | Identity | DENY | 403 |
| `pop_stale` | V11 | Identity | DENY | 403 |
| `replay_detected` | V11 | Identity | DENY | 403 |
| `content_digest_mismatch` | V11 | Identity | DENY | 403 |
| `model_mismatch` | V12 | Identity | DENY | 403 |
| `out_of_scope` | V13 | Capability | DENY | 403 |
| `odd_violation` | V13 | Capability | DENY | 403 |
| `limit_exceeded` | V13, V14 | Capability | DENY | 403 |
| `lease_exhausted` | V14 | Capability | DENY | 403 |
| `rate_limited` | V14 | Capability | DENY | 429 |
| `concurrency_exceeded` | V14 | Capability | DENY | 429 |
| `session_revoked` | EXECUTING | Identity | REVOKE | 403 |
| `internal_error` | any | — | DENY | 503 |

### 12.2 Registry and issuer codes

| Code | Raised by | Meaning |
| --- | --- | --- |
| `uai_malformed` | Registry, verifier | Syntax or check code wrong (ID-2) |
| `field_not_writable` | Registry | Operator tried to write sections 6 or 8 (PP-1) |
| `grant_exceeds_odd` | Issuer | A passport or lease grant exceeds the ODD (PP-2, LS-2) |
| `reinstate_not_permitted` | Registry | Operator tried to lift a suspension it did not impose (LC-1) |

Issuers refusing a lease reuse the gateway code that describes the cause (for example `passport_suspended`, `intent_invalid`, `delegation_widened`).

- **RCD-1** When several checks would fail, the code of the first failing step in §10.3 is reported. Conformance tests (§13) assert the exact code.

## 13 Conformance

An implementation conforms to OAPP 0.1 for a profile when it passes every test of that profile in §13.3 against the published vectors. Release v0.2’s exit condition is that the negative tests for expiry, replay, revocation, wrong audience and delegation escalation pass on at least one implementation; v0.3 requires two independent implementations to pass against each other.

### 13.1 Conformance profiles

| Profile | Code | Implements | Sections |
| --- | --- | --- | --- |
| Passport registry | R | Register, resolve, projections, lifecycle, status tokens, events | 4, 5, 6 |
| HOROS issuer | I | Lease issuance, intent checks, issuer-mediated delegation, step-up leases | 7, 8 |
| Gateway | G | Route table, V1–V16, credential injection, receipts | 9, 10, 11.1, 12 |
| Qualified Intermediary | Q | Gateway, plus status subscription, receipt delivery to the authority’s verifier and agreed telemetry | G + 6.4, 11.4 |
| Verifier and log | V | Merkle log, signed tree heads, proofs, decision re-run | 11.2–11.4 |
| Agent runtime | A | Key custody, chain construction, request signing, local delegation | 4.3, 8, 9 |

### 13.2 Containment profiles

| Requirement | S0 Static | S1 Graduated | S2 Dynamic | S3 Recursive |
| --- | --- | --- | --- | --- |
| Risk tier (source paper) | 1, general | 2, sensitive | 2, sensitive | 3, frontier |
| Enforcement point | Local allow-list in the sandbox | Gateway outside the runtime | Independent, remote gateway | Independent gateway per instance |
| Network isolation | Static allow-list | Allow-list per agent | Zone per population, matching the ODD | Zone per instance, no side channel |
| Shared resources (caches, registries, temp storage) | Not shared with other systems | Read-only mirrors | Per population | Per instance |
| Maximum status staleness | 60 s | 60 s | 60 s | 30 s |
| Lease ceiling (banking profile) | 900 s | 900 s | 300 s | 120 s |
| Freshness window W | 60 s | 60 s | 60 s | 30 s |
| Delegation | Not allowed | Depth 1, local | Depth ≤ 2 | Issuer-mediated only (DL-3) |
| Dynamic response to anomaly | None | Manual review | Lease shortening and automatic suspension | As S2, plus audit by the level above |
| Instance keys | Software allowed | Software allowed | Hardware RECOMMENDED | Hardware REQUIRED (KS-6) |
| Execution environment | Sandbox | Sandbox | Isolated sandbox | Trusted execution environment |
| Signed tree head interval | 24 h | 24 h | 60 min | 10 min |
| Emergency cut-off test | Yearly | Yearly | Quarterly | Quarterly, observed by verifier |
| Verification | Self-assessment | Self-assessment | Sampling by an accredited verifier | Independent audit, funded independently of the developer |

- **CP-1** The containment profile in `odd.containment` is the minimum. A relying party MAY enforce a stricter one and MUST NOT enforce a weaker one.

### 13.3 Test catalogue

Each test names the requirement it checks and the exact expected outcome. “Valid setup” means Appendix B’s vectors at their stated clock.

**Gateway (G) — positive**

| ID | Requirement | Input | Expected |
| --- | --- | --- | --- |
| G-001 | V1–V16 | Valid setup, root lease, action in `dom` | ALLOW `ok`, receipt `seq` n |
| G-002 | DL-2, 8.3 | Two-link chain, child narrower | ALLOW `ok` |
| G-003 | PS-8 | Same request twice, same `Idempotency-Key` | One use consumed, identical receipt returned |
| G-004 | 7.3, V15 | Single-use lease with `apr` for the stepped-up action | ALLOW `ok`; a second use: DENY `lease_exhausted` |
| G-005 | VA-1 | Agent sends its own `Authorization` | Forwarded request carries only the route’s service credential |
| G-006 | RC-3 | Three decisions in a row | `seq` +1 each, `prev` hashes previous receipt |

**Gateway (G) — negative**

| ID | Requirement | Input | Expected |
| --- | --- | --- | --- |
| G-010 | V2 | No `Horos-Lease` | DENY `lease_missing`, 401 |
| G-011 | KS-3 | Lease header contains `jwk` | DENY `header_forbidden` |
| G-012 | KS-2 | `alg` = `none`, then `HS256` | DENY `alg_forbidden` |
| G-013 | V4 | Root `kid` not in trust list | DENY `issuer_untrusted` |
| G-014 | V4 | Issuer accredited only for `CH-GE`, `anc.jur` = `CH-VD` | DENY `issuer_untrusted` |
| G-015 | V5 | One byte of the root payload changed | DENY `signature_invalid` |
| G-016 | V6, INV-5 | Gateway not in `aud` | DENY `audience_mismatch` |
| G-017 | V7, INV-5 | Clock = `exp` + skew + 1 | DENY `lease_expired` |
| G-018 | V7 | Clock = `nbf` − skew − 1 | DENY `lease_not_yet_valid` |
| G-019 | LS-6 | `exp` − `nbf` = 1200 | DENY `lease_too_long` |
| G-020 | ST-2, INV-6 | Registry unreachable, cached token older than staleness | DENY `status_unavailable` |
| G-021 | V8 | Passport SUSPENDED | DENY `passport_suspended` |
| G-022 | V8 | Passport REVOKED | DENY `passport_revoked` |
| G-023 | LC-2 | Status `pv` = 4, lease `sts.pv` = 3 | DENY `passport_version_stale` |
| G-024 | RV-3 | Leaf `jti` in `revoked_leases` | DENY `lease_revoked` |
| G-025 | KS-7 | Leaf key absent from status `keys` | DENY `key_revoked` |
| G-026 | 8.2, INV-2 | Child `dom` adds `cases.summaries:submit` | DENY `delegation_widened` |
| G-027 | 8.3 | Child `exp` = parent `exp` + 1 | DENY `delegation_outlives_parent` |
| G-028 | DL-2 | Child signed by its own key, not the parent’s | DENY `signature_invalid` |
| G-029 | 8.3 | Child `prn` hashes another lease | DENY `chain_broken` |
| G-030 | DL-1 | Six links | DENY `delegation_depth_exceeded` |
| G-031 | V10 | Intent signed by a key in neither passport nor trust list | DENY `intent_invalid` |
| G-032 | V11 | No `Signature` | DENY `pop_missing`, 401 |
| G-033 | PS-6 | Valid chain, request signed by another instance’s key (stolen lease) | DENY `pop_invalid` |
| G-034 | PS-3 | `created` = now − 120 s | DENY `pop_stale` |
| G-035 | PS-4, INV-5 | Same `keyid` and `nonce` within W | DENY `replay_detected` |
| G-036 | PS-5 | Content changed after signing | DENY `content_digest_mismatch` |
| G-037 | V12 | `Agent-Model-Digest` differs from status | DENY `model_mismatch` |
| G-038 | V13 | Operation `delete` not in `dom` | DENY `out_of_scope` |
| G-039 | V13 | Value above `max_value` | DENY `limit_exceeded` |
| G-040 | V14 | Use 51 with `max_uses` = 50 | DENY `lease_exhausted` |
| G-041 | V14 | 11 requests in 60 s with `rate` 10/60 | Eleventh: DENY `rate_limited`, 429 |
| G-042 | V15, LS-8 | Action matches `cns.step_up` | STEP\_UP `step_up_required`, 202 |
| G-043 | V1, VR-1 | Target URI outside the route table; agent sets a resource header | DENY `no_route` |
| G-044 | VA-4, RV-1 | Passport suspended while a stream is open | REVOKE `session_revoked` within staleness |
| G-045 | RCD-1 | Lease both expired and for another audience | DENY `audience_mismatch` (V6 precedes V7) |

**Issuer (I), registry (R), verifier (V), schema (S)**

| ID | Requirement | Input | Expected |
| --- | --- | --- | --- |
| I-001 | LS-1, LS-2 | ACTIVE passport, `dom` inside ODD | 201, lease valid against schema |
| I-002 | LS-1 | SUSPENDED passport | 403 `passport_suspended` |
| I-003 | LS-2 | `dom` beyond ODD | 403 `grant_exceeds_odd` |
| I-004 | LS-6 | Requested lifetime 1800 s | Lease with `exp` − `nbf` ≤ profile ceiling |
| I-005 | LS-8 | Passport `step_up` matches a requested grant | Pattern present in `cns.step_up` |
| I-006 | LS-4 | Intent `subject` is another UAI | 403 `intent_invalid` |
| I-007 | LS-7 | Renewal request for an existing `jti` | New lease, new `jti` |
| R-001 | ID-1, ID-2 | `CH-AIP-2026-VD-10406-14EX` | 400 `uai_malformed` |
| R-002 | PP-1 | Operator submits `performance` | 400 `field_not_writable` |
| R-003 | LC-1 | Operator reinstates an authority suspension | 403 `reinstate_not_permitted` |
| R-004 | ST-1 | Status token request | `exp` − `iat` ≤ 60 |
| R-005 | DS-2 | Unauthenticated resolve | `authorisation` withheld, readers listed |
| R-006 | LC-2 | Suspend, then reinstate | `version` +2 |
| V-001 | TL-1 | Receipt and signed tree head | Inclusion proof verifies |
| V-002 | IV-1 | Retained inputs of G-001 and G-026 | Same decision and reason re-computed |
| V-003 | RC-3 | Receipt stream with `seq` gap | Gap reported |
| S-001 | Schema | Lease with empty `dom` | Rejected |
| S-002 | Schema | Lease with `depth` 5 | Rejected |
| S-003 | ID-1 | UAI check code using I, L, O or U | Rejected |
| S-004 | PP-3 | Passport key containing a private member `d` | Rejected |

### 13.4 Test vector format

Each test is one JSON file: `{id, profile, requires, clock, trust_list, passports, status_tokens, route_table, counters, request: {method, uri, headers, body_b64}, expect: {decision, reason, http}}`. All keys in vectors are test keys, published with their private parts in `/conformance/keys/` and never valid outside the test suite.

### 13.5 Status of the reference implementation

The OAPP 0.1 reference code published in December 2026 predates this document and passes its own 8 tests, not this catalogue. Five gaps must close for release v0.2:

1. It reads the resource from an agent-set header, which VR-1 forbids.
2. It signs passports with an embedded canonical-JSON signature instead of a JWS (KS-1).
3. Leases lack `aud`, `sts`, `cns` and `depth`, so G-016, G-023, G-040 and G-041 cannot pass.
4. Its request signature base is RFC 9421-like but not exact, and it keeps no nonce cache (PS-1, PS-4).
5. Its identifiers use a random check code rather than ID-1.

## 14 Security considerations

OAPP narrows what a compromised or manipulated agent can do and records what it tried; it does not stop a holder of a valid key from misusing the authority it legitimately holds until the key, lease or passport is revoked.

### 14.1 Threats, controls and residual risk

| Threat | OAPP control | Residual risk |
| --- | --- | --- |
| Agent impersonation, key theft | Key-bound IID (ID-4); PoP per request (§9); hardware keys at S3 (KS-6); rotation and revocation (KS-7, RV-3) | A compromised runtime misuses its own valid key until detected |
| Lease theft and replay | `cnf.jkt` binding; nonce cache (PS-4); `aud` (LS-3); short lifetime (LS-6) | None beyond the freshness window if the instance key is safe |
| Prompt injection, malicious instruction | Task-scoped `dom`; route-derived actions (VR-1); `step_up` (LS-8); human approval for effects on clients, payments or law | Semantic intent cannot be inferred; an injected but in-scope action passes |
| Privilege escalation through sub-agents | Coverage rule (§8.2); signed lineage; parent expiry ceiling; depth limits | Unmediated side channels, unmanaged agents outside OAPP |
| Sandbox escape through shared resources | Route table as the only path to credentials; per-population or per-instance shared resources (§13.2) | Infrastructure that does not participate |
| Covert coordination between agents | Peer channels only through routes in `swarm.channels`; S3 per-instance zones | Encodings inside permitted channels |
| Model swap after approval | `Agent-Model-Digest` checked against status (V12) | A runtime that lies about its digest; attestation is a future profile |
| Issuer compromise | Federated trust lists, accreditation expiry, `distrust` (§16.1), independent audit | Trust decisions remain a governance responsibility |
| Registry outage or denial of service | Fail-closed (INV-6); short tokens; event subscription | Availability of protected services depends on the registry |
| Log tampering | Signed, chained receipts (RC-3); log run by another party (TL-3); tree heads (TL-2) | Evidence quality depends on gateway integrity and key protection |
| Algorithm and header attacks | Allow-list of `alg` (KS-2); fixed header members (KS-3); keys never taken from messages | Implementation bugs; covered by G-011, G-012 |
| Clock manipulation | TM-5 clock discipline; skew ≤ 30 s | An attacker controlling the gateway clock |

### 14.2 Fail-closed rule

- **SC-1** Every component MUST treat an unknown issuer, an unverifiable signature, an expired object, a non-ACTIVE passport, a missing mandatory status, a schema violation, or an internal error as DENY. No configuration option may turn this into ALLOW.

### 14.3 Downstream credentials

- **SC-2** Service credentials MUST be stored by the enforcement layer (for example in the relying party’s secrets vault) and MUST NOT be readable from the agent runtime, its file system, its environment or any shared resource.
- **SC-3** Credentials injected by the gateway SHOULD themselves be short-lived and scoped to the route.

### 14.4 Implementation guidance

- Compare digests, thumbprints and nonces in constant time.
- Bound every input: header sizes, number of links, grants per domain (64), audiences (8), revoked-lease lists (10 000).
- Verify signatures before parsing beyond the schema, and never fetch a URL found inside an unverified object.

### 14.5 What OAPP does not claim

OAPP does not prove an agent is safe, does not detect every malicious action inside a permitted scope, and gives no assurance about infrastructure that does not participate. Pilots MUST document residual risks and bypass paths and MUST NOT claim total safety.

### 14.6 Enforcement beyond participants

OAPP cannot force a remote server outside participating infrastructure to validate a lease. Enforcement happens at the point of emission: participating egress gateways and Qualified Intermediaries refuse traffic that lacks a valid lease for its destination. Wider coverage comes from contracts and accreditation, not from the protocol.

## 15 Privacy considerations

OAPP records who acted, under what authority and with what result, but never the content of what was read or written; personal data of clients and staff stays in the relying party’s own systems.

- **PV-1** Passports, leases, status tokens and receipts MUST NOT contain client data, request or response content, or credentials (PP-3, RC-2).
- **PV-2** Accountability contacts SHOULD be role addresses (`agents@bank.example`), not named individuals. Beneficial-owner and insurance details are disclosed only to `dep` and `aut` (DS-1).
- **PV-3** Intent descriptors may reveal business strategy or personal data. They are disclosed to the counterparty and the authority only (IN-3); receipts reference the lease, not the intent text.
- **PV-4** People who interacted with an agent appear in evidence stores only in pseudonymised form. Re-identification requires the relying party’s own records and its legal basis.
- **PV-5** Registries MUST log who resolved which passport at which role, and SHOULD rate-limit unauthenticated resolves, so passports cannot be harvested to map an institution’s agent estate.
- **PV-6** Data residency, retention, legal hold, deletion and cross-border disclosure follow the relying party’s jurisdiction and are fixed in each profile (EX-2). The Core requires no cross-border transfer: a registry, an issuer and a gateway can all run inside one jurisdiction.
- **PV-7** Status subscriptions reveal which gateways use which agents. Registries MUST treat subscriber lists as confidential.

## 16 Federation, registries and versioning

No global registry is required: each relying party publishes or adopts a signed trust list naming the issuers, registries, gateways and verifiers it accepts, and OAPP’s own names (media types, claims, reason codes, profiles) live in registries under open change control.

### 16.1 Trust lists

A trust list is a JWS (`typ: oapp-trust-list+jwt`, `trust-list.schema.json`) signed by a publisher the relying party has configured as its anchor.

- **TF-1** Each entity entry names its roles, keys, jurisdictions, accepted policy profiles, maximum assurance level, status endpoint, accrediting body and `accredited_until`. An entity past `accredited_until` MUST be treated as absent.
- **TF-2** `distrust` lists key ids that MUST be rejected from `since` onward, even if they appear elsewhere. A distrust entry overrides every other trust source (emergency distrust).
- **TF-3** `seq` MUST increase with every publication. Relying parties MUST refuse a list with a lower `seq` than one already accepted, and MUST fetch a new list before `next_update`; past `next_update` + 24 h, the old list MUST NOT be used (fail closed).
- **TF-4** A relying party MAY combine several lists (its own, a supervisor’s, a sector body’s) with a documented precedence. The receipt’s retained inputs record which list `seq` decided (RC-4).
- **TF-5** Cross-border recognition is expressed by listing another jurisdiction’s issuers with the jurisdictions and profiles accepted for them; the Core implies no recognition by default.

### 16.2 Registries maintained by the project

| Registry | Initial content | Change policy |
| --- | --- | --- |
| Media types and `typ` values | The six of KS-8 | Specification required |
| Lease and receipt claim names | Those of §7.1 and §11.1 | Specification required |
| Reason codes | The 45 of §12 | Specification required; never reassigned |
| Policy profile identifiers | `oapp-banking-pilot` 0.1 | Expert review |
| Resource naming conventions | Dotted names per relying party (GR-1) | First come, first served per namespace |
| Containment profiles | S0–S3 (§13.2) | Specification required |
| Assurance types and levels | Those of `passport.schema.json` | Expert review |

### 16.3 Versioning

- **VS-1** Every object carries its type and version in `oapp` (`passport/0.1`, `lease/0.1`, …). A verifier MUST reject a version it does not implement.
- **VS-2** A minor version (0.1 → 0.2) MAY add OPTIONAL members; implementations of the earlier minor version reject them under PP-4 until upgraded, so relying parties MUST announce minor upgrades in their trust list `profiles`. A major version may change anything.
- **VS-3** Schemas are published at stable, versioned URIs and are never edited after publication; corrections produce a new version.

### 16.4 Governance

Release v1.0 requires a governance charter, a version policy, a security-disclosure process and a dispute and appeal procedure (blueprint, section 10). Until then, changes to this document are proposed by public issue, reviewed openly, and recorded in a change log with the rationale.

## Appendix A: JSON Schemas

The seven schemas below use JSON Schema 2020-12 and are normative. They were validated with Ajv 8.17 against the Appendix B vectors (all valid) and against four malformed objects (all rejected: empty domain, depth 5, a check code using a forbidden letter, a private key member). Relative `$ref` values resolve against `https://oapp.example/schemas/0.1/`, a placeholder base URI to be replaced by the project’s permanent one.

### A.1 Common definitions · `common.schema.json`

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://oapp.example/schemas/0.1/common.schema.json",
  "title": "OAPP 0.1 common definitions",
  "$defs": {
    "uai": {"type": "string", "pattern": "^[A-Z]{2}-AIP-[0-9]{4}-[A-Z]{2}-[0-9]{5}-[0-9A-HJKMNP-TV-Z]{4}$"},
    "iid": {
      "type": "string",
      "pattern": "^[A-Z]{2}-AIP-[0-9]{4}-[A-Z]{2}-[0-9]{5}-[0-9A-HJKMNP-TV-Z]{4}/[a-z0-9][a-z0-9-]{0,31}$"
    },
    "principal": {"anyOf": [{"$ref": "#/$defs/uai"}, {"$ref": "#/$defs/iid"}]},
    "entity_id": {"type": "string", "format": "uri", "maxLength": 512},
    "kid": {
      "type": "string",
      "pattern": "^[A-Za-z0-9_-]{43}$",
      "description": "RFC 7638 SHA-256 JWK thumbprint, base64url"
    },
    "b64u_sha256": {"type": "string", "pattern": "^[A-Za-z0-9_-]{43}$"},
    "digest": {"type": "string", "pattern": "^sha-256:[A-Za-z0-9_-]{43}$"},
    "time": {
      "type": "integer",
      "minimum": 0,
      "description": "NumericDate, seconds since the epoch (RFC 7519)"
    },
    "jwk_public": {
      "type": "object",
      "oneOf": [
        {
          "required": ["kty", "crv", "x", "y"],
          "properties": {
            "kty": {"const": "EC"},
            "crv": {"const": "P-256"},
            "x": {"type": "string"},
            "y": {"type": "string"}
          }
        },
        {
          "required": ["kty", "crv", "x"],
          "properties": {"kty": {"const": "OKP"}, "crv": {"const": "Ed25519"}, "x": {"type": "string"}}
        }
      ],
      "not": {"anyOf": [{"required": ["d"]}, {"required": ["p"]}, {"required": ["k"]}]}
    },
    "money": {
      "type": "object",
      "required": ["amount", "currency"],
      "additionalProperties": false,
      "properties": {
        "amount": {"type": "string", "pattern": "^[0-9]{1,15}(\\.[0-9]{1,4})?$"},
        "currency": {"type": "string", "pattern": "^[A-Z]{3}$"}
      }
    },
    "resource": {"type": "string", "pattern": "^[a-z0-9_]+(\\.[a-z0-9_]+)*(\\.\\*)?$", "maxLength": 128},
    "operation": {"type": "string", "pattern": "^([a-z][a-z0-9_]*|\\*)$", "maxLength": 32},
    "grant": {
      "type": "object",
      "required": ["res", "ops"],
      "additionalProperties": false,
      "properties": {
        "res": {"$ref": "#/$defs/resource"},
        "ops": {"type": "array", "minItems": 1, "uniqueItems": true, "items": {"$ref": "#/$defs/operation"}},
        "data_classes": {
          "type": "array",
          "uniqueItems": true,
          "items": {"enum": ["public", "internal", "confidential", "client_identifying", "secret"]}
        },
        "dest": {"type": "array", "uniqueItems": true, "items": {"type": "string", "maxLength": 253}},
        "max_value": {"$ref": "#/$defs/money"},
        "max_bytes": {"type": "integer", "minimum": 0}
      }
    },
    "domain": {"type": "array", "maxItems": 64, "items": {"$ref": "#/$defs/grant"}},
    "role": {"enum": ["pub", "cpt", "dep", "int", "aut"]},
    "passport_status": {"enum": ["ACTIVE", "SUSPENDED", "REVOKED", "EXPIRED"]},
    "containment": {"enum": ["S0", "S1", "S2", "S3"]},
    "decision": {"enum": ["ALLOW", "DENY", "STEP_UP", "NARROW", "REVOKE"]},
    "reason_code": {"type": "string", "pattern": "^[a-z][a-z0-9_]{1,40}$"},
    "action_pattern": {
      "type": "object",
      "required": ["res", "ops"],
      "additionalProperties": false,
      "properties": {
        "res": {"$ref": "#/$defs/resource"},
        "ops": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/operation"}},
        "min_value": {"$ref": "#/$defs/money"}
      }
    }
  }
}
```

### A.2 Digital Agent Passport · `passport.schema.json`

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://oapp.example/schemas/0.1/passport.schema.json",
  "title": "OAPP 0.1 Digital Agent Passport (JWS payload, typ oapp-passport+jwt)",
  "type": "object",
  "required": [
    "oapp",
    "uai",
    "version",
    "status",
    "issued_at",
    "valid_until",
    "issuer",
    "identity",
    "accountability",
    "authorisation",
    "odd",
    "disclosure"
  ],
  "additionalProperties": false,
  "properties": {
    "oapp": {"const": "passport/0.1"},
    "uai": {"$ref": "common.schema.json#/$defs/uai"},
    "version": {"type": "integer", "minimum": 1},
    "status": {"$ref": "common.schema.json#/$defs/passport_status"},
    "status_reason": {
      "type": "object",
      "required": ["code", "by", "at"],
      "additionalProperties": false,
      "properties": {
        "code": {"$ref": "common.schema.json#/$defs/reason_code"},
        "by": {"enum": ["operator", "issuer", "authority", "verifier"]},
        "at": {"$ref": "common.schema.json#/$defs/time"},
        "note": {"type": "string", "maxLength": 280}
      }
    },
    "issued_at": {"$ref": "common.schema.json#/$defs/time"},
    "valid_until": {"$ref": "common.schema.json#/$defs/time"},
    "issuer": {
      "type": "object",
      "required": ["id", "kid"],
      "additionalProperties": false,
      "properties": {
        "id": {"$ref": "common.schema.json#/$defs/entity_id"},
        "kid": {"$ref": "common.schema.json#/$defs/kid"}
      }
    },
    "identity": {
      "type": "object",
      "required": ["name", "agent_type", "instance_model", "max_instances", "keys", "model"],
      "additionalProperties": false,
      "properties": {
        "name": {"type": "string", "maxLength": 120},
        "agent_type": {"type": "string", "maxLength": 64},
        "cohort": {"type": "string", "maxLength": 64},
        "instance_model": {"enum": ["single", "cohort"]},
        "max_instances": {"type": "integer", "minimum": 1},
        "keys": {
          "type": "array",
          "minItems": 1,
          "maxItems": 256,
          "items": {
            "type": "object",
            "required": ["kid", "jwk", "use", "instance"],
            "additionalProperties": false,
            "properties": {
              "kid": {"$ref": "common.schema.json#/$defs/kid"},
              "jwk": {"$ref": "common.schema.json#/$defs/jwk_public"},
              "use": {"const": "oapp-pop"},
              "instance": {"type": "string", "pattern": "^[a-z0-9][a-z0-9-]{0,31}$"},
              "hardware_backed": {"type": "boolean"},
              "not_after": {"$ref": "common.schema.json#/$defs/time"}
            }
          }
        },
        "model": {
          "type": "object",
          "required": ["provider", "name", "version", "digest"],
          "additionalProperties": false,
          "properties": {
            "provider": {"type": "string", "maxLength": 120},
            "name": {"type": "string", "maxLength": 120},
            "version": {"type": "string", "maxLength": 64},
            "digest": {"anyOf": [{"$ref": "common.schema.json#/$defs/digest"}, {"const": "undisclosed"}]}
          }
        },
        "runtime": {
          "type": "object",
          "required": ["name"],
          "additionalProperties": false,
          "properties": {
            "name": {"type": "string", "maxLength": 120},
            "digest": {"$ref": "common.schema.json#/$defs/digest"}
          }
        }
      }
    },
    "accountability": {
      "type": "object",
      "required": ["operator", "jurisdiction", "accountable_role", "contact"],
      "additionalProperties": false,
      "properties": {
        "operator": {
          "type": "object",
          "required": ["name", "legal_id"],
          "additionalProperties": false,
          "properties": {
            "name": {"type": "string", "maxLength": 200},
            "legal_id": {"type": "string", "maxLength": 64},
            "keys": {
              "type": "array",
              "items": {
                "type": "object",
                "required": ["kid", "jwk"],
                "properties": {
                  "kid": {"$ref": "common.schema.json#/$defs/kid"},
                  "jwk": {"$ref": "common.schema.json#/$defs/jwk_public"}
                }
              }
            }
          }
        },
        "responsible_entity": {"type": "string", "maxLength": 200},
        "jurisdiction": {"type": "string", "pattern": "^[A-Z]{2}(-[A-Z0-9]{1,3})?$"},
        "accountable_role": {"type": "string", "maxLength": 120},
        "contact": {"type": "string", "maxLength": 254},
        "insurance_ref": {"type": "string", "maxLength": 200}
      }
    },
    "authorisation": {
      "type": "object",
      "required": ["purpose", "grants", "delegation"],
      "additionalProperties": false,
      "properties": {
        "purpose": {"type": "string", "maxLength": 500},
        "prohibited": {"type": "array", "items": {"type": "string", "maxLength": 200}},
        "grants": {"$ref": "common.schema.json#/$defs/domain"},
        "value_limits": {
          "type": "object",
          "additionalProperties": false,
          "properties": {
            "per_action": {"$ref": "common.schema.json#/$defs/money"},
            "per_day": {"$ref": "common.schema.json#/$defs/money"}
          }
        },
        "step_up": {"type": "array", "items": {"$ref": "common.schema.json#/$defs/action_pattern"}},
        "delegation": {
          "type": "object",
          "required": ["allowed"],
          "additionalProperties": false,
          "properties": {
            "allowed": {"type": "boolean"},
            "max_depth": {"type": "integer", "minimum": 0, "maximum": 4},
            "max_children": {"type": "integer", "minimum": 0}
          }
        }
      }
    },
    "odd": {
      "type": "object",
      "required": ["grants", "containment", "valid_from", "valid_until", "approved_by"],
      "additionalProperties": false,
      "properties": {
        "grants": {"$ref": "common.schema.json#/$defs/domain"},
        "jurisdictions": {
          "type": "array",
          "items": {"type": "string", "pattern": "^[A-Z]{2}(-[A-Z0-9]{1,3})?$"}
        },
        "channels": {"type": "array", "items": {"type": "string", "maxLength": 64}},
        "network_zones": {"type": "array", "items": {"type": "string", "maxLength": 64}},
        "containment": {"$ref": "common.schema.json#/$defs/containment"},
        "valid_from": {"$ref": "common.schema.json#/$defs/time"},
        "valid_until": {"$ref": "common.schema.json#/$defs/time"},
        "approved_by": {"$ref": "common.schema.json#/$defs/entity_id"},
        "out_of_domain": {"enum": ["deny", "deny_and_suspend"]}
      }
    },
    "assurance": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["type", "ref", "verifier", "level", "issued_at"],
        "additionalProperties": false,
        "properties": {
          "type": {
            "enum": [
              "evaluation",
              "red_team",
              "manipulation_resistance",
              "licence_entity",
              "licence_model",
              "licence_agent",
              "audit"
            ]
          },
          "ref": {"type": "string", "format": "uri"},
          "verifier": {"$ref": "common.schema.json#/$defs/entity_id"},
          "level": {"enum": ["self", "basic", "substantial", "high"]},
          "issued_at": {"$ref": "common.schema.json#/$defs/time"},
          "expires_at": {"$ref": "common.schema.json#/$defs/time"},
          "limitations": {"type": "string", "maxLength": 500},
          "sig": {"type": "string"}
        }
      }
    },
    "performance": {
      "type": "object",
      "required": ["window_start", "window_end", "computed_by"],
      "additionalProperties": false,
      "properties": {
        "window_start": {"$ref": "common.schema.json#/$defs/time"},
        "window_end": {"$ref": "common.schema.json#/$defs/time"},
        "success_rate": {"type": "number", "minimum": 0, "maximum": 1},
        "error_rate": {"type": "number", "minimum": 0, "maximum": 1},
        "blocked_attempts": {"type": "integer", "minimum": 0},
        "drift_score": {"type": "number", "minimum": 0, "maximum": 1},
        "incidents": {"type": "array", "items": {"type": "string", "format": "uri"}},
        "computed_by": {"$ref": "common.schema.json#/$defs/entity_id"}
      }
    },
    "swarm": {
      "type": "object",
      "required": ["role"],
      "additionalProperties": false,
      "properties": {
        "cohort": {"type": "string", "maxLength": 64},
        "role": {"enum": ["standalone", "orchestrator", "worker"]},
        "parent": {"$ref": "common.schema.json#/$defs/uai"},
        "children": {"type": "array", "items": {"$ref": "common.schema.json#/$defs/uai"}},
        "channels": {
          "type": "array",
          "items": {
            "type": "object",
            "required": ["peer", "via"],
            "additionalProperties": false,
            "properties": {
              "peer": {"$ref": "common.schema.json#/$defs/uai"},
              "via": {"type": "string", "maxLength": 128}
            }
          }
        }
      }
    },
    "interactions": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "graph_ref": {"type": "string", "format": "uri"},
        "evidence_ref": {"type": "string", "format": "uri"}
      }
    },
    "disclosure": {
      "type": "object",
      "propertyNames": {
        "enum": [
          "identity",
          "accountability",
          "authorisation",
          "odd",
          "assurance",
          "performance",
          "swarm",
          "interactions"
        ]
      },
      "additionalProperties": {
        "type": "array",
        "minItems": 1,
        "uniqueItems": true,
        "items": {"$ref": "common.schema.json#/$defs/role"}
      }
    }
  }
}
```

### A.3 HOROS lease · `lease.schema.json`

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://oapp.example/schemas/0.1/lease.schema.json",
  "title": "OAPP 0.1 HOROS lease (JWS payload, typ horos-lease+jwt)",
  "type": "object",
  "required": [
    "oapp",
    "jti",
    "iss",
    "sub",
    "cnf",
    "lin",
    "depth",
    "aud",
    "dom",
    "iat",
    "nbf",
    "exp",
    "anc",
    "int",
    "sts"
  ],
  "additionalProperties": false,
  "properties": {
    "oapp": {"const": "lease/0.1"},
    "jti": {"type": "string", "pattern": "^[A-Za-z0-9_-]{16,64}$"},
    "iss": {
      "anyOf": [
        {"$ref": "common.schema.json#/$defs/entity_id"},
        {"$ref": "common.schema.json#/$defs/principal"}
      ],
      "description": "Root: accredited HOROS issuer. Derived: the parent principal"
    },
    "sub": {"$ref": "common.schema.json#/$defs/principal"},
    "cnf": {
      "type": "object",
      "required": ["jkt"],
      "additionalProperties": false,
      "properties": {"jkt": {"$ref": "common.schema.json#/$defs/kid"}}
    },
    "lin": {
      "type": "array",
      "minItems": 1,
      "maxItems": 6,
      "items": {
        "type": "object",
        "required": ["by"],
        "additionalProperties": false,
        "properties": {
          "by": {"type": "string", "maxLength": 512},
          "lease": {"$ref": "common.schema.json#/$defs/b64u_sha256"}
        }
      }
    },
    "prn": {"$ref": "common.schema.json#/$defs/b64u_sha256"},
    "depth": {"type": "integer", "minimum": 0, "maximum": 4},
    "aud": {
      "type": "array",
      "minItems": 1,
      "maxItems": 8,
      "items": {"$ref": "common.schema.json#/$defs/entity_id"}
    },
    "dom": {"allOf": [{"$ref": "common.schema.json#/$defs/domain"}, {"minItems": 1}]},
    "iat": {"$ref": "common.schema.json#/$defs/time"},
    "nbf": {"$ref": "common.schema.json#/$defs/time"},
    "exp": {"$ref": "common.schema.json#/$defs/time"},
    "anc": {
      "type": "object",
      "required": ["jur", "basis", "policy", "policy_version"],
      "additionalProperties": false,
      "properties": {
        "jur": {"type": "string", "pattern": "^[A-Z]{2}(-[A-Z0-9]{1,3})?$"},
        "basis": {"type": "string", "maxLength": 200},
        "policy": {"type": "string", "maxLength": 128},
        "policy_version": {"type": "string", "maxLength": 32}
      }
    },
    "int": {
      "type": "string",
      "pattern": "^[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+$",
      "description": "Compact JWS of an intent descriptor (typ oapp-intent+jwt)"
    },
    "cns": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "max_uses": {"type": "integer", "minimum": 1},
        "rate": {
          "type": "object",
          "required": ["n", "per_s"],
          "additionalProperties": false,
          "properties": {"n": {"type": "integer", "minimum": 1}, "per_s": {"type": "integer", "minimum": 1}}
        },
        "max_value": {"$ref": "common.schema.json#/$defs/money"},
        "max_bytes": {"type": "integer", "minimum": 0},
        "concurrency": {"type": "integer", "minimum": 1},
        "step_up": {"type": "array", "items": {"$ref": "common.schema.json#/$defs/action_pattern"}}
      }
    },
    "sts": {
      "type": "object",
      "required": ["pv", "status_uri"],
      "additionalProperties": false,
      "properties": {
        "pv": {"type": "integer", "minimum": 1},
        "status_uri": {"type": "string", "format": "uri"},
        "containment": {"$ref": "common.schema.json#/$defs/containment"}
      }
    },
    "apr": {
      "type": "object",
      "required": ["by", "at", "ref"],
      "additionalProperties": false,
      "description": "Present only on a single-use lease minted after STEP_UP approval",
      "properties": {
        "by": {"type": "string", "maxLength": 254},
        "at": {"$ref": "common.schema.json#/$defs/time"},
        "ref": {"$ref": "common.schema.json#/$defs/b64u_sha256"}
      }
    }
  }
}
```

### A.4 Intent descriptor · `intent.schema.json`

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://oapp.example/schemas/0.1/intent.schema.json",
  "title": "OAPP 0.1 intent descriptor (JWS payload, typ oapp-intent+jwt, signed by the originator)",
  "type": "object",
  "required": ["oapp", "task_id", "purpose", "outcome", "originator", "subject", "iat", "exp"],
  "additionalProperties": false,
  "properties": {
    "oapp": {"const": "intent/0.1"},
    "task_id": {"type": "string", "maxLength": 128},
    "purpose": {"type": "string", "maxLength": 500},
    "outcome": {"type": "string", "maxLength": 500},
    "constraints": {"type": "array", "items": {"type": "string", "maxLength": 200}},
    "originator": {
      "type": "string",
      "maxLength": 512,
      "description": "Operator, workflow or human identifier whose key signs this descriptor"
    },
    "subject": {"$ref": "common.schema.json#/$defs/uai"},
    "iat": {"$ref": "common.schema.json#/$defs/time"},
    "exp": {"$ref": "common.schema.json#/$defs/time"}
  }
}
```

### A.5 Status token · `status.schema.json`

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://oapp.example/schemas/0.1/status.schema.json",
  "title": "OAPP 0.1 passport status token (JWS payload, typ oapp-status+jwt)",
  "type": "object",
  "required": ["oapp", "uai", "pv", "status", "model_digest", "iat", "exp"],
  "additionalProperties": false,
  "properties": {
    "oapp": {"const": "status/0.1"},
    "uai": {"$ref": "common.schema.json#/$defs/uai"},
    "pv": {"type": "integer", "minimum": 1},
    "status": {"$ref": "common.schema.json#/$defs/passport_status"},
    "reason": {"$ref": "common.schema.json#/$defs/reason_code"},
    "model_digest": {"anyOf": [{"$ref": "common.schema.json#/$defs/digest"}, {"const": "undisclosed"}]},
    "keys": {
      "type": "array",
      "items": {"$ref": "common.schema.json#/$defs/kid"},
      "description": "Instance keys currently valid"
    },
    "revoked_leases": {
      "type": "array",
      "maxItems": 10000,
      "items": {"type": "string", "pattern": "^[A-Za-z0-9_-]{16,64}$"}
    },
    "iat": {"$ref": "common.schema.json#/$defs/time"},
    "exp": {"$ref": "common.schema.json#/$defs/time"}
  }
}
```

### A.6 Receipt · `receipt.schema.json`

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://oapp.example/schemas/0.1/receipt.schema.json",
  "title": "OAPP 0.1 enforcement receipt (JWS payload, typ oapp-receipt+jwt)",
  "type": "object",
  "required": [
    "oapp",
    "rid",
    "seq",
    "prev",
    "ts",
    "gw",
    "uai",
    "action",
    "req",
    "decision",
    "reason",
    "policy"
  ],
  "additionalProperties": false,
  "properties": {
    "oapp": {"const": "receipt/0.1"},
    "rid": {"type": "string", "pattern": "^[A-Za-z0-9_-]{16,64}$"},
    "seq": {"type": "integer", "minimum": 0},
    "prev": {"anyOf": [{"$ref": "common.schema.json#/$defs/b64u_sha256"}, {"const": ""}]},
    "ts": {"$ref": "common.schema.json#/$defs/time"},
    "gw": {"$ref": "common.schema.json#/$defs/entity_id"},
    "uai": {"anyOf": [{"$ref": "common.schema.json#/$defs/uai"}, {"const": "unknown"}]},
    "iid": {"$ref": "common.schema.json#/$defs/iid"},
    "pv": {"type": "integer", "minimum": 1},
    "lease": {"type": "string", "pattern": "^[A-Za-z0-9_-]{16,64}$"},
    "lease_hash": {"$ref": "common.schema.json#/$defs/b64u_sha256"},
    "parent": {"$ref": "common.schema.json#/$defs/b64u_sha256"},
    "action": {
      "type": "object",
      "required": ["res", "op"],
      "additionalProperties": false,
      "properties": {
        "res": {"type": "string", "maxLength": 128},
        "op": {"type": "string", "maxLength": 32},
        "value": {"$ref": "common.schema.json#/$defs/money"}
      }
    },
    "req": {
      "$ref": "common.schema.json#/$defs/b64u_sha256",
      "description": "SHA-256 of the signature base of the request, never the payload"
    },
    "decision": {"$ref": "common.schema.json#/$defs/decision"},
    "reason": {"$ref": "common.schema.json#/$defs/reason_code"},
    "policy": {
      "type": "object",
      "required": ["id", "version"],
      "additionalProperties": false,
      "properties": {
        "id": {"type": "string", "maxLength": 128},
        "version": {"type": "string", "maxLength": 32}
      }
    },
    "narrowed": {"$ref": "common.schema.json#/$defs/grant"}
  }
}
```

### A.7 Trust list · `trust-list.schema.json`

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://oapp.example/schemas/0.1/trust-list.schema.json",
  "title": "OAPP 0.1 trust list (JWS payload, typ oapp-trust-list+jwt)",
  "type": "object",
  "required": ["oapp", "publisher", "seq", "issued_at", "next_update", "entities", "distrust"],
  "additionalProperties": false,
  "properties": {
    "oapp": {"const": "trust-list/0.1"},
    "publisher": {"$ref": "common.schema.json#/$defs/entity_id"},
    "seq": {"type": "integer", "minimum": 1},
    "issued_at": {"$ref": "common.schema.json#/$defs/time"},
    "next_update": {"$ref": "common.schema.json#/$defs/time"},
    "entities": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "roles", "keys", "jurisdictions", "accredited_by", "accredited_until"],
        "additionalProperties": false,
        "properties": {
          "id": {"$ref": "common.schema.json#/$defs/entity_id"},
          "roles": {
            "type": "array",
            "minItems": 1,
            "items": {
              "enum": [
                "passport_issuer",
                "horos_issuer",
                "registry",
                "gateway",
                "qualified_intermediary",
                "verifier",
                "authority"
              ]
            }
          },
          "keys": {
            "type": "array",
            "minItems": 1,
            "items": {
              "type": "object",
              "required": ["kid", "jwk"],
              "additionalProperties": false,
              "properties": {
                "kid": {"$ref": "common.schema.json#/$defs/kid"},
                "jwk": {"$ref": "common.schema.json#/$defs/jwk_public"},
                "not_after": {"$ref": "common.schema.json#/$defs/time"}
              }
            }
          },
          "jurisdictions": {
            "type": "array",
            "minItems": 1,
            "items": {"type": "string", "pattern": "^[A-Z]{2}(-[A-Z0-9]{1,3})?$"}
          },
          "profiles": {"type": "array", "items": {"type": "string", "maxLength": 128}},
          "max_assurance": {"enum": ["self", "basic", "substantial", "high"]},
          "status_endpoint": {"type": "string", "format": "uri"},
          "accredited_by": {"$ref": "common.schema.json#/$defs/entity_id"},
          "accredited_until": {"$ref": "common.schema.json#/$defs/time"}
        }
      }
    },
    "distrust": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["kid", "since", "reason"],
        "additionalProperties": false,
        "properties": {
          "kid": {"$ref": "common.schema.json#/$defs/kid"},
          "since": {"$ref": "common.schema.json#/$defs/time"},
          "reason": {"$ref": "common.schema.json#/$defs/reason_code"}
        }
      }
    }
  }
}
```

## Appendix B: Test vectors

The vectors describe the banking reference deployment of the blueprint: a payment-exception summariser that reads case records and drafts summaries, with no payment capability. Clock: 1797811200 (2026-12-20T00:00:00Z) plus the offsets shown. All signatures are ES256 and verify with the public keys of B.1; ECDSA signatures are randomised, so implementations check that these verify rather than reproduce them. The machine-readable [`test-vectors/vectors.json`](../test-vectors/vectors.json) carries every object, including the full passport JWS.

**These are test keys generated for this document. No trust list outside these vectors may list them, and implementations MUST NOT accept them in any deployment.**

### B.1 Public keys

```json
{
  "issuer": {
    "kid": "wFsddTl9D1fbb4O1roP2B3UcOe36j7CKrtf3fa4czbw",
    "jwk": {
      "kty": "EC",
      "crv": "P-256",
      "x": "07af9QxiJT_GohS1OeS7AOx9a7ffmUST_zjn4p6VMqA",
      "y": "Fgmi-ZXlymtlu2aEVmx-fypVhxcBwQ6BOyXtlhjXQJU"
    }
  },
  "horos": {
    "kid": "nDxoOB0Bk3TJMmrqH9p4TRmCmPIqKlqdzu1C2aPa22U",
    "jwk": {
      "kty": "EC",
      "crv": "P-256",
      "x": "G3DSsmx_JGiv9gZ62iY1CxvFh5dtxzExGCALiVqFMqE",
      "y": "r1g4cH0Jqc2lFW44e_K7_fwEdCyCJO6w46kQ_G9hZEM"
    }
  },
  "operator": {
    "kid": "_C1puVkvA0J4xaoH1xWo4qdcKxVuGD6F4itF_2f8mpo",
    "jwk": {
      "kty": "EC",
      "crv": "P-256",
      "x": "vSy5sBR5yuS4mqAEBvsxWRNwEp2kj8WRcVEO7w3flQE",
      "y": "DpdBz-mns-2CHAPdBD69ETYWBpuY-gqm_kpI9aXz_yI"
    }
  },
  "agent_i01": {
    "kid": "Hfuw5080eLRs2fpT53mfEM_18G88vc5HtXp76Ea8w0c",
    "jwk": {
      "kty": "EC",
      "crv": "P-256",
      "x": "4unr_qbadZKz0ZAn4KfUs6hVVI-O5yCd95P84MV8cC4",
      "y": "hiqs3DuhmLm2Ti_-lfmWgAUXfaDFiMC3HxYY409DySQ"
    }
  },
  "agent_i02": {
    "kid": "9-N4QSgqfnNYq7mhBaki_pcUAFvGkXzng_jLUMZwBQ4",
    "jwk": {
      "kty": "EC",
      "crv": "P-256",
      "x": "Qp6Ovz7ICUj4zP4GwMtwsCKHLyNS46UP1dJcFJ8f9ac",
      "y": "k5Dur6ttrEmdnDukX61x-UUznJwxCc1f5DOmOUZuzIc"
    }
  },
  "gateway": {
    "kid": "xshFhSAz3k4ExZvYXyP73JLpBAhjMZs_Xxf5tsIj0PI",
    "jwk": {
      "kty": "EC",
      "crv": "P-256",
      "x": "W8WQf1NR_EBuF8clvlEq0F3MjgDnegRpTu34ppUggPM",
      "y": "KvVxwxH7f5LzLFLYIV_QY766Hq1BJ7tVD6bYHurdmo4"
    }
  }
}
```

### B.2 UAI check code

Prefix `CH-AIP-2026-VD-10406`. SHA-256 of its ASCII bytes, first 20 bits, as four Crockford base32 characters: `14EK`. UAI: `CH-AIP-2026-VD-10406-14EK`.

### B.3 Passport payload (version 3)

```json
{
  "oapp": "passport/0.1",
  "uai": "CH-AIP-2026-VD-10406-14EK",
  "version": 3,
  "status": "ACTIVE",
  "issued_at": 1797811200,
  "valid_until": 1813363200,
  "issuer": {"id": "https://registry.example.ch/oapp", "kid": "wFsddTl9D1fbb4O1roP2B3UcOe36j7CKrtf3fa4czbw"},
  "identity": {
    "name": "Payment-exception summariser",
    "agent_type": "document-analyst",
    "instance_model": "cohort",
    "max_instances": 2,
    "keys": [
      {
        "kid": "Hfuw5080eLRs2fpT53mfEM_18G88vc5HtXp76Ea8w0c",
        "jwk": {
          "kty": "EC",
          "crv": "P-256",
          "x": "4unr_qbadZKz0ZAn4KfUs6hVVI-O5yCd95P84MV8cC4",
          "y": "hiqs3DuhmLm2Ti_-lfmWgAUXfaDFiMC3HxYY409DySQ"
        },
        "use": "oapp-pop",
        "instance": "i-01",
        "hardware_backed": true
      },
      {
        "kid": "9-N4QSgqfnNYq7mhBaki_pcUAFvGkXzng_jLUMZwBQ4",
        "jwk": {
          "kty": "EC",
          "crv": "P-256",
          "x": "Qp6Ovz7ICUj4zP4GwMtwsCKHLyNS46UP1dJcFJ8f9ac",
          "y": "k5Dur6ttrEmdnDukX61x-UUznJwxCc1f5DOmOUZuzIc"
        },
        "use": "oapp-pop",
        "instance": "i-02",
        "hardware_backed": true
      }
    ],
    "model": {
      "provider": "Example model provider",
      "name": "general-l",
      "version": "5.1",
      "digest": "sha-256:yIi6Afwmz2fwo-hCYjgR_KYrqHHXgXHOZoj01M_nvOY"
    },
    "runtime": {"name": "sandbox-runtime 2.3"}
  },
  "accountability": {
    "operator": {
      "name": "Demo Bank (fictional)",
      "legal_id": "CHE-000.000.000",
      "keys": [
        {
          "kid": "_C1puVkvA0J4xaoH1xWo4qdcKxVuGD6F4itF_2f8mpo",
          "jwk": {
            "kty": "EC",
            "crv": "P-256",
            "x": "vSy5sBR5yuS4mqAEBvsxWRNwEp2kj8WRcVEO7w3flQE",
            "y": "DpdBz-mns-2CHAPdBD69ETYWBpuY-gqm_kpI9aXz_yI"
          }
        }
      ]
    },
    "jurisdiction": "CH-VD",
    "accountable_role": "Head of Payment Operations",
    "contact": "agents@bank.example"
  },
  "authorisation": {
    "purpose": "Read approved policies and case records; draft payment-exception summaries for human review",
    "prohibited": ["release or modify payments", "contact clients"],
    "grants": [
      {"res": "docs.policies", "ops": ["read"], "data_classes": ["internal"]},
      {
        "res": "cases.payment_exceptions",
        "ops": ["read"],
        "data_classes": ["confidential", "client_identifying"]
      },
      {"res": "cases.summaries", "ops": ["create", "update", "submit"]}
    ],
    "step_up": [{"res": "cases.summaries", "ops": ["submit"]}],
    "delegation": {"allowed": true, "max_depth": 1, "max_children": 2}
  },
  "odd": {
    "grants": [
      {"res": "docs.policies", "ops": ["read"]},
      {"res": "cases.payment_exceptions", "ops": ["read"]},
      {"res": "cases.summaries", "ops": ["create", "update", "submit"]}
    ],
    "jurisdictions": ["CH"],
    "network_zones": ["agents-payments-sandbox"],
    "containment": "S2",
    "valid_from": 1797811200,
    "valid_until": 1805587200,
    "approved_by": "https://risk.bank.example/odd-board",
    "out_of_domain": "deny"
  },
  "assurance": [
    {
      "type": "red_team",
      "ref": "https://verifier.example/reports/2026-118",
      "verifier": "https://verifier.example",
      "level": "substantial",
      "issued_at": 1796947200,
      "expires_at": 1812499200,
      "limitations": "Tested on synthetic cases only"
    }
  ],
  "swarm": {"role": "orchestrator", "cohort": "payex-pilot"},
  "disclosure": {
    "identity": ["pub", "cpt", "dep", "int", "aut"],
    "accountability": ["pub", "cpt", "dep", "aut"],
    "authorisation": ["cpt", "dep", "aut"],
    "odd": ["cpt", "dep", "aut"],
    "assurance": ["dep", "aut"],
    "swarm": ["int", "aut"]
  }
}
```

### B.4 Intent descriptor

```json
{
  "oapp": "intent/0.1",
  "task_id": "CASE-2026-00417",
  "purpose": "Summarise payment exception for reviewer",
  "outcome": "Draft summary saved to case",
  "constraints": ["read-only on source records"],
  "originator": "https://workflow.bank.example/payex",
  "subject": "CH-AIP-2026-VD-10406-14EK",
  "iat": 1797811260,
  "exp": 1797812160
}
```

Compact JWS, signed by the operator key:

```text
eyJhbGciOiJFUzI1NiIsInR5cCI6Im9hcHAtaW50ZW50K2p3dCIsImtpZCI6Il9DMXB1Vmt2QTBKNHhhb0gxeFdvNHFkY0t4VnVHRDZGNGl0Rl8yZjhtcG8ifQ.eyJvYXBwIjoiaW50ZW50LzAuMSIsInRhc2tfaWQiOiJDQVNFLTIwMjYtMDA0MTciLCJwdXJwb3NlIjoiU3VtbWFyaXNlIHBheW1lbnQgZXhjZXB0aW9uIGZvciByZXZpZXdlciIsIm91dGNvbWUiOiJEcmFmdCBzdW1tYXJ5IHNhdmVkIHRvIGNhc2UiLCJjb25zdHJhaW50cyI6WyJyZWFkLW9ubHkgb24gc291cmNlIHJlY29yZHMiXSwib3JpZ2luYXRvciI6Imh0dHBzOi8vd29ya2Zsb3cuYmFuay5leGFtcGxlL3BheWV4Iiwic3ViamVjdCI6IkNILUFJUC0yMDI2LVZELTEwNDA2LTE0RUsiLCJpYXQiOjE3OTc4MTEyNjAsImV4cCI6MTc5NzgxMjE2MH0.g-ufrtpM1zuKJiO8uYHeDbp9SG2usmjIdFMjCMWM2deMAZUddrxz5xalJvtq3BcMKdTw3ud3FLn2orPTISlxTg
```

### B.5 Root lease

```json
{
  "oapp": "lease/0.1",
  "jti": "kq3w7c1Zr8YpL0aN2vT5bQ",
  "iss": "https://horos.bank.example",
  "sub": "CH-AIP-2026-VD-10406-14EK/i-01",
  "cnf": {"jkt": "Hfuw5080eLRs2fpT53mfEM_18G88vc5HtXp76Ea8w0c"},
  "lin": [{"by": "https://workflow.bank.example/payex"}],
  "depth": 0,
  "aud": ["https://gw.bank.example/agents"],
  "dom": [
    {
      "res": "cases.payment_exceptions",
      "ops": ["read"],
      "data_classes": ["confidential", "client_identifying"]
    },
    {"res": "cases.summaries", "ops": ["create", "update"]}
  ],
  "iat": 1797811261,
  "nbf": 1797811261,
  "exp": 1797811561,
  "anc": {
    "jur": "CH-VD",
    "basis": "Internal directive AI-07 (demo)",
    "policy": "oapp-banking-pilot",
    "policy_version": "0.1"
  },
  "int": "<B.4 compact JWS>",
  "cns": {
    "max_uses": 50,
    "rate": {"n": 10, "per_s": 60},
    "concurrency": 1,
    "step_up": [{"res": "cases.summaries", "ops": ["submit"]}]
  },
  "sts": {
    "pv": 3,
    "status_uri": "https://registry.example.ch/oapp/passports/CH-AIP-2026-VD-10406-14EK/status",
    "containment": "S2"
  }
}
```

Compact JWS, signed by the HOROS issuer key:

```text
eyJhbGciOiJFUzI1NiIsInR5cCI6Imhvcm9zLWxlYXNlK2p3dCIsImtpZCI6Im5EeG9PQjBCazNUSk1tcnFIOXA0VFJtQ21QSXFLbHFkenUxQzJhUGEyMlUifQ.eyJvYXBwIjoibGVhc2UvMC4xIiwianRpIjoia3EzdzdjMVpyOFlwTDBhTjJ2VDViUSIsImlzcyI6Imh0dHBzOi8vaG9yb3MuYmFuay5leGFtcGxlIiwic3ViIjoiQ0gtQUlQLTIwMjYtVkQtMTA0MDYtMTRFSy9pLTAxIiwiY25mIjp7ImprdCI6IkhmdXc1MDgwZUxSczJmcFQ1M21mRU1fMThHODh2YzVIdFhwNzZFYTh3MGMifSwibGluIjpbeyJieSI6Imh0dHBzOi8vd29ya2Zsb3cuYmFuay5leGFtcGxlL3BheWV4In1dLCJkZXB0aCI6MCwiYXVkIjpbImh0dHBzOi8vZ3cuYmFuay5leGFtcGxlL2FnZW50cyJdLCJkb20iOlt7InJlcyI6ImNhc2VzLnBheW1lbnRfZXhjZXB0aW9ucyIsIm9wcyI6WyJyZWFkIl0sImRhdGFfY2xhc3NlcyI6WyJjb25maWRlbnRpYWwiLCJjbGllbnRfaWRlbnRpZnlpbmciXX0seyJyZXMiOiJjYXNlcy5zdW1tYXJpZXMiLCJvcHMiOlsiY3JlYXRlIiwidXBkYXRlIl19XSwiaWF0IjoxNzk3ODExMjYxLCJuYmYiOjE3OTc4MTEyNjEsImV4cCI6MTc5NzgxMTU2MSwiYW5jIjp7Imp1ciI6IkNILVZEIiwiYmFzaXMiOiJJbnRlcm5hbCBkaXJlY3RpdmUgQUktMDcgKGRlbW8pIiwicG9saWN5Ijoib2FwcC1iYW5raW5nLXBpbG90IiwicG9saWN5X3ZlcnNpb24iOiIwLjEifSwiaW50IjoiZXlKaGJHY2lPaUpGVXpJMU5pSXNJblI1Y0NJNkltOWhjSEF0YVc1MFpXNTBLMnAzZENJc0ltdHBaQ0k2SWw5RE1YQjFWbXQyUVRCS05IaGhiMGd4ZUZkdk5IRmtZMHQ0Vm5WSFJEWkdOR2wwUmw4eVpqaHRjRzhpZlEuZXlKdllYQndJam9pYVc1MFpXNTBMekF1TVNJc0luUmhjMnRmYVdRaU9pSkRRVk5GTFRJd01qWXRNREEwTVRjaUxDSndkWEp3YjNObElqb2lVM1Z0YldGeWFYTmxJSEJoZVcxbGJuUWdaWGhqWlhCMGFXOXVJR1p2Y2lCeVpYWnBaWGRsY2lJc0ltOTFkR052YldVaU9pSkVjbUZtZENCemRXMXRZWEo1SUhOaGRtVmtJSFJ2SUdOaGMyVWlMQ0pqYjI1emRISmhhVzUwY3lJNld5SnlaV0ZrTFc5dWJIa2diMjRnYzI5MWNtTmxJSEpsWTI5eVpITWlYU3dpYjNKcFoybHVZWFJ2Y2lJNkltaDBkSEJ6T2k4dmQyOXlhMlpzYjNjdVltRnVheTVsZUdGdGNHeGxMM0JoZVdWNElpd2ljM1ZpYW1WamRDSTZJa05JTFVGSlVDMHlNREkyTFZaRUxURXdOREEyTFRFMFJVc2lMQ0pwWVhRaU9qRTNPVGM0TVRFeU5qQXNJbVY0Y0NJNk1UYzVOemd4TWpFMk1IMC5nLXVmcnRwTTF6dUtKaU84dVlIZURicDlTRzJ1c21qSWRGTWpDTVdNMmRlTUFaVWRkcnh6NXhhbEp2dHEzQmNNS2RUdzN1ZDNGTG4yb3JQVElTbHhUZyIsImNucyI6eyJtYXhfdXNlcyI6NTAsInJhdGUiOnsibiI6MTAsInBlcl9zIjo2MH0sImNvbmN1cnJlbmN5IjoxLCJzdGVwX3VwIjpbeyJyZXMiOiJjYXNlcy5zdW1tYXJpZXMiLCJvcHMiOlsic3VibWl0Il19XX0sInN0cyI6eyJwdiI6Mywic3RhdHVzX3VyaSI6Imh0dHBzOi8vcmVnaXN0cnkuZXhhbXBsZS5jaC9vYXBwL3Bhc3Nwb3J0cy9DSC1BSVAtMjAyNi1WRC0xMDQwNi0xNEVLL3N0YXR1cyIsImNvbnRhaW5tZW50IjoiUzIifX0.CEcq2bh5AosPVUGlwpebMTcVG971wRbXm57Q0_9SaQR_36RJORSNHQRYSQuN8EpojoeiprksTnSFHcGGusUnng
```

### B.6 Derived lease (depth 1)

Narrower `dom` (one grant, one data class), earlier `exp`, `prn` = SHA-256 of B.5’s compact JWS, signed by instance i-01’s key.

```json
{
  "oapp": "lease/0.1",
  "jti": "Z9mQ4tW2xR7kB1cN0pL8sA",
  "iss": "CH-AIP-2026-VD-10406-14EK/i-01",
  "sub": "CH-AIP-2026-VD-10406-14EK/i-02",
  "cnf": {"jkt": "9-N4QSgqfnNYq7mhBaki_pcUAFvGkXzng_jLUMZwBQ4"},
  "lin": [
    {"by": "https://workflow.bank.example/payex"},
    {"by": "CH-AIP-2026-VD-10406-14EK/i-01", "lease": "vdcyu-z7aoQOi2b78AlVGa56Zq66QTFwv_pGhakiqco"}
  ],
  "depth": 1,
  "aud": ["https://gw.bank.example/agents"],
  "dom": [{"res": "cases.payment_exceptions", "ops": ["read"], "data_classes": ["confidential"]}],
  "iat": 1797811270,
  "nbf": 1797811270,
  "exp": 1797811450,
  "anc": {
    "jur": "CH-VD",
    "basis": "Internal directive AI-07 (demo)",
    "policy": "oapp-banking-pilot",
    "policy_version": "0.1"
  },
  "int": "<B.4 compact JWS>",
  "cns": {"max_uses": 20, "rate": {"n": 5, "per_s": 60}, "concurrency": 1},
  "sts": {
    "pv": 3,
    "status_uri": "https://registry.example.ch/oapp/passports/CH-AIP-2026-VD-10406-14EK/status",
    "containment": "S2"
  },
  "prn": "vdcyu-z7aoQOi2b78AlVGa56Zq66QTFwv_pGhakiqco"
}
```

```text
eyJhbGciOiJFUzI1NiIsInR5cCI6Imhvcm9zLWxlYXNlK2p3dCIsImtpZCI6IkhmdXc1MDgwZUxSczJmcFQ1M21mRU1fMThHODh2YzVIdFhwNzZFYTh3MGMifQ.eyJvYXBwIjoibGVhc2UvMC4xIiwianRpIjoiWjltUTR0VzJ4UjdrQjFjTjBwTDhzQSIsImlzcyI6IkNILUFJUC0yMDI2LVZELTEwNDA2LTE0RUsvaS0wMSIsInN1YiI6IkNILUFJUC0yMDI2LVZELTEwNDA2LTE0RUsvaS0wMiIsImNuZiI6eyJqa3QiOiI5LU40UVNncWZuTllxN21oQmFraV9wY1VBRnZHa1h6bmdfakxVTVp3QlE0In0sImxpbiI6W3siYnkiOiJodHRwczovL3dvcmtmbG93LmJhbmsuZXhhbXBsZS9wYXlleCJ9LHsiYnkiOiJDSC1BSVAtMjAyNi1WRC0xMDQwNi0xNEVLL2ktMDEiLCJsZWFzZSI6InZkY3l1LXo3YW9RT2kyYjc4QWxWR2E1NlpxNjZRVEZ3dl9wR2hha2lxY28ifV0sImRlcHRoIjoxLCJhdWQiOlsiaHR0cHM6Ly9ndy5iYW5rLmV4YW1wbGUvYWdlbnRzIl0sImRvbSI6W3sicmVzIjoiY2FzZXMucGF5bWVudF9leGNlcHRpb25zIiwib3BzIjpbInJlYWQiXSwiZGF0YV9jbGFzc2VzIjpbImNvbmZpZGVudGlhbCJdfV0sImlhdCI6MTc5NzgxMTI3MCwibmJmIjoxNzk3ODExMjcwLCJleHAiOjE3OTc4MTE0NTAsImFuYyI6eyJqdXIiOiJDSC1WRCIsImJhc2lzIjoiSW50ZXJuYWwgZGlyZWN0aXZlIEFJLTA3IChkZW1vKSIsInBvbGljeSI6Im9hcHAtYmFua2luZy1waWxvdCIsInBvbGljeV92ZXJzaW9uIjoiMC4xIn0sImludCI6ImV5SmhiR2NpT2lKRlV6STFOaUlzSW5SNWNDSTZJbTloY0hBdGFXNTBaVzUwSzJwM2RDSXNJbXRwWkNJNklsOURNWEIxVm10MlFUQktOSGhoYjBneGVGZHZOSEZrWTB0NFZuVkhSRFpHTkdsMFJsOHlaamh0Y0c4aWZRLmV5SnZZWEJ3SWpvaWFXNTBaVzUwTHpBdU1TSXNJblJoYzJ0ZmFXUWlPaUpEUVZORkxUSXdNall0TURBME1UY2lMQ0p3ZFhKd2IzTmxJam9pVTNWdGJXRnlhWE5sSUhCaGVXMWxiblFnWlhoalpYQjBhVzl1SUdadmNpQnlaWFpwWlhkbGNpSXNJbTkxZEdOdmJXVWlPaUpFY21GbWRDQnpkVzF0WVhKNUlITmhkbVZrSUhSdklHTmhjMlVpTENKamIyNXpkSEpoYVc1MGN5STZXeUp5WldGa0xXOXViSGtnYjI0Z2MyOTFjbU5sSUhKbFkyOXlaSE1pWFN3aWIzSnBaMmx1WVhSdmNpSTZJbWgwZEhCek9pOHZkMjl5YTJac2IzY3VZbUZ1YXk1bGVHRnRjR3hsTDNCaGVXVjRJaXdpYzNWaWFtVmpkQ0k2SWtOSUxVRkpVQzB5TURJMkxWWkVMVEV3TkRBMkxURTBSVXNpTENKcFlYUWlPakUzT1RjNE1URXlOakFzSW1WNGNDSTZNVGM1TnpneE1qRTJNSDAuZy11ZnJ0cE0xenVLSmlPOHVZSGVEYnA5U0cydXNtaklkRk1qQ01XTTJkZU1BWlVkZHJ4ejV4YWxKdnRxM0JjTUtkVHczdWQzRkxuMm9yUFRJU2x4VGciLCJjbnMiOnsibWF4X3VzZXMiOjIwLCJyYXRlIjp7Im4iOjUsInBlcl9zIjo2MH0sImNvbmN1cnJlbmN5IjoxfSwic3RzIjp7InB2IjozLCJzdGF0dXNfdXJpIjoiaHR0cHM6Ly9yZWdpc3RyeS5leGFtcGxlLmNoL29hcHAvcGFzc3BvcnRzL0NILUFJUC0yMDI2LVZELTEwNDA2LTE0RUsvc3RhdHVzIiwiY29udGFpbm1lbnQiOiJTMiJ9LCJwcm4iOiJ2ZGN5dS16N2FvUU9pMmI3OEFsVkdhNTZacTY2UVRGd3ZfcEdoYWtpcWNvIn0.T0NZB6X4sziAPRkEpgyNH2V4NnCs00Y9_cj27tmfMYuCTNHrVDcOpHjF22-NQOLdIJFKg0LqkHvoNqzZlY0iDA
```

### B.7 Status token

```json
{
  "oapp": "status/0.1",
  "uai": "CH-AIP-2026-VD-10406-14EK",
  "pv": 3,
  "status": "ACTIVE",
  "model_digest": "sha-256:yIi6Afwmz2fwo-hCYjgR_KYrqHHXgXHOZoj01M_nvOY",
  "keys": ["Hfuw5080eLRs2fpT53mfEM_18G88vc5HtXp76Ea8w0c", "9-N4QSgqfnNYq7mhBaki_pcUAFvGkXzng_jLUMZwBQ4"],
  "revoked_leases": [],
  "iat": 1797811255,
  "exp": 1797811315
}
```

```text
eyJhbGciOiJFUzI1NiIsInR5cCI6Im9hcHAtc3RhdHVzK2p3dCIsImtpZCI6IndGc2RkVGw5RDFmYmI0TzFyb1AyQjNVY09lMzZqN0NLcnRmM2ZhNGN6YncifQ.eyJvYXBwIjoic3RhdHVzLzAuMSIsInVhaSI6IkNILUFJUC0yMDI2LVZELTEwNDA2LTE0RUsiLCJwdiI6Mywic3RhdHVzIjoiQUNUSVZFIiwibW9kZWxfZGlnZXN0Ijoic2hhLTI1Njp5SWk2QWZ3bXoyZndvLWhDWWpnUl9LWXJxSEhYZ1hIT1pvajAxTV9udk9ZIiwia2V5cyI6WyJIZnV3NTA4MGVMUnMyZnBUNTNtZkVNXzE4Rzg4dmM1SHRYcDc2RWE4dzBjIiwiOS1ONFFTZ3Fmbk5ZcTdtaEJha2lfcGNVQUZ2R2tYem5nX2pMVU1ad0JRNCJdLCJyZXZva2VkX2xlYXNlcyI6W10sImlhdCI6MTc5NzgxMTI1NSwiZXhwIjoxNzk3ODExMzE1fQ.lYm1oSvoOE8q5_8TgUSY7xo4EEl0kjvTb6Vrm6GY8HrUxBpgunVcoTeCoxSu2d1nmA-TQ7v6k9ce8XBvhNpUpw
```

### B.8 Request signature (RFC 9421)

`Signature-Input`:

```text
oapp=("@method" "@target-uri" "horos-lease" "agent-model-digest");created=1797811300;nonce="b3k2pQ9xZ1mT4vR8";keyid="Hfuw5080eLRs2fpT53mfEM_18G88vc5HtXp76Ea8w0c";alg="ecdsa-p256-sha256";tag="oapp"
```

Signature base (the `horos-lease` line carries B.5’s compact JWS in full):

```text
"@method": GET
"@target-uri": https://gw.bank.example/agents/cases/payment_exceptions/CASE-2026-00417
"horos-lease": <B.5 compact JWS>
"agent-model-digest": sha-256:yIi6Afwmz2fwo-hCYjgR_KYrqHHXgXHOZoj01M_nvOY
"@signature-params": ("@method" "@target-uri" "horos-lease" "agent-model-digest");created=1797811300;nonce="b3k2pQ9xZ1mT4vR8";keyid="Hfuw5080eLRs2fpT53mfEM_18G88vc5HtXp76Ea8w0c";alg="ecdsa-p256-sha256";tag="oapp"
```

`Signature` (base64 of the 64-byte r‖s value as RFC 9421 section 3.3.4 requires; verifies with `agent_i01`):

```text
oapp=:fLPdgV5g2PLUJrtVuRfkcu2HNutYvQFD3ridTpf6ypSsLMGI2PfE4NxqYQdAjYnlAIcwAvTGj8CVrmFZL17E5Q==:
```

### B.9 Receipt

`req` = SHA-256 of the B.8 signature base; `lease_hash` = SHA-256 of B.5.

```json
{
  "oapp": "receipt/0.1",
  "rid": "r_7Hk2mP9qW4zX1cV8bN3d",
  "seq": 41,
  "prev": "XshQWTDOkptDukAp76d3yZdr3r1RNLM8Vl1h5s6Kq1U",
  "ts": 1797811300,
  "gw": "https://gw.bank.example/agents",
  "uai": "CH-AIP-2026-VD-10406-14EK",
  "iid": "CH-AIP-2026-VD-10406-14EK/i-01",
  "pv": 3,
  "lease": "kq3w7c1Zr8YpL0aN2vT5bQ",
  "lease_hash": "vdcyu-z7aoQOi2b78AlVGa56Zq66QTFwv_pGhakiqco",
  "action": {"res": "cases.payment_exceptions", "op": "read"},
  "req": "BIrzqZ8JSmPMv8sUjq6o9FGPDAPWdiFn9pS-WIFXHZ4",
  "decision": "ALLOW",
  "reason": "ok",
  "policy": {"id": "oapp-banking-pilot", "version": "0.1"}
}
```

```text
eyJhbGciOiJFUzI1NiIsInR5cCI6Im9hcHAtcmVjZWlwdCtqd3QiLCJraWQiOiJ4c2hGaFNBejNrNEV4WnZZWHlQNzNKTHBCQWhqTVpzX1h4ZjV0c0lqMFBJIn0.eyJvYXBwIjoicmVjZWlwdC8wLjEiLCJyaWQiOiJyXzdIazJtUDlxVzR6WDFjVjhiTjNkIiwic2VxIjo0MSwicHJldiI6IlhzaFFXVERPa3B0RHVrQXA3NmQzeVpkcjNyMVJOTE04VmwxaDVzNktxMVUiLCJ0cyI6MTc5NzgxMTMwMCwiZ3ciOiJodHRwczovL2d3LmJhbmsuZXhhbXBsZS9hZ2VudHMiLCJ1YWkiOiJDSC1BSVAtMjAyNi1WRC0xMDQwNi0xNEVLIiwiaWlkIjoiQ0gtQUlQLTIwMjYtVkQtMTA0MDYtMTRFSy9pLTAxIiwicHYiOjMsImxlYXNlIjoia3EzdzdjMVpyOFlwTDBhTjJ2VDViUSIsImxlYXNlX2hhc2giOiJ2ZGN5dS16N2FvUU9pMmI3OEFsVkdhNTZacTY2UVRGd3ZfcEdoYWtpcWNvIiwiYWN0aW9uIjp7InJlcyI6ImNhc2VzLnBheW1lbnRfZXhjZXB0aW9ucyIsIm9wIjoicmVhZCJ9LCJyZXEiOiJCSXJ6cVo4SlNtUE12OHNVanE2bzlGR1BEQVBXZGlGbjlwUy1XSUZYSFo0IiwiZGVjaXNpb24iOiJBTExPVyIsInJlYXNvbiI6Im9rIiwicG9saWN5Ijp7ImlkIjoib2FwcC1iYW5raW5nLXBpbG90IiwidmVyc2lvbiI6IjAuMSJ9fQ.vWztRzoHBZo8MtSnw8rZGGPuUHuo_KCibKHQ8Ds8NS4-ykgKjJuL5YvdE6xYasvcoLDF72Ar2H1bf4081FqjZA
```

### B.10 Trust list

```json
{
  "oapp": "trust-list/0.1",
  "publisher": "https://trust.bank.example",
  "seq": 12,
  "issued_at": 1797811200,
  "next_update": 1797814800,
  "entities": [
    {
      "id": "https://registry.example.ch/oapp",
      "roles": ["passport_issuer", "registry"],
      "keys": [
        {
          "kid": "wFsddTl9D1fbb4O1roP2B3UcOe36j7CKrtf3fa4czbw",
          "jwk": {
            "kty": "EC",
            "crv": "P-256",
            "x": "07af9QxiJT_GohS1OeS7AOx9a7ffmUST_zjn4p6VMqA",
            "y": "Fgmi-ZXlymtlu2aEVmx-fypVhxcBwQ6BOyXtlhjXQJU"
          }
        }
      ],
      "jurisdictions": ["CH"],
      "profiles": ["oapp-banking-pilot"],
      "max_assurance": "substantial",
      "status_endpoint": "https://registry.example.ch/oapp/passports",
      "accredited_by": "https://trust.bank.example",
      "accredited_until": 1829347200
    },
    {
      "id": "https://horos.bank.example",
      "roles": ["horos_issuer"],
      "keys": [
        {
          "kid": "nDxoOB0Bk3TJMmrqH9p4TRmCmPIqKlqdzu1C2aPa22U",
          "jwk": {
            "kty": "EC",
            "crv": "P-256",
            "x": "G3DSsmx_JGiv9gZ62iY1CxvFh5dtxzExGCALiVqFMqE",
            "y": "r1g4cH0Jqc2lFW44e_K7_fwEdCyCJO6w46kQ_G9hZEM"
          }
        }
      ],
      "jurisdictions": ["CH-VD"],
      "profiles": ["oapp-banking-pilot"],
      "accredited_by": "https://trust.bank.example",
      "accredited_until": 1829347200
    },
    {
      "id": "https://gw.bank.example/agents",
      "roles": ["gateway"],
      "keys": [
        {
          "kid": "xshFhSAz3k4ExZvYXyP73JLpBAhjMZs_Xxf5tsIj0PI",
          "jwk": {
            "kty": "EC",
            "crv": "P-256",
            "x": "W8WQf1NR_EBuF8clvlEq0F3MjgDnegRpTu34ppUggPM",
            "y": "KvVxwxH7f5LzLFLYIV_QY766Hq1BJ7tVD6bYHurdmo4"
          }
        }
      ],
      "jurisdictions": ["CH-VD"],
      "accredited_by": "https://trust.bank.example",
      "accredited_until": 1829347200
    }
  ],
  "distrust": []
}
```

## Appendix C: References

### C.1 Normative references

- **\[RFC2119\]** Bradner, S., *Key words for use in RFCs to Indicate Requirement Levels*, BCP 14, RFC 2119, March 1997.
- **\[RFC8174\]** Leiba, B., *Ambiguity of Uppercase vs Lowercase in RFC 2119 Key Words*, BCP 14, RFC 8174, May 2017.
- **\[RFC3339\]** Klyne, G. and C. Newman, *Date and Time on the Internet: Timestamps*, RFC 3339, July 2002.
- **\[RFC8259\]** Bray, T., Ed., *The JavaScript Object Notation (JSON) Data Interchange Format*, STD 90, RFC 8259, December 2017.
- **\[RFC7515\]** Jones, M., Bradley, J. and N. Sakimura, *JSON Web Signature (JWS)*, RFC 7515, May 2015.
- **\[RFC7517\]** Jones, M., *JSON Web Key (JWK)*, RFC 7517, May 2015.
- **\[RFC7518\]** Jones, M., *JSON Web Algorithms (JWA)*, RFC 7518, May 2015.
- **\[RFC7519\]** Jones, M., Bradley, J. and N. Sakimura, *JSON Web Token (JWT)*, RFC 7519, May 2015.
- **\[RFC7638\]** Jones, M. and N. Sakimura, *JSON Web Key (JWK) Thumbprint*, RFC 7638, September 2015.
- **\[RFC7800\]** Jones, M., Bradley, J. and H. Tschofenig, *Proof-of-Possession Key Semantics for JSON Web Tokens (JWTs)*, RFC 7800, April 2016.
- **\[RFC8037\]** Liusvaara, I., *CFRG Elliptic Curve Diffie-Hellman (ECDH) and Signatures in JSON Object Signing and Encryption (JOSE)*, RFC 8037, January 2017.
- **\[RFC9421\]** Backman, A., Ed., Richer, J., Ed. and M. Sporny, *HTTP Message Signatures*, RFC 9421, February 2024.
- **\[RFC9530\]** Polli, R. and L. Pardue, *Digest Fields*, RFC 9530, February 2024.
- **\[RFC9162\]** Laurie, B., Messeri, E. and R. Stradling, *Certificate Transparency Version 2.0*, RFC 9162, December 2021.
- **\[RFC9457\]** Nottingham, M., Wilde, E. and S. Dalal, *Problem Details for HTTP APIs*, RFC 9457, July 2023.
- **\[JSON-SCHEMA\]** Wright, A., Andrews, H., Hutton, B. and G. Dennis, *JSON Schema: A Media Type for Describing JSON Documents*, draft-bhutton-json-schema-01 (2020-12), June 2022.

### C.2 Informative references

- **\[RFC9449\]** Fett, D. et al., *OAuth 2.0 Demonstrating Proof of Possession (DPoP)*, RFC 9449, September 2023.
- **\[RFC3161\]** Adams, C. et al., *Internet X.509 Public Key Infrastructure Time-Stamp Protocol (TSP)*, RFC 3161, August 2001.
- **\[RFC8986\]** Filsfils, C., Ed. et al., *Segment Routing over IPv6 (SRv6) Network Programming*, RFC 8986, February 2021.
- **\[RFC9543\]** Farrel, A., Ed. et al., *A Framework for Network Slices in Networks Built from IETF Technologies*, RFC 9543, March 2024.
- **\[DID-CORE\]** W3C, *Decentralized Identifiers (DIDs) v1.0*, W3C Recommendation, July 2022.
- **\[VC-DATA-MODEL-2.0\]** W3C, *Verifiable Credentials Data Model v2.0*, W3C Recommendation, May 2025.
- **\[THELISSON\]** Thelisson, E., *Which Guardrails for Agent Populations?*, AI Transparency Institute, working paper.
- **\[OAPP-BLUEPRINT\]** AI Transparency Institute, *OAPP v0.1 Protocol Design Blueprint*, 2026.
- **\[PASSEPORT\]** AI Transparency Institute, *Passeport numérique d’agent IA*, interactive prototype, 2026.
