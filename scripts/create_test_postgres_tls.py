"""Generate short-lived material for a disposable PostgreSQL fixture."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

destination = Path(sys.argv[1])
destination.mkdir(parents=True, exist_ok=True)
now = datetime.now(timezone.utc)


def issue(name, issuer=None, issuer_key=None):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    cert = (x509.CertificateBuilder().subject_name(subject)
            .issuer_name(issuer.subject if issuer else subject).public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(days=1))
            .add_extension(x509.BasicConstraints(ca=issuer is None, path_length=None), critical=True))
    if issuer:
        cert = cert.add_extension(x509.SubjectAlternativeName([x509.DNSName(name)]), critical=False)
    return cert.sign(issuer_key or key, hashes.SHA256()), key


root, signer = issue('Lessa disposable PostgreSQL test CA')
wrong, _ = issue('Lessa unrelated disposable test CA')
server, key = issue('localhost', root, signer)
for filename, cert in (('ca.crt', root), ('wrong-ca.crt', wrong), ('server.crt', server)):
    (destination / filename).write_bytes(cert.public_bytes(serialization.Encoding.PEM))
key_file = destination / 'server.key'
key_file.touch(mode=0o600, exist_ok=False)
key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()))
