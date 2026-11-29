"""LAN-only legacy-client FTP, with separate read-only and upload roots."""
import hashlib
import hmac
import ipaddress
import json
from pathlib import Path
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.exceptions import AuthenticationFailed
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer

NETWORKS = tuple(ipaddress.ip_network(n) for n in
                 ("192.168.1.0/24", "10.20.0.0/24", "127.0.0.0/8", "172.17.0.1/32"))

class Authorizer(DummyAuthorizer):
    def validate_authentication(self, username, password, handler):
        if username == "anonymous":
            return super().validate_authentication(username, password, handler)
        if username != "a1222":
            raise AuthenticationFailed("Authentication failed.")
        record = json.loads(Path("/run/ftp/auth.json").read_text())
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(record["salt"]), 200000).hex()
        if not hmac.compare_digest(actual, record["hash"]):
            raise AuthenticationFailed("Authentication failed.")

class Handler(FTPHandler):
    banner = "Auzietek A1222 lab file transfer"
    passive_ports = range(30000, 30010)
    masquerade_address = "192.168.1.15"
    permit_foreign_addresses = False
    permit_privileged_ports = False
    timeout = 180
    # Latin-1 filenames and standard LIST/PASV remain usable by legacy clients.
    encoding = "latin-1"
    def on_connect(self):
        address = ipaddress.ip_address(self.remote_ip)
        if not any(address in network for network in NETWORKS):
            self.respond("421 This service is restricted to the lab LAN.")
            self.close_when_done()

if __name__ == "__main__":
    authorizer = Authorizer()
    authorizer.add_anonymous("/data/downloads", perm="elr")
    authorizer.add_user("a1222", "unused", "/data", perm="elr")
    authorizer.override_perm("a1222", "/data/uploads", perm="elradfmw", recursive=True)
    Handler.authorizer = authorizer
    server = FTPServer(("0.0.0.0", 2121), Handler)
    server.max_cons = 16
    server.max_cons_per_ip = 4
    server.serve_forever()
