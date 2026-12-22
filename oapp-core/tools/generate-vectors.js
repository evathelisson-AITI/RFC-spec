import { webcrypto as C } from 'node:crypto';
import fs from 'node:fs';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
const S = C.subtle, enc = new TextEncoder();
const b64u = b => Buffer.from(b).toString('base64url');
const sha = async s => b64u(await S.digest('SHA-256', typeof s === 'string' ? enc.encode(s) : s));
const CROCK = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';
async function checkCode(prefix) { const h = new Uint8Array(await S.digest('SHA-256', enc.encode(prefix))); let bits = (h[0] << 12) | (h[1] << 4) | (h[2] >> 4); let s = ''; for (let i = 3; i >= 0; i--) s += CROCK[(bits >> (5 * i)) & 31]; return s; }
async function uai(region, year, cc, serial) { const p = `${region}-AIP-${year}-${cc}-${serial}`; return `${p}-${await checkCode(p)}`; }
async function key() { const kp = await S.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']); const j = await S.exportKey('jwk', kp.publicKey); const jwk = { kty: 'EC', crv: 'P-256', x: j.x, y: j.y }; const kid = await sha(`{"crv":"P-256","kty":"EC","x":"${j.x}","y":"${j.y}"}`); return { priv: kp.privateKey, jwk, kid }; }
async function jws(typ, kid, payload, k) { const h = b64u(enc.encode(JSON.stringify({ alg: 'ES256', typ, kid }))), p = b64u(enc.encode(JSON.stringify(payload))); const sig = await S.sign({ name: 'ECDSA', hash: 'SHA-256' }, k.priv, enc.encode(h + '.' + p)); return `${h}.${p}.${b64u(sig)}`; }
const T = 1797811200; // 2026-12-20T00:00:00Z
const [issuerK, horosK, operatorK, agentK, childK, gwK] = await Promise.all([1,2,3,4,5,6].map(key));
const U = await uai('CH', 2026, 'VD', '10406');
const passport = {
  oapp: 'passport/0.1', uai: U, version: 3, status: 'ACTIVE', issued_at: T, valid_until: T + 180 * 86400,
  issuer: { id: 'https://registry.example.ch/oapp', kid: issuerK.kid },
  identity: { name: 'Payment-exception summariser', agent_type: 'document-analyst', instance_model: 'cohort', max_instances: 2,
    keys: [{ kid: agentK.kid, jwk: agentK.jwk, use: 'oapp-pop', instance: 'i-01', hardware_backed: true }, { kid: childK.kid, jwk: childK.jwk, use: 'oapp-pop', instance: 'i-02', hardware_backed: true }],
    model: { provider: 'Example model provider', name: 'general-l', version: '5.1', digest: 'sha-256:' + await sha('model-weights-demo') }, runtime: { name: 'sandbox-runtime 2.3' } },
  accountability: { operator: { name: 'Demo Bank (fictional)', legal_id: 'CHE-000.000.000', keys: [{ kid: operatorK.kid, jwk: operatorK.jwk }] }, jurisdiction: 'CH-VD', accountable_role: 'Head of Payment Operations', contact: 'agents@bank.example' },
  authorisation: { purpose: 'Read approved policies and case records; draft payment-exception summaries for human review', prohibited: ['release or modify payments', 'contact clients'],
    grants: [{ res: 'docs.policies', ops: ['read'], data_classes: ['internal'] }, { res: 'cases.payment_exceptions', ops: ['read'], data_classes: ['confidential', 'client_identifying'] }, { res: 'cases.summaries', ops: ['create', 'update', 'submit'] }],
    step_up: [{ res: 'cases.summaries', ops: ['submit'] }], delegation: { allowed: true, max_depth: 1, max_children: 2 } },
  odd: { grants: [{ res: 'docs.policies', ops: ['read'] }, { res: 'cases.payment_exceptions', ops: ['read'] }, { res: 'cases.summaries', ops: ['create', 'update', 'submit'] }], jurisdictions: ['CH'], network_zones: ['agents-payments-sandbox'], containment: 'S2', valid_from: T, valid_until: T + 90 * 86400, approved_by: 'https://risk.bank.example/odd-board', out_of_domain: 'deny' },
  assurance: [{ type: 'red_team', ref: 'https://verifier.example/reports/2026-118', verifier: 'https://verifier.example', level: 'substantial', issued_at: T - 10 * 86400, expires_at: T + 170 * 86400, limitations: 'Tested on synthetic cases only' }],
  swarm: { role: 'orchestrator', cohort: 'payex-pilot' },
  disclosure: { identity: ['pub', 'cpt', 'dep', 'int', 'aut'], accountability: ['pub', 'cpt', 'dep', 'aut'], authorisation: ['cpt', 'dep', 'aut'], odd: ['cpt', 'dep', 'aut'], assurance: ['dep', 'aut'], swarm: ['int', 'aut'] }
};
const intent = { oapp: 'intent/0.1', task_id: 'CASE-2026-00417', purpose: 'Summarise payment exception for reviewer', outcome: 'Draft summary saved to case', constraints: ['read-only on source records'], originator: 'https://workflow.bank.example/payex', subject: U, iat: T + 60, exp: T + 960 };
const intentJws = await jws('oapp-intent+jwt', operatorK.kid, intent, operatorK);
const lease = { oapp: 'lease/0.1', jti: 'kq3w7c1Zr8YpL0aN2vT5bQ', iss: 'https://horos.bank.example', sub: `${U}/i-01`, cnf: { jkt: agentK.kid }, lin: [{ by: 'https://workflow.bank.example/payex' }], depth: 0, aud: ['https://gw.bank.example/agents'],
  dom: [{ res: 'cases.payment_exceptions', ops: ['read'], data_classes: ['confidential', 'client_identifying'] }, { res: 'cases.summaries', ops: ['create', 'update'] }], iat: T + 61, nbf: T + 61, exp: T + 361,
  anc: { jur: 'CH-VD', basis: 'Internal directive AI-07 (demo)', policy: 'oapp-banking-pilot', policy_version: '0.1' }, int: intentJws,
  cns: { max_uses: 50, rate: { n: 10, per_s: 60 }, concurrency: 1, step_up: [{ res: 'cases.summaries', ops: ['submit'] }] }, sts: { pv: 3, status_uri: `https://registry.example.ch/oapp/passports/${U}/status`, containment: 'S2' } };
const leaseJws = await jws('horos-lease+jwt', horosK.kid, lease, horosK);
const child = { ...lease, jti: 'Z9mQ4tW2xR7kB1cN0pL8sA', iss: `${U}/i-01`, sub: `${U}/i-02`, cnf: { jkt: childK.kid }, lin: [{ by: 'https://workflow.bank.example/payex' }, { by: `${U}/i-01`, lease: await sha(leaseJws) }], prn: await sha(leaseJws), depth: 1,
  dom: [{ res: 'cases.payment_exceptions', ops: ['read'], data_classes: ['confidential'] }], iat: T + 70, nbf: T + 70, exp: T + 250, cns: { max_uses: 20, rate: { n: 5, per_s: 60 }, concurrency: 1 } };
const childJws = await jws('horos-lease+jwt', agentK.kid, child, agentK);
const status = { oapp: 'status/0.1', uai: U, pv: 3, status: 'ACTIVE', model_digest: passport.identity.model.digest, keys: [agentK.kid, childK.kid], revoked_leases: [], iat: T + 55, exp: T + 115 };
const statusJws = await jws('oapp-status+jwt', issuerK.kid, status, issuerK);
const passportJws = await jws('oapp-passport+jwt', issuerK.kid, passport, issuerK);
// PoP: RFC 9421 signature base (PS-1, PS-2)
const chain = leaseJws, lh = await sha(chain);
const mdig = passport.identity.model.digest;
const sigParams = `("@method" "@target-uri" "horos-lease" "agent-model-digest");created=${T + 100};nonce="b3k2pQ9xZ1mT4vR8";keyid="${agentK.kid}";alg="ecdsa-p256-sha256";tag="oapp"`;
const base = `"@method": GET\n"@target-uri": https://gw.bank.example/agents/cases/payment_exceptions/CASE-2026-00417\n"horos-lease": ${chain}\n"agent-model-digest": ${mdig}\n"@signature-params": ${sigParams}`;
const popSig = Buffer.from(await S.sign({ name: 'ECDSA', hash: 'SHA-256' }, agentK.priv, enc.encode(base))).toString('base64');
const cdig = null;
const receipt = { oapp: 'receipt/0.1', rid: 'r_7Hk2mP9qW4zX1cV8bN3d', seq: 41, prev: await sha('receipt-40-demo'), ts: T + 100, gw: 'https://gw.bank.example/agents', uai: U, iid: `${U}/i-01`, pv: 3, lease: lease.jti, lease_hash: lh, action: { res: 'cases.payment_exceptions', op: 'read' }, req: await sha(base), decision: 'ALLOW', reason: 'ok', policy: { id: 'oapp-banking-pilot', version: '0.1' } };
const receiptJws = await jws('oapp-receipt+jwt', gwK.kid, receipt, gwK);
const trust = { oapp: 'trust-list/0.1', publisher: 'https://trust.bank.example', seq: 12, issued_at: T, next_update: T + 3600,
  entities: [
    { id: 'https://registry.example.ch/oapp', roles: ['passport_issuer', 'registry'], keys: [{ kid: issuerK.kid, jwk: issuerK.jwk }], jurisdictions: ['CH'], profiles: ['oapp-banking-pilot'], max_assurance: 'substantial', status_endpoint: 'https://registry.example.ch/oapp/passports', accredited_by: 'https://trust.bank.example', accredited_until: T + 365 * 86400 },
    { id: 'https://horos.bank.example', roles: ['horos_issuer'], keys: [{ kid: horosK.kid, jwk: horosK.jwk }], jurisdictions: ['CH-VD'], profiles: ['oapp-banking-pilot'], accredited_by: 'https://trust.bank.example', accredited_until: T + 365 * 86400 },
    { id: 'https://gw.bank.example/agents', roles: ['gateway'], keys: [{ kid: gwK.kid, jwk: gwK.jwk }], jurisdictions: ['CH-VD'], accredited_by: 'https://trust.bank.example', accredited_until: T + 365 * 86400 }],
  distrust: [] };
// coverage (section 8.2)
const resCov=(P,c)=>P.res===c.res||(P.res.endsWith('.*')&&c.res.startsWith(P.res.slice(0,-1)));
const covers=(P,c)=>resCov(P,c)&&c.ops.every(o=>P.ops.includes(o)||P.ops.includes('*'))&&(!P.data_classes||(c.data_classes&&c.data_classes.every(d=>P.data_classes.includes(d))));
const dcov=(Pd,Cd)=>Cd.every(c=>Pd.some(P=>covers(P,c)));
console.log('coverage lease<=authorisation',dcov(passport.authorisation.grants,lease.dom),'lease<=odd',dcov(passport.odd.grants,lease.dom),'child<=lease',dcov(lease.dom,child.dom),'action covered',dcov(child.dom,[{res:'cases.payment_exceptions',ops:['read'],data_classes:['confidential']}]));
// validate
const ajv = new Ajv2020({ allErrors: true, strict: false }); addFormats(ajv);
for (const f of fs.readdirSync(new URL('../schemas', import.meta.url))) ajv.addSchema(JSON.parse(fs.readFileSync(new URL('../schemas/' + f, import.meta.url))));
const V = (id, o) => { const v = ajv.getSchema(`https://oapp.example/schemas/0.1/${id}.schema.json`); const ok = v(o); console.log(id.padEnd(11), ok ? 'valid' : 'INVALID ' + JSON.stringify(v.errors, null, 1)); return ok; };
V('passport', passport); V('intent', intent); V('lease', lease); V('lease', child); V('status', status); V('receipt', receipt); V('trust-list', trust);
// negative schema checks
const neg = [['lease', { ...lease, dom: [] }, 'empty domain'], ['lease', { ...lease, depth: 5 }, 'depth 5'], ['passport', { ...passport, uai: 'CH-AIP-2026-VD-10406-ILOU' }, 'bad check alphabet'], ['passport', { ...passport, identity: { ...passport.identity, keys: [{ ...passport.identity.keys[0], jwk: { ...agentK.jwk, d: 'secret' } }] } }, 'private key in passport']];
for (const [id, o, why] of neg) { const v = ajv.getSchema(`https://oapp.example/schemas/0.1/${id}.schema.json`); console.log('negative', why.padEnd(24), v(o) ? 'ACCEPTED (bad)' : 'rejected'); }
fs.writeFileSync(new URL('../test-vectors/vectors.json', import.meta.url), JSON.stringify({ keys: { issuer: issuerK.jwk, horos: horosK.jwk, operator: operatorK.jwk, agent_i01: agentK.jwk, agent_i02: childK.jwk, gateway: gwK.jwk }, kids: { issuer: issuerK.kid, horos: horosK.kid, operator: operatorK.kid, agent_i01: agentK.kid, agent_i02: childK.kid, gateway: gwK.kid }, uai: U, passport, passportJws, intent, intentJws, lease, leaseJws, child, childJws, status, statusJws, receipt, receiptJws, trust, pop: { base, signature: popSig, signatureInput: `oapp=${sigParams}` } }, null, 2));
// verify one signature path
const pub = await S.importKey('jwk', agentK.jwk, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['verify']);
console.log('pop verifies', await S.verify({ name: 'ECDSA', hash: 'SHA-256' }, pub, Buffer.from(popSig, 'base64'), enc.encode(base)));
console.log('UAI', U);
