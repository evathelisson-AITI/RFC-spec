# Contributing

1. Open an issue before changing normative text (anything with MUST, SHOULD or MAY).
2. A change to a schema or to a decision rule must come with conformance vectors
   that fail before the change and pass after it.
3. Run `python conformance/gen_vectors.py && python conformance/run_conformance.py`
   before opening a pull request. CI checks that vectors are reproducible.
4. Requirement identifiers (for example `[LSE-04]`) are permanent. Retire them; never reuse them.

Changes to normative text follow the change-control process in `governance/`.
