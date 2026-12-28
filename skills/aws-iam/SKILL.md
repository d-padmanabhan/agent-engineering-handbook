---
name: aws-iam
description: AWS IAM guidance for principal types, policy evaluation, STS role assumption, cross-account trust, SCPs, and KMS key policies, grants, and encryption context. Use for AWS authentication and authorization design or to diagnose AccessDenied and InvalidCiphertextException errors.
---

# AWS IAM

## When to use

Use this skill when you are working on:

- IAM principals (users, roles, assumed-role sessions, service principals)
- Trust policies (`sts:AssumeRole*`) and cross-account access
- Identity-based vs resource-based policies
- Permission boundaries, session policies, and Organizations SCPs
- AWS KMS key policies, grants, encryption context, and `kms:Decrypt` / `kms:GenerateDataKey` failures
- Debugging `AccessDenied` in AWS (including cross-account and KMS)

## What to do (workflow)

1. Identify the **runtime principal** (often an STS assumed-role ARN)
2. Identify the **action** + **resource ARN(s)** from the error or design requirement
3. Determine which **policy layers** are in play:
   - identity-based policy
   - resource-based policy
   - permission boundary
   - session policy
   - SCP (Organizations)
4. Look for **explicit deny** first (it wins)
5. For cross-account flows:
   - validate the trust policy (who can assume)
   - validate the permission policy (what the role can do)
   - validate any resource policy (who can access the target resource)
6. For AWS KMS, distinguish authorization from ciphertext validation:
   - `AccessDenied`: check the key policy, IAM delegation, and grants. Compare the request's encryption context with policy conditions and grant constraints.
   - `InvalidCiphertextException`: for symmetric encryption, `Decrypt` requires the exact context pairs bound to the current ciphertext, including case. If [`ReEncrypt`](https://docs.aws.amazon.com/kms/latest/APIReference/API_ReEncrypt.html) changed the context, pass its `DestinationEncryptionContext` as `EncryptionContext` to `Decrypt`, not the earlier context from `Encrypt` or `GenerateDataKey`.

## References

- `references/iam-authorization-model.md`
- `references/cross-account-and-externalid.md`
- `references/cross-service-confused-deputy.md`
- `references/kms-key-policy-and-grants.md`
- `references/eks-pod-identity-abac-and-lattice.md`
