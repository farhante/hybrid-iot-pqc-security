# Security Policy

## Scope

This repository is an educational defensive lab based on simulated smart meters. It is not designed or authorized for testing against real utility systems, production meters, or third-party infrastructure.

## Reporting a vulnerability

Please do not publish credentials, private keys, personal data, or exploit details involving real systems in a public issue. For a vulnerability in this repository, contact the repository maintainer privately through the GitHub profile contact method, if available. Include the affected component, reproducible steps in the isolated lab, impact, and suggested mitigation.

This repository may not have a formal private disclosure channel configured yet. If no private contact method is available, report only a minimal issue without sensitive details and ask for a private channel.

## Lab safety rules

- Use synthetic meter identities, readings, credentials, and keys only.
- Keep testing isolated to systems you own or are explicitly authorized to assess.
- Do not connect lab components to real utility networks or devices.
- Do not commit `.env` files, access tokens, private keys, certificates containing private key material, or real data.
- AI-agent behavior is alert-only by default. Do not add autonomous remediation or device-control privileges without a separate documented risk review.

## Security posture

The project is a prototype. Cryptographic algorithms and configurations are experimental integration choices, and the repository does not claim FIPS validation, production readiness, or suitability for critical infrastructure deployment.
