"""Generates OAPP Core v0.1 conformance vectors and example objects.

Keys are derived from fixed seeds and Ed25519 is deterministic, so the output is
reproducible byte for byte. Run from the repository root:
    python3 conformance/gen_vectors.py
"""
import copy
from urllib.parse import quote
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reference"))
import oapp_ref as o  # noqa: E402

NOW = 1798286400  # 2026-12-27T00:00:00Z, fixed evaluation time for all vectors
PI, HI, GW, AS = ("https://passports.example-bank.eu", "https://horos.example-bank.eu",
                  "https://gw.example-bank.eu", "https://approvals.example-bank.eu")
ROGUE = "https://horos.rogue.example"
API = "https://api.example-bank.eu"
UAI_A = "oapp:uai:passports.example-bank.eu/01JFZ8Q3V6K2M9T4R7W1X5Y0AB"
UAI_B = "oapp:uai:passports.example-bank.eu/01JFZ8Q3V6K2M9T4R7W1X5Y0CD"
AII_A = "oapp:aii:passports.example-bank.eu/01JFZ9A1B2C3D4E5F6G7H8J9KA"
AII_B = "oapp:aii:passports.example-bank.eu/01JFZ9A1B2C3D4E5F6G7H8J9KB"
ANCHOR = {"authority": "https://authority.example.lu/ai-supervision", "jurisdiction": "LU",
          "legal_basis": "National AI supervision act, art. 12 (illustrative)",
          "policy": "https://horos.example-bank.eu/policies/banking-pilot-v1"}

K = {n: o.key_from_seed(n) for n in ["pi", "hi", "gw", "as", "rogue", "agent-a", "agent-b", "attacker"]}
JWK = {n: o.pub_jwk(k.public_key(), kid=f"{n}-k1") for n, k in K.items()}

ulid_counter = [0]


def ulid():
    """Deterministic ULID-shaped identifiers for reproducible vectors."""
    ulid_counter[0] += 1
    return f"01JG00000000000000{ulid_counter[0]:08d}"


TRUST = {
    PI: {"role": "passport_issuer", "keys": [JWK["pi"]], "status": "accepted"},
    HI: {"role": "horos_issuer", "keys": [JWK["hi"]], "status": "accepted"},
    AS: {"role": "approval_service", "keys": [JWK["as"]], "status": "accepted"},
}


def trust_public():
    return {i: {**e, "keys": e["keys"]} for i, e in TRUST.items()}


def status_tok(kind, sub, st, iss, pv=None, iat=NOW - 10, exp=NOW + 110):
    c = {"oapp": "0.1", "iss": iss, "sub": sub, "kind": kind, "st": st, "iat": iat, "exp": exp}
    if pv is not None:
        c["pv"] = pv
    return o.sign("oapp-status+jwt", c, K["pi" if kind == "passport" else "hi"], kid=("pi" if kind == "passport" else "hi") + "-k1")


def base_lease(**over):
    jti = over.pop("jti", ulid())
    c = {
        "oapp": "0.1", "iss": HI, "sub": AII_A, "uai": UAI_A, "psi": PI, "pv": 3, "aud": [GW],
        "jti": jti, "iat": NOW - 60, "nbf": NOW - 60, "exp": NOW + 840,
        "cnf": {"jkt": o.jkt(JWK["agent-a"])},
        "sts": f"{HI}/oapp/v1/leases/{jti}/status", "rsk": "T1",
        "doe": [
            {"resource": f"{API}/cases/*", "actions": ["read", "list"], "data_classes": ["internal", "confidential"]},
            {"resource": f"{API}/drafts/*", "actions": ["create", "update"], "data_classes": ["internal"]},
            {"resource": f"{API}/reviews/*", "actions": ["approve"], "data_classes": ["internal"]},
        ],
        "lim": {"max_calls": 50, "max_concurrency": 2},
        "stp": ["approve"],
        "anc": ANCHOR,
        "int": {"ith": o.h(b"intent-placeholder"), "task_id": "case-2026-118734",
                "purpose": "Prepare a payment-exception summary for human review"},
        "lin": {"depth": 0, "root": {"type": "workflow", "id": "wf:payment-exceptions"}, "parent": None},
        "del": {"remaining": 1},
    }
    for k, v in over.items():
        c[k] = v
    return c


def sign_lease(c, key="hi"):
    return o.sign("oapp-lease+jwt", c, K[key], kid=f"{key}-k1")


def req(method, path, action, body=b""):
    return o.canonical_request(method, f"{API}{path}", action, body)


def pop(lease_tok, r, key="agent-a", iat=NOW, jti=None, apr=None):
    c = {"jti": jti or ulid(), "iat": iat, "htm": r["method"], "htu": r["target"],
         "lth": o.token_hash(lease_tok), "rqh": o.request_hash(r)}
    if apr:
        c["apr"] = apr
    return o.sign("oapp-pop+jwt", c, K[key], embed_jwk=True)


def statuses(lease_c, pst="ACTIVE", pv=3, lst="ACTIVE", extra=None):
    s = {
        f"lease|{lease_c['jti']}": status_tok("lease", lease_c["jti"], lst, HI),
        f"passport|{lease_c['uai']}": status_tok("passport", lease_c["uai"], pst, PI, pv=pv),
    }
    s.update(extra or {})
    return s


VECTORS = []


def vec(id_, title, reqs, steps, status, trust=None):
    VECTORS.append({"id": id_, "title": title, "requirements": reqs, "now": NOW, "gateway": GW,
                    "trust": trust or trust_public(), "status": status, "steps": steps})


def step(r, dc, lease_tok, pop_tok, dec, rsn, chain=None, approval=None, value=None):
    s = {"request": r, "data_class": dc, "lease": lease_tok, "pop": pop_tok, "expect": {"dec": dec, "rsn": rsn}}
    if chain:
        s["chain"] = chain
    if approval:
        s["approval"] = approval
    if value:
        s["value"] = value
    return s


def simple(id_, title, reqs, lease_c, r, dc, dec, rsn, lease_key="hi", pop_kw=None, st_kw=None, trust=None,
           lease_tok=None):
    lt = lease_tok or sign_lease(lease_c, lease_key)
    p = pop(lt, r, **(pop_kw or {}))
    vec(id_, title, reqs, [step(r, dc, lt, p, dec, rsn)], statuses(lease_c, **(st_kw or {})), trust)


R_READ = req("GET", "/cases/118734", "read")

# ---------------- positive
simple("EG-POS-001", "Valid lease, in-scope read", ["LSE-01", "ENF-01"], base_lease(), R_READ, "confidential", "ALLOW", ["ok"])

lc = base_lease()
lt = sign_lease(lc)
R_APPROVE = req("POST", "/reviews/118734", "approve", b'{"outcome":"escalate"}')
apr_c = {"oapp": "0.1", "iss": AS, "jti": ulid(), "iat": NOW - 5, "exp": NOW + 115, "lease": lc["jti"],
         "rqh": o.request_hash(R_APPROVE), "approver": {"id": "emp:44871", "method": "sso_mfa"}, "decision": "approve"}
apr = o.sign("oapp-approval+jwt", apr_c, K["as"], kid="as-k1")
vec("EG-POS-002", "Step-up action with a valid human approval", ["ENF-06", "MSG-05"],
    [step(R_APPROVE, "internal", lt, pop(lt, R_APPROVE, apr=o.token_hash(apr)), "ALLOW", ["ok"], approval=apr)],
    statuses(lc))

# delegation fixtures
parent_c = base_lease()
parent_t = sign_lease(parent_c)


def child_lease(**over):
    c = base_lease(sub=AII_B, uai=UAI_B, cnf={"jkt": o.jkt(JWK["agent-b"])},
                   doe=[{"resource": f"{API}/cases/*", "actions": ["read"], "data_classes": ["internal"]}],
                   lim={"max_calls": 10, "max_concurrency": 1}, exp=NOW + 600)
    c["del"] = {"remaining": 0}
    c["lin"] = {"depth": 1, "root": parent_c["lin"]["root"],
                "parent": {"jti": parent_c["jti"], "lth": o.token_hash(parent_t), "sub": AII_A}}
    for k, v in over.items():
        c[k] = v
    return c


def child_vec(id_, title, reqs, child_c, r, dc, dec, rsn, chain="default", parent_status="ACTIVE",
              parent_tok=None, parent_lc=None):
    ct = sign_lease(child_c)
    st = statuses(child_c)
    pc = parent_lc or parent_c
    st.update(statuses(pc, lst=parent_status))
    ch = [parent_tok or parent_t] if chain == "default" else chain
    vec(id_, title, reqs, [step(r, dc, ct, pop(ct, r, key="agent-b"), dec, rsn, chain=ch)], st)


R_CHILD = req("GET", "/cases/118734", "read")
child_vec("EG-POS-003", "Delegated child lease within parent authority", ["DEL-01", "DEL-02"], child_lease(), R_CHILD,
          "internal", "ALLOW", ["ok"])

# ---------------- negative: lease authenticity and time
simple("EG-NEG-001", "Expired lease", ["LSE-04"], base_lease(iat=NOW - 1000, nbf=NOW - 1000, exp=NOW - 100), R_READ,
       "internal", "DENY", ["lease_expired"])
simple("EG-NEG-002", "Lease not yet valid", ["LSE-04"], base_lease(iat=NOW, nbf=NOW + 120, exp=NOW + 600), R_READ,
       "internal", "DENY", ["lease_not_yet_valid"])
simple("EG-NEG-003", "Wrong audience", ["LSE-05"], base_lease(aud=["https://gw.other-bank.eu"]), R_READ, "internal",
       "DENY", ["aud_mismatch"])
lc = base_lease()
good = sign_lease(lc)
hb, cb, sb = good.split(".")
tampered_claims = dict(lc, lim={"max_calls": 5000, "max_concurrency": 2})
tampered = hb + "." + o.b64u(o.jcs(tampered_claims)) + "." + sb
simple("EG-NEG-004", "Claims modified after signing", ["MSG-01"], lc, R_READ, "internal", "DENY", ["sig_invalid"],
       lease_tok=tampered)
simple("EG-NEG-005", "Lease from an issuer not on the Trust List", ["TRU-02"], base_lease(iss=ROGUE), R_READ,
       "internal", "DENY", ["issuer_untrusted"], lease_key="rogue")
lc = base_lease()
none_tok = o.b64u(o.jcs({"alg": "none", "typ": "oapp-lease+jwt"})) + "." + o.b64u(o.jcs(lc)) + "."
simple("EG-NEG-006", "Unsigned lease (alg none)", ["MSG-02"], lc, R_READ, "internal", "DENY", ["alg_not_allowed"],
       lease_tok=none_tok)
simple("EG-NEG-007", "Lifetime above the risk-tier maximum", ["LSE-03"], base_lease(rsk="T2", exp=NOW + 840),
       R_READ, "internal", "DENY", ["lease_ttl_excessive"])
bad = base_lease()
bad["unexpected"] = True
simple("EG-NEG-008", "Unknown claim in lease", ["MSG-03"], bad, R_READ, "internal", "DENY", ["malformed"])

# ---------------- negative: possession and replay
lc = base_lease()
lt = sign_lease(lc)
p = pop(lt, R_READ)
vec("EG-NEG-009", "Replayed proof of possession", ["MSG-06", "ENF-03"],
    [step(R_READ, "internal", lt, p, "ALLOW", ["ok"]), step(R_READ, "internal", lt, p, "DENY", ["replay"])],
    statuses(lc))
simple("EG-NEG-010", "Proof signed by a key not bound to the lease (stolen lease)", ["MSG-04"], base_lease(), R_READ,
       "internal", "DENY", ["pop_invalid"], pop_kw={"key": "attacker"})
lc = base_lease()
lt = sign_lease(lc)
other = req("GET", "/cases/999999", "read")
vec("EG-NEG-011", "Proof bound to a different request", ["MSG-05"],
    [step(R_READ, "internal", lt, pop(lt, other), "DENY", ["pop_invalid"])], statuses(lc))
simple("EG-NEG-012", "Proof outside the 60 s window", ["MSG-06"], base_lease(), R_READ, "internal", "DENY",
       ["pop_invalid"], pop_kw={"iat": NOW - 300})

# ---------------- negative: status
simple("EG-NEG-013", "Revoked lease", ["REV-01"], base_lease(), R_READ, "internal", "DENY", ["lease_revoked"],
       st_kw={"lst": "REVOKED"})
simple("EG-NEG-014", "Suspended passport", ["PSP-08"], base_lease(), R_READ, "internal", "DENY",
       ["passport_suspended"], st_kw={"pst": "SUSPENDED"})
simple("EG-NEG-015", "Revoked passport", ["PSP-08"], base_lease(), R_READ, "internal", "DENY", ["passport_revoked"],
       st_kw={"pst": "REVOKED"})
lc = base_lease()
st = statuses(lc)
del st[f"passport|{UAI_A}"]
vec("EG-NEG-016", "Passport status unavailable (fail closed)", ["STS-03"],
    [step(R_READ, "internal", sign_lease(lc), None, "DENY", ["status_unavailable"])], st)
VECTORS[-1]["steps"][0]["pop"] = pop(VECTORS[-1]["steps"][0]["lease"], R_READ)
lc = base_lease()
st = statuses(lc)
st[f"passport|{UAI_A}"] = status_tok("passport", UAI_A, "ACTIVE", PI, pv=3, iat=NOW - 4000, exp=NOW + 100)
vec("EG-NEG-017", "Stale passport status beyond tier freshness", ["STS-02"],
    [step(R_READ, "internal", sign_lease(lc), None, "DENY", ["status_unavailable"])], st)
VECTORS[-1]["steps"][0]["pop"] = pop(VECTORS[-1]["steps"][0]["lease"], R_READ)
simple("EG-NEG-018", "Lease bound to a superseded passport version", ["PSP-06"], base_lease(), R_READ, "internal",
       "DENY", ["passport_version_superseded"], st_kw={"pv": 4})

# ---------------- negative: scope, limits, step-up
simple("EG-NEG-019", "Resource outside Domain of Effect", ["ENF-04"], base_lease(),
       req("GET", "/payments/77", "read"), "internal", "DENY", ["scope_exceeded"])
simple("EG-NEG-020", "Action outside Domain of Effect", ["ENF-04"], base_lease(),
       req("DELETE", "/cases/118734", "delete"), "internal", "DENY", ["scope_exceeded"])
simple("EG-NEG-021", "Data class not granted", ["ENF-04"], base_lease(), req("POST", "/drafts/1", "create", b"{}"),
       "confidential", "DENY", ["scope_exceeded"])
simple("EG-NEG-022", "Prefix confusion: /cases-archive is not under /cases/*", ["LSE-08"], base_lease(),
       req("GET", "/cases-archive/1", "read"), "internal", "DENY", ["scope_exceeded"])
lc = base_lease(lim={"max_calls": 2})
lt = sign_lease(lc)
vec("EG-NEG-023", "Call budget exhausted", ["ENF-05"],
    [step(R_READ, "internal", lt, pop(lt, R_READ), "ALLOW", ["ok"]),
     step(R_READ, "internal", lt, pop(lt, R_READ), "ALLOW", ["ok"]),
     step(R_READ, "internal", lt, pop(lt, R_READ), "DENY", ["limit_exceeded"])], statuses(lc))
simple("EG-NEG-024", "Step-up action without approval", ["ENF-06"], base_lease(), R_APPROVE, "internal", "STEP_UP",
       ["step_up_required"])
lc = base_lease()
lt = sign_lease(lc)
apr_c2 = dict(apr_c, jti=ulid(), lease=lc["jti"], rqh=o.request_hash(req("POST", "/reviews/555", "approve", b"{}")))
apr2 = o.sign("oapp-approval+jwt", apr_c2, K["as"], kid="as-k1")
vec("EG-NEG-025", "Approval issued for a different request", ["ENF-07"],
    [step(R_APPROVE, "internal", lt, pop(lt, R_APPROVE, apr=o.token_hash(apr2)), "DENY", ["approval_invalid"],
          approval=apr2)], statuses(lc))

# ---------------- negative: delegation (simulates a faulty or compromised HOROS issuer)
child_vec("EG-NEG-026", "Child lease widens resource scope", ["DEL-02", "DEL-05"],
          child_lease(doe=[{"resource": f"{API}/*", "actions": ["read"], "data_classes": ["internal"]}]),
          R_CHILD, "internal", "DENY", ["delegation_escalation"])
child_vec("EG-NEG-027", "Child lease outlives parent", ["DEL-03"], child_lease(iat=NOW, nbf=NOW, exp=NOW + 860), R_CHILD, "internal",
          "DENY", ["delegation_escalation"])
child_vec("EG-NEG-028", "Child lease drops required step-up", ["DEL-04"], child_lease(stp=[]), R_CHILD, "internal",
          "DENY", ["delegation_escalation"])
child_vec("EG-NEG-029", "Child lease raises call limit", ["DEL-02"],
          child_lease(lim={"max_calls": 500, "max_concurrency": 1}), R_CHILD, "internal", "DENY",
          ["delegation_escalation"])
p0 = base_lease(**{"del": {"remaining": 0}})
p0t = sign_lease(p0)
c0 = child_lease()
c0["lin"] = {"depth": 1, "root": p0["lin"]["root"], "parent": {"jti": p0["jti"], "lth": o.token_hash(p0t), "sub": AII_A}}
child_vec("EG-NEG-030", "Delegation from a lease that allows none", ["DEL-06"], c0, R_CHILD, "internal", "DENY",
          ["delegation_escalation"], parent_tok=p0t, parent_lc=p0)
child_vec("EG-NEG-031", "Ancestor chain not presented", ["DEL-07"], child_lease(), R_CHILD, "internal", "DENY",
          ["chain_invalid"], chain=[])
child_vec("EG-NEG-032", "Parent lease revoked: cascade to child", ["REV-03"], child_lease(), R_CHILD, "internal",
          "DENY", ["lease_revoked"], parent_status="REVOKED")

# ---------------- evidence vectors
gw_key_jwk = JWK["gw"]


def build_receipts(n=6):
    g = o.Gateway(GW, K["gw"], {e: dict(v) for e, v in TRUST.items()}, {})
    lc = base_lease()
    lt = sign_lease(lc)
    g.status = {("lease", lc["jti"]): status_tok("lease", lc["jti"], "ACTIVE", HI),
                ("passport", UAI_A): status_tok("passport", UAI_A, "ACTIVE", PI, pv=3)}
    for i in range(n):
        r = req("GET", f"/cases/{1000 + i}", "read")
        g.enforce(now=NOW + i, rid=ulid(), req=r, data_class="internal", lease_token=lt, pop_token=pop(lt, r, iat=NOW + i))
    rs = g.receipts
    cp = {"oapp": "0.1", "iss": GW, "chain": "main", "from": 0, "to": n - 1, "head": o.token_hash(rs[-1]),
          "root": "sha-256:" + o.b64u(o.merkle_root([o.hashlib.sha256(t.encode()).digest() for t in rs])), "iat": NOW + n}
    return rs, o.sign("oapp-checkpoint+jwt", cp, K["gw"], kid=f"{GW}#k1")


K_GW_JWK = o.pub_jwk(K["gw"].public_key(), kid=f"{GW}#k1")
rs, cp = build_receipts()
EVIDENCE = [
    {"id": "EV-001", "title": "Intact receipt chain with checkpoint", "requirements": ["EVD-02", "EVD-04"],
     "gateway_keys": [K_GW_JWK], "receipts": rs, "checkpoint": cp, "expect_valid": True},
    {"id": "EV-002", "title": "Deleted receipt detected", "requirements": ["EVD-02"],
     "gateway_keys": [K_GW_JWK], "receipts": rs[:2] + rs[3:], "checkpoint": None, "expect_valid": False},
    {"id": "EV-003", "title": "Altered receipt detected", "requirements": ["EVD-01"],
     "gateway_keys": [K_GW_JWK],
     "receipts": rs[:3] + [rs[3].split(".")[0] + "." + o.b64u(o.jcs(dict(o.parse(rs[3])[1], dec="DENY"))) + "." + rs[3].split(".")[2]] + rs[4:],
     "checkpoint": None, "expect_valid": False},
    {"id": "EV-004", "title": "Checkpoint does not match the presented receipts", "requirements": ["EVD-04"],
     "gateway_keys": [K_GW_JWK], "receipts": rs[:5] + [rs[4]], "checkpoint": cp, "expect_valid": False},
]

# ---------------- narrowing unit vectors
NARROW = [
    {"id": "NAR-001", "parent": f"{API}/cases/*", "child": f"{API}/cases/1", "covers": True},
    {"id": "NAR-002", "parent": f"{API}/cases/*", "child": f"{API}/cases/1/notes/*", "covers": True},
    {"id": "NAR-003", "parent": f"{API}/cases/*", "child": f"{API}/cases/*", "covers": True},
    {"id": "NAR-004", "parent": f"{API}/cases/*", "child": f"{API}/cases", "covers": False},
    {"id": "NAR-005", "parent": f"{API}/cases/*", "child": f"{API}/cases-archive/1", "covers": False},
    {"id": "NAR-006", "parent": f"{API}/cases/1", "child": f"{API}/cases/1/*", "covers": False},
    {"id": "NAR-007", "parent": f"{API}/cases/1", "child": f"{API}/cases/1", "covers": True},
    {"id": "NAR-008", "parent": f"{API}/cases/*", "child": "https://api.example-bank.eu.evil.example/cases/1", "covers": False},
]

out = ROOT / "conformance" / "vectors"
out.mkdir(parents=True, exist_ok=True)
for v in VECTORS:
    (out / f"{v['id']}.json").write_text(json.dumps(v, indent=2))
(out / "evidence.json").write_text(json.dumps(EVIDENCE, indent=2))
(out / "narrowing.json").write_text(json.dumps(NARROW, indent=2))

# ---------------- example objects (decoded claims) for the schema checks and the RFC
ex = ROOT / "spec" / "examples"
passport_sup = {
    "oapp": "0.1", "iss": PI, "sub": UAI_A, "jti": "01JFZ8Q3V6K2M9T4R7W1X5Y0PP", "pv": 3, "tier": "supervisory",
    "iat": NOW - 86400, "nbf": NOW - 86400, "exp": NOW + 86400 * 89,
    "sts": f"{PI}/oapp/v1/passports/{quote(UAI_A, safe=':')}/status", "pdg": "sha-256:" + "A" * 43,
    "identity": {"name": "Payment-exception summariser", "agent_type": "document_assistant", "cohort": "pex-pilot",
                 "model": {"provider": "Example AI Ltd", "name": "example-model", "version": "2026-10",
                           "digest": o.h(b"model-weights-manifest")},
                 "runtime": {"name": "bank-agent-runtime", "version": "1.4.2", "digest": o.h(b"runtime-image")},
                 "instances": {"max_instances": 4, "max_credential_ttl_s": 3600}},
    "accountability": {"operator": {"name": "Example Bank S.A.", "id": "lei:5299000EXAMPLEBANK01"},
                       "legal_entity": {"name": "Example Bank S.A.", "id": "lei:5299000EXAMPLEBANK01"},
                       "jurisdiction": "LU", "contact": {"role": "Head of AI Operations", "uri": "mailto:ai-ops@example-bank.eu"},
                       "restricted_ref": f"{PI}/restricted/{quote(UAI_A, safe=':')}"},
    "scope": {"grants": base_lease()["doe"], "operation_classes": ["read_only", "draft"],
              "ceilings": {"max_calls": 2000, "max_concurrency": 4}, "step_up": ["approve", "send"],
              "delegation": {"max_depth": 1, "to": "same_operator"},
              "purpose": "Summarise payment exceptions for human reviewers. No payment release."},
    "odd": {"jurisdictions": ["LU"], "network_zones": ["bank-internal"], "destinations": [f"{API}/*"],
            "max_instances": 4, "containment": "S1", "conditions": "Business hours only during the pilot"},
    "assurance": {"level": "AL2", "risk_tier": "T1",
                  "evaluations": [{"ref": "https://verifier.example.org/reports/pex-2026-11", "digest": o.h(b"report"),
                                   "kind": "red_team", "verifier": "https://verifier.example.org",
                                   "date": NOW - 86400 * 30, "expires": NOW + 86400 * 150,
                                   "limitations": "English-language documents only"}]},
    "performance": {"ref": f"{PI}/performance/{quote(UAI_A, safe=':')}", "updated": NOW - 3600},
    "swarm": {"cohort": "pex-pilot", "role": "summariser", "channels": [f"{API}/queues/pex/*"]},
    "interaction": {"evidence": "https://evidence.example-bank.eu/chains/main"},
    "anchor": ANCHOR,
}
pdg = o.h(o.jcs({k: v for k, v in passport_sup.items() if k != "pdg"}))
passport_sup["pdg"] = pdg
passport_pub = {k: passport_sup[k] for k in ["oapp", "iss", "sub", "jti", "pv", "iat", "nbf", "exp", "sts", "pdg", "anchor"]}
passport_pub.update(tier="public",
                    identity={"name": passport_sup["identity"]["name"], "agent_type": "document_assistant"},
                    accountability={"operator": passport_sup["accountability"]["operator"], "jurisdiction": "LU"},
                    assurance={"level": "AL2", "risk_tier": "T1"})
bad_pub = copy.deepcopy(passport_pub)
bad_pub["assurance"]["evaluations"] = passport_sup["assurance"]["evaluations"]

examples = {
    "passport.supervisory.json": ("oapp-passport+jwt", passport_sup, True),
    "passport.public.json": ("oapp-passport+jwt", passport_pub, True),
    "passport.public-overdisclosed.invalid.json": ("oapp-passport+jwt", bad_pub, False),
    "lease.root.json": ("oapp-lease+jwt", base_lease(jti="01JG0000000000000000000R01"), True),
    "lease.child.json": ("oapp-lease+jwt", child_lease(jti="01JG0000000000000000000R02"), True),
    "approval.json": ("oapp-approval+jwt", apr_c, True),
    "receipt.json": ("oapp-receipt+jwt", o.parse(rs[0])[1], True),
    "checkpoint.json": ("oapp-checkpoint+jwt", o.parse(cp)[1], True),
}
lease_root = examples["lease.root.json"][1]
examples["instance-credential.json"] = ("oapp-instance+jwt", {
    "oapp": "0.1", "iss": PI, "sub": AII_A, "uai": UAI_A, "pv": 3, "jti": "01JG0000000000000000000C01",
    "iat": NOW - 600, "nbf": NOW - 600, "exp": NOW + 3000, "cnf": {"jkt": o.jkt(JWK["agent-a"])},
    "att": {"kind": "tee", "ref": "https://attest.example-bank.eu/q/01JG0000000000000000000AT1"}}, True)
examples["intent.json"] = ("oapp-intent+jwt", {
    "oapp": "0.1", "iss": "https://workflow.example-bank.eu", "for": UAI_A, "jti": "01JG0000000000000000000N01",
    "iat": NOW - 90, "exp": NOW + 300,
    "task": {"id": "case-2026-118734", "purpose": "Prepare a payment-exception summary for human review",
             "outcome": "Draft summary in /drafts, routed to reviewer queue",
             "constraints": "Read-only on case records; no customer contact"},
    "request": {"grants": lease_root["doe"], "limits": {"max_calls": 50}, "aud": [GW], "max_ttl_s": 900},
    "approver": {"type": "workflow", "id": "wf:payment-exceptions"}}, True)
examples["delegation-request.json"] = ("oapp-delegation+jwt", {
    "oapp": "0.1", "iss": AII_A, "sub": AII_B, "uai": UAI_B, "aud": HI, "jti": "01JG0000000000000000000DR1",
    "iat": NOW - 5, "exp": NOW + 55,
    "parent": {"jti": lease_root["jti"], "lth": o.h(b"parent-lease-jws")},
    "request": {"grants": [{"resource": f"{API}/cases/*", "actions": ["read"], "data_classes": ["internal"]}],
                "limits": {"max_calls": 10}, "aud": [GW], "exp": NOW + 600, "cnf": {"jkt": o.jkt(JWK["agent-b"])}}}, True)
examples["pop.json"] = ("oapp-pop+jwt", o.parse(pop(sign_lease(lease_root), R_READ, jti="01JG0000000000000000000PP1"))[1], True)
examples["status-token.json"] = ("oapp-status+jwt", o.parse(status_tok("passport", UAI_A, "ACTIVE", PI, pv=3))[1], True)
examples["trust-list.json"] = ("oapp-trustlist+jwt", {
    "oapp": "0.1", "iss": "https://trust.example-supervisor.lu", "seq": 42, "iat": NOW - 3600, "exp": NOW + 82800,
    "entries": [
        {"id": PI, "role": "passport_issuer", "jwks_uri": f"{PI}/.well-known/jwks.json",
         "anchor": {"authority": ANCHOR["authority"], "jurisdiction": "LU"}, "internal": True, "max_risk_tier": "T2",
         "policies": ["https://trust.example-supervisor.lu/policies/issuer-v1"], "status": "accepted", "since": NOW - 86400 * 60},
        {"id": HI, "role": "horos_issuer", "jwks_uri": f"{HI}/.well-known/jwks.json",
         "anchor": {"authority": ANCHOR["authority"], "jurisdiction": "LU"}, "internal": True, "max_risk_tier": "T2",
         "status": "accepted", "since": NOW - 86400 * 60},
        {"id": ROGUE, "role": "horos_issuer", "jwks_uri": f"{ROGUE}/.well-known/jwks.json", "status": "distrusted",
         "since": NOW - 86400 * 3}]}, True)
manifest = []
for name, (typ, claims, valid) in examples.items():
    (ex / name).write_text(json.dumps(claims, indent=2))
    manifest.append({"file": name, "typ": typ, "valid": valid})
(ex / "manifest.json").write_text(json.dumps(manifest, indent=2))
(ROOT / "conformance" / "test-keys.jwks.json").write_text(json.dumps({"keys": list(JWK.values()) + [K_GW_JWK]}, indent=2))
print(f"{len(VECTORS)} gateway vectors, {len(EVIDENCE)} evidence vectors, {len(NARROW)} narrowing vectors, {len(examples)} examples")
