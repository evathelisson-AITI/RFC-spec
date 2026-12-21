# Open Agent Passport Protocol (OAPP)

**Identity, authority, enforcement and trust for AI agents. Version 0.1, draft for review.**

OAPP is a federated, vendor-neutral protocol for:

- registering AI agents and binding them to accountable operators (the **Digital Agent Passport**)
- granting narrow, short-lived, key-bound authority (the **HOROS lease**)
- enforcing that authority at gateways outside the agent runtime
- recording every decision as signed, hash-chained evidence (**receipts**)

Each passport and lease traces back to an identifiable State authority (the *anchoring
authority*). Issuance can be performed by public bodies or by accredited operators
under that authority's supervision.

> OAPP is not a safety certificate. A passport is a signed set of assertions, and a
> lease is a signed, time-bound authorisation. Enforcement applies only on
> participating infrastructure. See the threat model in the blueprint, section 7.

## Repository layout

| Path | Contents | Licence |
| --- | --- | --- |
| `spec/` | Core RFC text (`OAPP-Core-RFC-v0.1.md`), JSON Schemas, examples, changelog | CC BY 4.0 |
| `reference/` | Reference verifier (`oapp_ref.py`): signing, narrowing check, gateway decision algorithm, receipt chains | Apache-2.0 |
| `conformance/` | Vector generator, test runner, 47 test vectors, test keys | Apache-2.0 |
| `profiles/` | Sector deployment profiles (planned) | CC BY 4.0 |
| `governance/` | Charter, change control, accreditation (planned) | CC BY 4.0 |
| `docs/` | Design blueprint v0.1 | CC BY 4.0 |

## Quick start

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python conformance/gen_vectors.py      # regenerate vectors (deterministic)
python conformance/run_conformance.py  # expect: 73/73 passed
```

The suite checks:

- **35 gateway vectors** (`EG-POS-*`, `EG-NEG-*`): expiry, audience, tampering, untrusted
  issuers, `alg: none`, replay, stolen leases, revocation, suspended passports, stale
  status (fail closed), scope and data-class violations, call budgets, human step-up,
  and delegation escalation (wider scope, longer expiry, dropped step-up, missing chain,
  cascade revocation).
- **4 evidence vectors** (`EV-*`): intact chain, deleted receipt, altered receipt,
  checkpoint mismatch.
- **8 narrowing vectors** (`NAR-*`): resource-pattern subset rules, including prefix
  confusion and host-suffix attacks.
- **Schema checks** for all example objects and meta-schema checks for every schema.

## Testing your own implementation

Each `conformance/vectors/EG-*.json` file has everything a gateway needs: the
evaluation time, Trust List keys, status tokens, and one or more steps with the
request, lease, proof, optional ancestor chain and approval, and the expected
`{dec, rsn}`. Feed these into your gateway and compare decisions and reason codes.
Every decision, including denials, must also produce a schema-valid receipt.

Test keys are derived from public seeds (`conformance/test-keys.jwks.json`).
**Never use them outside tests.**

## Status and roadmap

| Release | Deliverable | Exit condition |
| --- | --- | --- |
| **v0.1 (this)** | Core RFC, schemas, state machines, reference verifier, vectors | Independent architecture and security review |
| v0.2 | Issuer, verifier and gateway reference services; banking profile | Negative tests pass across implementations |
| v0.3 | Two independent issuers; bank sandbox; evidence export | Cross-implementation interoperability |
| v1.0 | Governance charter, version policy, production profile | External audit and multi-party approval |

The reference verifier implements EdDSA (Ed25519) only; ES256 is mandatory in the RFC
and must be added before v0.2. It has no networking or persistence and is **not for
production use**.

## Contributing and security

See `CONTRIBUTING.md` and `SECURITY.md`. Report vulnerabilities privately.
