#!/bin/bash
# Which clients on this box can finish a handshake with a server that ONLY accepts the hybrid post-quantum group?
. "$(dirname "$0")/env.sh"; C=certs/ecdsa-p256; P=44501
$OSSL s_server -accept $P -cert $C.leaf.pem -key $C.leaf.key -cert_chain $C.int.pem -groups X25519MLKEM768 -tls1_3 -www -quiet >/dev/null 2>&1 &
SP=$!; sleep 1
cat $C.root.pem > /tmp/ep044_root.pem
echo "node $(node -v) default: $(node -e "
const tls=require('tls');const s=tls.connect({port:$P,host:'127.0.0.1',servername:'localhost',ca:require('fs').readFileSync('/tmp/ep044_root.pem')},()=>{console.log('OK',s.getEphemeralKeyInfo().name);s.destroy()});s.on('error',e=>console.log('FAIL',e.code||e.message))" 2>&1)"
echo "system python3 $(env -u LD_LIBRARY_PATH python3 -c 'import ssl;print(ssl.OPENSSL_VERSION.split()[1])') default: $(env -u LD_LIBRARY_PATH python3 -c "
import ssl,socket
c=ssl.create_default_context(cafile='/tmp/ep044_root.pem')
try:
  s=c.wrap_socket(socket.create_connection(('127.0.0.1',$P)),server_hostname='localhost');print('OK',s.version())
except Exception as e: print('FAIL',type(e).__name__, str(e)[:80])" 2>&1)"
echo "curl $(env -u LD_LIBRARY_PATH curl --version | head -1 | awk '{print $2, $5}') default: $(env -u LD_LIBRARY_PATH curl -s -o /dev/null -w '%{http_code}' --cacert /tmp/ep044_root.pem --resolve localhost:$P:127.0.0.1 https://localhost:$P/ 2>&1 && echo ' OK' || echo ' FAIL')"
echo "openssl 3.5.9 s_client default: $(echo | $OSSL s_client -connect 127.0.0.1:$P -servername localhost -CAfile /tmp/ep044_root.pem 2>&1 | grep -E 'Negotiated TLS1.3 group|Verify return' | tr '\n' ' ')"
echo "system openssl $(env -u LD_LIBRARY_PATH openssl version | awk '{print $2}') s_client default: $(echo | env -u LD_LIBRARY_PATH openssl s_client -connect 127.0.0.1:$P -servername localhost -CAfile /tmp/ep044_root.pem 2>&1 | grep -E -o 'alert [a-z ]+|Verify return code: [0-9]+ \([a-z]+\)' | head -1)"
kill $SP
