// Checks the OAPP 0.1 test vectors: schemas, signatures, chain rules, coverage and UAI check code.
// Exits non-zero on any failure. Run: npm test
import { webcrypto as C } from 'node:crypto';
import fs from 'node:fs';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';

const S = C.subtle, enc = new TextEncoder();
const here = p => new URL(p, import.meta.url);
const v = JSON.parse(fs.readFileSync(here('../test-vectors/vectors.json')));
let failed = 0;
const check = (name, ok) => { console.log((ok ? 'pass ' : 'FAIL ') + name); if (!ok) failed++; };

const sha = async s => Buffer.from(await S.digest('SHA-256', enc.encode(s))).toString('base64url');
const imp = j => S.importKey('jwk', j, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['verify']);
const thumb = j => sha(`{"crv":"P-256","kty":"EC","x":"${j.x}","y":"${j.y}"}`);
const part = (t, i) => JSON.parse(Buffer.from(t.split('.')[i], 'base64url'));
async function jws(t, jwk, typ, obj) {
  const [h, p, s] = t.split('.');
  const hdr = part(t, 0);
  const sigOk = await S.verify({ name: 'ECDSA', hash: 'SHA-256' }, await imp(jwk), Buffer.from(s, 'base64url'), enc.encode(h + '.' + p));
  const hdrOk = Object.keys(hdr).sort().join() === 'alg,kid,typ' && hdr.alg === 'ES256' && hdr.typ === typ && hdr.kid === await thumb(jwk);
  const payOk = JSON.stringify(part(t, 1)) === JSON.stringify(obj);
  return sigOk && hdrOk && payOk;
}

// 1. Schemas
const ajv = new Ajv2020({ allErrors: true, strict: false }); addFormats(ajv);
for (const f of fs.readdirSync(here('../schemas'))) ajv.addSchema(JSON.parse(fs.readFileSync(here('../schemas/' + f))));
const valid = (id, o) => ajv.getSchema(`https://oapp.example/schemas/0.1/${id}.schema.json`)(o);
for (const [id, o] of [['passport', v.passport], ['intent', v.intent], ['lease', v.lease], ['lease', v.child], ['status', v.status], ['receipt', v.receipt], ['trust-list', v.trust]])
  check(`schema: ${id}${o === v.child ? ' (derived)' : ''} valid`, valid(id, o));
const bad = { ...v.passport.identity.keys[0].jwk, d: 'x' };
for (const [id, o, why] of [
  ['lease', { ...v.lease, dom: [] }, 'empty domain'],
  ['lease', { ...v.lease, depth: 5 }, 'depth 5'],
  ['passport', { ...v.passport, uai: 'CH-AIP-2026-VD-10406-ILOU' }, 'forbidden check-code letters'],
  ['passport', { ...v.passport, identity: { ...v.passport.identity, keys: [{ ...v.passport.identity.keys[0], jwk: bad }] } }, 'private key member']])
  check(`schema: rejects ${why}`, !valid(id, o));

// 2. Identifiers
const crock = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';
const pre = v.uai.split('-').slice(0, 5).join('-');
const h = Buffer.from(await S.digest('SHA-256', enc.encode(pre)));
const bits = (h[0] << 12) | (h[1] << 4) | (h[2] >> 4);
const code = [15, 10, 5, 0].map(s => crock[(bits >> s) & 31]).join('');
check(`UAI check code ${code}`, v.uai.endsWith('-' + code));
for (const k of Object.keys(v.keys)) check(`kid = RFC 7638 thumbprint (${k})`, v.kids[k] === await thumb(v.keys[k]));

// 3. Signatures, headers and payloads
check('passport JWS', await jws(v.passportJws, v.keys.issuer, 'oapp-passport+jwt', v.passport));
check('status JWS', await jws(v.statusJws, v.keys.issuer, 'oapp-status+jwt', v.status));
check('intent JWS', await jws(v.intentJws, v.keys.operator, 'oapp-intent+jwt', v.intent));
check('root lease JWS', await jws(v.leaseJws, v.keys.horos, 'horos-lease+jwt', v.lease));
check('derived lease JWS, signed by parent holder', await jws(v.childJws, v.keys.agent_i01, 'horos-lease+jwt', v.child));
check('receipt JWS', await jws(v.receiptJws, v.keys.gateway, 'oapp-receipt+jwt', v.receipt));

// 4. Chain rules (section 8)
const covers = (P, c) => (P.res === c.res || (P.res.endsWith('.*') && c.res.startsWith(P.res.slice(0, -1))))
  && c.ops.every(o => P.ops.includes(o) || P.ops.includes('*'))
  && (!P.data_classes || (c.data_classes && c.data_classes.every(d => P.data_classes.includes(d))));
const within = (Pd, Cd) => Cd.every(c => Pd.some(P => covers(P, c)));
check('root cnf.jkt = agent i-01 key', v.lease.cnf.jkt === v.kids.agent_i01);
check('derived cnf.jkt = agent i-02 key', v.child.cnf.jkt === v.kids.agent_i02);
check('derived prn = SHA-256 of parent JWS', v.child.prn === await sha(v.leaseJws));
check('derived depth = parent + 1', v.child.depth === v.lease.depth + 1);
check('derived exp <= parent exp', v.child.exp <= v.lease.exp);
check('lease dom within passport authorisation', within(v.passport.authorisation.grants, v.lease.dom));
check('lease dom within passport ODD', within(v.passport.odd.grants, v.lease.dom));
check('derived dom within parent dom', within(v.lease.dom, v.child.dom));
check('lease within 300 s banking S2 ceiling', v.lease.exp - v.lease.nbf <= 300);
check('status token lifetime <= 60 s', v.status.exp - v.status.iat <= 60);

// 5. Request signature and receipt
check('RFC 9421 signature verifies', await S.verify({ name: 'ECDSA', hash: 'SHA-256' }, await imp(v.keys.agent_i01), Buffer.from(v.pop.signature, 'base64'), enc.encode(v.pop.base)));
check('signature base carries the root lease', v.pop.base.includes(`"horos-lease": ${v.leaseJws}\n`));
check('receipt req = SHA-256 of signature base', v.receipt.req === await sha(v.pop.base));
check('receipt lease_hash = SHA-256 of root lease', v.receipt.lease_hash === await sha(v.leaseJws));

console.log(failed ? `\n${failed} check(s) failed` : '\nAll checks passed');
process.exit(failed ? 1 : 0);
