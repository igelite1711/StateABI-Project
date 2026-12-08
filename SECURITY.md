# Security policy

StateABI is experimental and is not qualified for production security or safety
use. See [the audit](docs/AUDIT.md) and
[implementation status](docs/IMPLEMENTATION-STATUS.md) for known limitations.

## Reporting a vulnerability

Do not post exploit details, private data, model weights, KV caches, credentials
or other sensitive artifacts in a public issue or pull request. If GitHub's
private vulnerability reporting is enabled for this repository, use that
channel. Otherwise, contact the repository owner privately through a channel
listed on their GitHub profile before sharing technical details. Do not assume
that a public issue is private.

Reports should include a concise description, affected revision or component,
impact, and a minimal sanitized reproduction where possible. Do not include
third-party or customer data. There is no published response-time commitment or
security support guarantee.

## Scope

The project currently targets local experimental workflows. It does not provide
a hosted service, production authorization, signed certification or a guarantee
that saved inference state is safe to reuse.

