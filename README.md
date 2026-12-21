# OAPP Core 0.1: Open Agent Passport Protocol

**Status: draft for open review, 20 December 2026.** Not a ratified standard, a security certification or a claim of regulatory approval.

OAPP lets an enforcement point outside an AI agent decide, for each protected action, whether the agent may act. It defines:

- a signed **Digital Agent Passport** that binds an agent to an accountable operator;
- a **HOROS lease** that grants narrow authority for minutes, bound to the agent's key;
- a **request signature** (RFC 9421) that proves the lease holder is present;
- a deterministic **verification algorithm** (V1–V16) that fails closed;
- signed, hash-chained **receipts** logged in an RFC 9162 transparency log;
- **federated trust lists**, so each relying institution chooses whom it trusts.

The specification turns the five-layer safety stack of *Which Guardrails for Agent Populations?* (Thelisson, 2026) into wire formats and processing rules that independent parties can implement and test against each other.

## Contents

| File | What it is |
| --- | --- |
| [`oapp-core-0.1.md`](oapp-core-0.1.md) | The Core specification: normative requirements, message formats, state machines, conformance catalogue |
| `*.schema.json` | Seven JSON Schema 2020-12 files (normative, also in Appendix A) |
| [`vectors.json`](vectors.json) | Signed test vectors for a fictional banking pilot (Appendix B) |
| [`check.js`](check.js) | Checks the vectors: schemas, signatures, headers, chain rules, coverage, UAI check code |
| [`generate-vectors.js`](generate-vectors.js) | Regenerates the vectors with fresh test keys |

## Run the checks

Requires Node.js 20 or later.

```sh
mkdir -p tools schemas test-vectors
cp check.js generate-vectors.js tools/
cp *.schema.json schemas/
cp vectors.json test-vectors/
npm install
npm test
```

`npm test` runs 38 checks and exits non-zero if any fails. The same checks run on every push and pull request (see `.github/workflows/main.yml`, which copies the files into the `tools/`, `schemas/` and `test-vectors/` layout the scripts expect).

`npm run generate-vectors` creates new keys and overwrites `test-vectors/vectors.json`; copy it back to `vectors.json` at the top level. The new values will no longer match Appendix B of the specification, so update both together.

## Test keys

Every key in this repository is a test key for the fictional "Demo Bank". Implementations MUST NOT accept them in any deployment. The organisations, domains and identifiers in the examples (`bank.example`, `registry.example.ch`, `CHE-000.000.000`) are illustrative.

## Placeholders to settle before v0.2

- The schema base URI `https://oapp.example/schemas/0.1/` is a placeholder for the project's permanent one.
- Section 13.5 lists five gaps between the earlier reference implementation and this document.

## Contributing

Review is welcome, especially on security (section 14), privacy (section 15) and the conformance catalogue (section 13). Open an issue citing the requirement identifier (for example **LS-4** or **V13**) it concerns. See [CONTRIBUTING.md](CONTRIBUTING.md) and, for vulnerabilities, [SECURITY.md](SECURITY.md).

## Licence

OAPP is free for **non-commercial** use:

- Specification text (`oapp-core-0.1.md`): [CC BY-NC 4.0](LICENSE-SPEC).
- Code, schemas and test vectors: [PolyForm Noncommercial 1.0.0](LICENSE).

**Commercial use requires a separate licence.** See [COMMERCIAL.md](COMMERCIAL.md).

Both licences are subject to counsel review.

Editor: Eva Thelisson, AI Transparency Institute.
