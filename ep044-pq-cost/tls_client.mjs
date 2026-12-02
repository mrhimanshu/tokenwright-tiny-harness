// Handshake latency loop: node 26 (bundled OpenSSL 3.5.9). args: port group caFile maxN budgetMs
import tls from 'node:tls'; import fs from 'node:fs';
const [port, group, caFile, maxN, budget] = process.argv.slice(2);
const ca = fs.readFileSync(caFile);
function once() {
  return new Promise((res, rej) => {
    const t0 = process.hrtime.bigint();
    const s = tls.connect({ port: +port, host: '127.0.0.1', servername: 'localhost', ca, ecdhCurve: group,
      minVersion: 'TLSv1.3', session: undefined }, () => {
      const ms = Number(process.hrtime.bigint() - t0) / 1e6;
      if (!s.authorized) { rej(new Error('not authorized: ' + s.authorizationError)); return; }
      const info = { ms, group: s.getEphemeralKeyInfo?.()?.name };
      s.destroy(); res(info);
    });
    s.on('error', rej);
  });
}
const out = []; const start = Date.now();
for (let i = 0; i < +maxN && Date.now() - start < +budget; i++) out.push(await once());
console.log(JSON.stringify({ n: out.length, ms: out.map(o => +o.ms.toFixed(3)), negotiated: out[0]?.group }));
