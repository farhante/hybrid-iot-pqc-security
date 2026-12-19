#!/usr/bin/env sh
set -eu

# Generate a private local CA and server certificate for the lab broker.
# All outputs are under ignored secrets/pki/; never commit them.
mkdir -p secrets/pki
chmod 700 secrets secrets/pki
cd secrets/pki

if [ -e ca.key ] || [ -e ca.crt ] || [ -e broker.key ] || [ -e broker.crt ]; then
  printf '%s\n' 'Existing PKI files detected. Refusing to overwrite. Back up/remove secrets/pki intentionally first.'
  exit 1
fi

umask 077
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out ca.key

cat > ca-extensions.cnf <<'EOF'
[ca_ext]
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid:always
EOF

openssl req -x509 -new -key ca.key -sha256 -days 3650 \
  -subj '/CN=ABC Smart Energy Lab Local CA' \
  -extfile ca-extensions.cnf -extensions ca_ext -out ca.crt

openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out broker.key
openssl req -new -key broker.key -subj '/CN=broker' -out broker.csr

cat > server-extensions.cnf <<'EOF'
[server_cert]
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=serverAuth
subjectAltName=@alt_names
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid,issuer

[alt_names]
DNS.1=broker
DNS.2=abc-mqtt-broker
IP.1=127.0.0.1
EOF

openssl x509 -req -in broker.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -out broker.crt -days 825 -sha256 -extfile server-extensions.cnf -extensions server_cert

# Broker needs to read its server private key inside its container. The parent
# secrets/pki directory remains owner-only on the host and all files are Git-ignored.
chmod 600 ca.key
chmod 644 ca.crt broker.crt broker.key
rm -f broker.csr

printf '%s\n' 'Local CA and broker certificate created in secrets/pki/.'
printf '%s\n' 'The broker certificate SAN includes DNS:broker and IP:127.0.0.1.'
printf '%s\n' 'CA and private key files are ignored by Git. Keep this PKI local; rotate it if exposed.'
