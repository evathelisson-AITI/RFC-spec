"""Runs the OAPP Core v0.1 conformance vectors against the reference verifier.

    python3 conformance/run_conformance.py

An implementation under test replaces `run_gateway_vector` with a call into its
own Enforcement Gateway, feeding the same trust list, status tokens and steps.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reference"))
import oapp_ref as o  # noqa: E402

VEC = ROOT / "conformance" / "vectors"
results = []


def record(test_id, ok, detail=""):
    results.append((test_id, ok, detail))


def run_gateway_vector(v):
    status = {tuple(k.split("|", 1)): t for k, t in v["status"].items()}
    g = o.Gateway(v["gateway"], o.key_from_seed("gw"), v["trust"], status)
    for i, s in enumerate(v["steps"]):
        d = g.enforce(now=v["now"], rid=f"01JGR0000000000000000{i:05d}", req=s["request"], data_class=s["data_class"],
                      lease_token=s["lease"], pop_token=s["pop"], chain=s.get("chain"),
                      approval_token=s.get("approval"), value=s.get("value"))
        if (d.dec, d.rsn) != (s["expect"]["dec"], s["expect"]["rsn"]):
            return False, f"step {i}: got {d.dec} {d.rsn}, expected {s['expect']['dec']} {s['expect']['rsn']}"
        # every decision, including denials, must produce a schema-valid receipt
        errs = o.schema_errors("oapp-receipt+jwt", o.parse(d.receipt)[1])
        if errs:
            return False, f"step {i}: receipt invalid: {errs[0]}"
    if o.verify_receipt_chain(g.receipts, [o.pub_jwk(o.key_from_seed('gw').public_key(), kid=f"{v['gateway']}#k1")]):
        return False, "receipt chain broken"
    return True, ""


for f in sorted(VEC.glob("EG-*.json")):
    v = json.loads(f.read_text())
    ok, detail = run_gateway_vector(v)
    record(v["id"], ok, f"{v['title']}" + (f" -- {detail}" if detail else ""))

for v in json.loads((VEC / "evidence.json").read_text()):
    problems = o.verify_receipt_chain(v["receipts"], v["gateway_keys"], v["checkpoint"])
    record(v["id"], (not problems) == v["expect_valid"], f"{v['title']} {problems if problems else ''}")

for v in json.loads((VEC / "narrowing.json").read_text()):
    got = o.pattern_covers(v["parent"], v["child"])
    record(v["id"], got == v["covers"], f"{v['child']} under {v['parent']}: {got}")

for m in json.loads((ROOT / "spec" / "examples" / "manifest.json").read_text()):
    claims = json.loads((ROOT / "spec" / "examples" / m["file"]).read_text())
    errs = o.schema_errors(m["typ"], claims)
    record(f"SCH {m['file']}", (not errs) == m["valid"], errs[0] if errs and m["valid"] else "")

# meta-schema check of every schema file
from jsonschema import Draft202012Validator  # noqa: E402
for p in sorted((ROOT / "spec" / "schemas").glob("*.json")):
    try:
        Draft202012Validator.check_schema(json.loads(p.read_text()))
        record(f"META {p.name}", True)
    except Exception as exc:  # noqa: BLE001
        record(f"META {p.name}", False, str(exc)[:200])

width = max(len(r[0]) for r in results)
for tid, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}  {tid:<{width}}  {detail}")
failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
