# Public source release notes

- Inputs: Zello-Production-Token-Server-v1.zip, Zello-Voice-Linux-x64-v5.zip, Zello-Voice-Windows-x64-v7.zip.
- Unmodified: both voice.py and token_client.py files, gateway management utility, dependency requirement ranges.
- PHP: corrected private directory to private/zello-private, with corresponding offline test fixture and deployment instructions.
- Added: local Windows dependency installer and optional portable runtime preparation; launcher fallback; Linux initialization of blank settings; sample configs and imports with blank device selections; user guides, MIT notice and ignore rules.
- Privacy: no operational config, private key, client database, signing issuer, gateway credentials, original archives, screenshots, logs or author-specific network references. Text pattern scan passed; review any future changes before publishing.
- Tests: seven offline groups passed on the public tree; PHP syntax, Python AST parsing, Bash syntax and byte equality of original voice/token-client modules checked. Native Windows install/portable helper, real audio and reboot testing remain unverified in this packaging environment. Existing live authentication success is a baseline report, not a new test of the public package.
- Third-party Windows runtime intentionally excluded pending exact binary redistribution compliance. All original project sources included.
