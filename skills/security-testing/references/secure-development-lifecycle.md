# Secure Development Lifecycle

This reference maps the handbook to the [NIST Secure Software Development Framework (SSDF) version 1.1, SP 800-218](https://csrc.nist.gov/pubs/sp/800/218/final). Verify the current SSDF version on the [NIST SSDF project page](https://csrc.nist.gov/Projects/ssdf) before relying on practice IDs.

SSDF consolidates established secure development practice documents, including SAFECode's [Fundamental Practices for Secure Software Development, Third Edition](https://safecode.org/wp-content/uploads/2018/03/SAFECode_Fundamental_Practices_for_Secure_Software_Development_March_2018.pdf) (2018), the BSA Framework for Secure Software, OWASP SAMM, BSIMM, and the Microsoft Security Development Lifecycle. Use SSDF as the primary reference and the source documents for depth.

Use this mapping to plan a secure development program, answer attestation questions, or find which handbook rule or skill owns a practice. It does not replace those owners.

## Practice Map

### Prepare the Organization (PO)

| Practice | Handbook owner | Coverage |
|---|---|---|
| PO.1 Define security requirements for software development | `310-security.mdc`, `316-zero-trust.mdc`, API design skill | Covered |
| PO.2 Implement roles and responsibilities | Independent verification gate in `010-workflow.mdc` (named human approvers, CODEOWNERS) | Partial: organizational roles and training are out of scope |
| PO.3 Implement supporting toolchains | Codebase security audit CI workflow, CI/CD with GitHub Actions skill, dependency pinning in `100-core.mdc` | Covered |
| PO.4 Define and use criteria for software security checks | Codebase security audit gating (block Critical and High) and independent verification release gates | Covered |
| PO.5 Implement and maintain secure environments for software development | `316-zero-trust.mdc`, workload identity skill, CI OIDC in `160-github-actions.mdc`, agent guardrails in `020-agent-audit.mdc` and Cursor hooks | Covered |

### Protect the Software (PS)

| Practice | Handbook owner | Coverage |
|---|---|---|
| PS.1 Protect all forms of code from unauthorized access and tampering | `130-git.mdc` (signed commits, protected branches), `160-github-actions.mdc` (least-privilege tokens, pinned actions) | Covered |
| PS.2 Provide a mechanism for verifying software release integrity | Containers and orchestration skill (image signing), SLSA and Sigstore attestation in `316-zero-trust.mdc` | Covered for container images; other artifact types need project-specific signing |
| PS.3 Archive and protect each software release | SBOM guidance in `316-zero-trust.mdc` | Partial: release archiving and provenance retention are project-specific |

### Produce Well-Secured Software (PW)

| Practice | Handbook owner | Coverage |
|---|---|---|
| PW.1 Design software to meet security requirements and mitigate security risks | Zero Trust skill (threat model template, adversarial architecture review), system design skill | Covered |
| PW.2 Review the software design to verify compliance with security requirements and risk information | Zero Trust reviewer checklist, independent verification skill | Covered |
| PW.4 Reuse existing, well-secured software when feasible instead of duplicating functionality | Dependency rules in `100-core.mdc`, core engineering dependency checklist, SCA in the codebase security audit | Covered (SSDF 1.1 merged PW.3 into PW.4) |
| PW.5 Create source code by adhering to secure coding practices | `310-security.mdc`, language rules and skills, OWASP Top 10 playbook | Covered |
| PW.6 Configure the compilation, interpreter, and build processes to improve executable security | Container hardening in the containers and orchestration skill, language toolchain baselines | Partial: compiler and linker hardening flags are not covered |
| PW.7 Review and analyze human-readable code to identify vulnerabilities | Core engineering code review, codebase security audit (SAST, taint, manual hunting, refute-first validation) | Covered |
| PW.8 Test executable code to identify vulnerabilities | This skill's testing strategies, `300-testing.mdc`, authorized DAST in the codebase security audit | Covered |
| PW.9 Configure software to have secure settings by default | `310-security.mdc`, `100-core.mdc`, sample application guidance in the core engineering skill | Covered |

### Respond to Vulnerabilities (RV)

| Practice | Handbook owner | Coverage |
|---|---|---|
| RV.1 Identify and confirm vulnerabilities on an ongoing basis | Continuous CI scanning and Dependabot in the codebase security audit, plus the intake process below | Covered |
| RV.2 Assess, prioritize, and remediate vulnerabilities | Codebase security audit severity anchors, KEV and EPSS prioritization, plus the response process below | Covered |
| RV.3 Analyze vulnerabilities to identify their root causes | Codebase security audit variant analysis and custom rules | Covered |

## Vulnerability Response and Disclosure

Use this process when a vulnerability is reported or discovered in software you maintain. It aligns with SSDF RV.1 and RV.2 and with [ISO/IEC 29147](https://www.iso.org/standard/72311.html) (disclosure) and [ISO/IEC 30111](https://www.iso.org/standard/69725.html) (handling).

### Intake

- Publish a `SECURITY.md` with a private reporting channel, supported versions, expected response times, and scope. On GitHub, enable private vulnerability reporting. For websites, publish a [`security.txt`](https://www.rfc-editor.org/rfc/rfc9116.html) file.
- Never ask reporters to open public issues. Redirect any public report to the private channel and limit its visibility where the platform allows.

### Triage

- Acknowledge the report within the published time and give the reporter a tracking reference.
- Reproduce the issue safely, following the execution boundary and authorization gates in the codebase security audit skill.
- Assess severity with CVSS plus deployment context, and confirm which supported versions are affected.
- Track the issue privately, for example in a draft repository security advisory with a private fork, not in public issues, pull requests, or commit messages.

### Remediation

- Fix the issue in every supported version, with a regression test.
- Keep public commit messages, pull request titles, and changelogs free of exploit detail until disclosure.
- Run root-cause and variant analysis, and add a detection rule so CI catches recurrences.

### Disclosure

- Agree on a disclosure date with the reporter. Coordinate with downstream consumers when the fix requires their action.
- Request a CVE through a CVE Numbering Authority, such as GitHub for repositories it hosts.
- Publish an advisory with affected and fixed versions, severity, mitigations, and reporter credit.

### Agent Guardrails

- An agent must not open public issues or pull requests, push descriptive commits, or publish advisories that disclose an unfixed vulnerability.
- Creating or publishing an advisory, requesting a CVE, or contacting a reporter are remote mutations that require explicit authorization under `020-agent-audit.mdc`.
