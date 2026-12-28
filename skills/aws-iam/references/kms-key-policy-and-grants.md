# AWS KMS Key Policies, Grants, and Encryption Context

When `Decrypt` fails, separate two questions: is the caller authorized to use this key, and does the request supply the encryption context bound to this ciphertext?

## Check the Authorization Path

- **Key policy**: A [KMS key policy](https://docs.aws.amazon.com/kms/latest/developerguide/key-policy-overview.html) can authorize a same-account role directly or enable the account to delegate permissions through IAM.
- **IAM policy**: An IAM allow is insufficient without that delegation. Limit the role to the required operations and key ARN.
- **Grant**: A [grant](https://docs.aws.amazon.com/kms/latest/developerguide/grants.html) delegates specific operations on one key. Prefer a scoped grant for services that support it over widening the key policy.

A condition restricts only its own statement or grant. Check for other allows and grants that authorize the same operation. An applicable explicit deny still wins.

## Bind Data to an Encryption Context

For symmetric encryption KMS keys, `EncryptionContext` is an optional map of non-secret string pairs. AWS KMS binds it to the ciphertext as additional authenticated data (AAD). Asymmetric and HMAC keys do not support it. [AWS CloudTrail records the context in plaintext](https://docs.aws.amazon.com/kms/latest/developerguide/encrypt_context.html), so exclude secrets and personal data.

For example, an orders service passes `{"App":"AcmeOrders","Stage":"prod"}` to `Encrypt`. Pass exactly those pairs to `Decrypt`. Order does not matter, but changing case, adding a pair, or omitting one breaks the match. With [GenerateDataKey](https://docs.aws.amazon.com/kms/latest/APIReference/API_GenerateDataKey.html), the context binds the encrypted data key, not the application data encrypted locally.

Derive the expected context from trusted application state. A caller-supplied label is not proof of identity or tenant access.

### Require Context in a Policy

This example IAM policy for the orders reader assumes the key policy enables IAM delegation. Replace the example key ARN with the intended key. The statement allows `kms:Decrypt` only with the two pairs above.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "arn:aws:kms:us-east-1:111122223333:key/1234abcd-12ab-34cd-56ef-1234567890ab",
      "Condition": {
        "StringEquals": {
          "kms:EncryptionContext:App": "AcmeOrders",
          "kms:EncryptionContext:Stage": "prod"
        },
        "ForAllValues:StringEquals": {
          "kms:EncryptionContextKeys": ["App", "Stage"]
        }
      }
    }
  ]
}
```

These [AWS KMS condition keys](https://docs.aws.amazon.com/kms/latest/developerguide/conditions-kms.html) work in IAM and key policies:

- `kms:EncryptionContext:<context-key>` is single-valued. `StringEquals` requires the pair and checks the case of the value, not the key name. Do not use set operators on it.
- `kms:EncryptionContextKeys` is multivalued. `ForAllValues:StringEquals` limits the supplied names to `App` and `Stage` with that capitalization. Alone it also matches an absent context, so keep the required pair checks.

For service integrations, check which pairs the service sends. For example, [Amazon CloudWatch Logs](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html) supplies the log group ARN. Use `ArnEquals` on `kms:EncryptionContext:aws:logs:arn` to scope access to one log group instead of requiring `App` and `Stage`.

### Constrain a Grant

For a role's `Decrypt` grant on a symmetric encryption key, choose one [encryption context constraint](https://docs.aws.amazon.com/kms/latest/developerguide/create-grant-overview.html):

- `EncryptionContextEquals` requires the complete set of pairs. For the orders example, use `{"EncryptionContextEquals":{"App":"AcmeOrders","Stage":"prod"}}` as the `Constraints` value.
- `EncryptionContextSubset` requires the listed pairs but permits extras. `{"EncryptionContextSubset":{"App":"AcmeOrders"}}` also admits other stages, so use it only if that broader scope is intended.

Neither constraint relaxes the exact match required to decrypt existing ciphertext. Do not rely on differences in key-name capitalization to separate grants. Context constraints do not restrict `DescribeKey` or `RetireGrant`.

[CreateGrant](https://docs.aws.amazon.com/kms/latest/APIReference/API_CreateGrant.html) accepts exactly one grantee:

- `GranteePrincipal`: an AWS account, IAM user or role, assumed-role session, or federated user. IAM groups, organizations, and organizational units are not grantees.
- `GranteeServicePrincipal`: an AWS service principal, such as `lambda.amazonaws.com`. Set `Constraints.SourceArn` to the specific source resource ARN and supply exactly one of `RetiringPrincipal` or `RetiringServicePrincipal`. An encryption context constraint can supplement `SourceArn`, not replace it.

## Diagnose a Failed Decrypt

- **`AccessDenied`**: Check the runtime principal, action, and key ARN. Compare `requestParameters.encryptionContext` in the [CloudTrail event](https://docs.aws.amazon.com/kms/latest/developerguide/ct-decrypt.html), when present, with the policy conditions and grant constraints. For a service grant, also verify the source resource ARN.
- **[`InvalidCiphertextException`](https://docs.aws.amazon.com/kms/latest/APIReference/API_Decrypt.html)**: Compare the entire context with the original request, including capitalization. If it matches, check that the ciphertext or encrypted data key is intact. Broader permissions cannot repair a mismatch.
