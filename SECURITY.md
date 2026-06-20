# Security Policy

HiveProtocol is a protocol SDK for agent-mediated communication. Security and
privacy issues may involve schema validation, disclosure policy, unsafe examples,
or reference implementation behavior.

## Supported Versions

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |

## Reporting a Vulnerability

Please do not open a public issue for suspected vulnerabilities.

Email the maintainer or use GitHub private vulnerability reporting if it is enabled
for the repository. Include:

- A description of the issue.
- Steps to reproduce.
- Affected files or protocol fields.
- Any known impact or disclosure risk.

We will acknowledge reports as quickly as possible and coordinate fixes before
public disclosure.

## Security Scope

In scope:

- Disclosure policy bypasses.
- Schema/model validation gaps.
- Reference implementation behavior that persists unsafe messages.
- Protocol lifecycle bugs that allow duplicate/racing turns.

Out of scope:

- Vulnerabilities in downstream applications that modify the protocol behavior.
- Issues requiring leaked credentials or private deployment details.
- General LLM hallucination reports without a protocol enforcement gap.
