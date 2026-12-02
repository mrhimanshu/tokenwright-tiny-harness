#!/bin/bash
# root -> intermediate -> leaf (CN=localhost), one chain per signature algorithm. Server sends leaf + intermediate.
set -e; . "$(dirname "$0")/env.sh"; mkdir -p certs; cd certs
for alg in EC RSA ML-DSA-44 ML-DSA-65 SLH-DSA-SHA2-128s SLH-DSA-SHA2-128f; do
  case $alg in EC) nk=(-newkey ec -pkeyopt ec_paramgen_curve:P-256); tag=ecdsa-p256;; RSA) nk=(-newkey rsa:2048); tag=rsa-2048;;
    *) nk=(-newkey $alg); tag=$(echo $alg | tr A-Z a-z);; esac
  printf "basicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign,cRLSign\n" > ca.ext
  printf "subjectAltName=DNS:localhost\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n" > leaf.ext
  $OSSL req -x509 "${nk[@]}" -nodes -keyout $tag.root.key -out $tag.root.pem -subj "/CN=Tokenwright Root $tag" -days 30 -addext basicConstraints=critical,CA:TRUE -addext keyUsage=critical,keyCertSign,cRLSign 2>/dev/null
  $OSSL req "${nk[@]}" -nodes -keyout $tag.int.key -out $tag.int.csr -subj "/CN=Tokenwright Intermediate $tag" 2>/dev/null
  $OSSL x509 -req -in $tag.int.csr -CA $tag.root.pem -CAkey $tag.root.key -out $tag.int.pem -days 30 -extfile ca.ext 2>/dev/null
  $OSSL req "${nk[@]}" -nodes -keyout $tag.leaf.key -out $tag.leaf.csr -subj "/CN=localhost" 2>/dev/null
  $OSSL x509 -req -in $tag.leaf.csr -CA $tag.int.pem -CAkey $tag.int.key -out $tag.leaf.pem -days 30 -extfile leaf.ext 2>/dev/null
  $OSSL verify -CAfile $tag.root.pem -untrusted $tag.int.pem $tag.leaf.pem
  echo "$tag leaf DER $($OSSL x509 -in $tag.leaf.pem -outform DER | wc -c) int DER $($OSSL x509 -in $tag.int.pem -outform DER | wc -c)"
done
