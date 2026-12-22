# Contributing

1. **Issues.** Name the section and the requirement identifier (for example `PS-1`, `DL-7`, `V8`). Say what an implementer would do wrong under the current text, and what you propose.
2. **Pull requests.** Keep the specification, the schemas in `schemas/` and Appendix A identical. If you change an object format, regenerate the vectors, update Appendix B, and make sure `npm test` passes.
3. **Normative language.** Use BCP 14 key words (MUST, SHOULD, MAY) in capitals only when they are normative, and give each new requirement an identifier.
4. **Security reports.** Do not open a public issue for a flaw that could be exploited in a deployment. Contact the editor privately first.
