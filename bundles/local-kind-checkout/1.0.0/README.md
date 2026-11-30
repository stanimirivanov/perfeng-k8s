# Local kind checkout bundle 1.0.0

## TL;DR

- The sole Run registry entry admits `checkout-api` for `local-operator` using Contracts `0.13.0`.
- `local-kind-checkout-linux` version `1.0.0` identifies the shared Linux kind profile.
- Environment verifies the node image and topology, then binds the actual cluster UID and Deployment Lock.
- Run `make verify` and `make runtime-registry` before selecting the matching Runtime Input Package.

## Checkout environment

[The descriptor](identities/checkout-environment.json) records the reviewed
[Infrastructure configuration] from [Infrastructure PR #75]. Its `main.tf` and
provider lock match the bytes selected for the approved [Environment #434]
provisioning. PR #75 is the reviewed reference revision. The retained receipt
records the authorized provision and its verified configuration, so the profile
is cited by byte equivalence.

The profile has one control-plane node, one generator worker and one SUT
worker. The node image pins Kubernetes 1.35.0. The fingerprint is SHA-256 over
the descriptor's `cluster` object encoded as UTF-8 compact JSON with
lexicographically sorted object keys and array order preserved. The
`cluster.sha256` field hashes the exact upstream `main.tf` bytes. The registry
records the fingerprint and the distinct SHA-256 of the entire descriptor.
Environment verifies the shared profile on each target and records the target
name, endpoint, live `kube-system` UID and Deployment Lock in its deployment
binding. Any profile change requires a new identity review.

## Checkout selection

The reviewed `checkout-smoke` workload, policy, digest-pinned images, principal
and Job templates come from [the integration bundle 1.0.1]. The shared
`platform-tests` catalogue stays available for identity review. Run admission
comes from the registry's sole `checkout-api` entry. The policy observes
`api.http.duration` p95 against 500 ms and treats missing evidence as
inconclusive.

Every Analysis and reporting container requests 64 MiB of ephemeral storage
and has a 256 MiB limit, which covers each Job's 144 MiB of bounded scratch
volumes. The Jobs inherit the namespace's default ServiceAccount with token
automount disabled. Reporting checks the policy SHA-256 and applies a 1 MiB
size cap. A dedicated ServiceAccount or an exact policy-size contract
requires a separate identity or runtime protocol change.

[Provenance](provenance.json) records the source revision, exact pinned
Control Plane loader and checksums for every deployable and identity file.
Use the corresponding immutable ConfigMaps through the reviewed Environment
selection. Environment supplies external credentials and owns activation.

[Infrastructure configuration]: https://github.com/stanimirivanov/k8s-infrastructure/blob/a9b6eb0e69c6314a7b04c82e5c51f248be09229e/clusters/local-kind/iac-pilot/main.tf
[Infrastructure PR #75]: https://github.com/stanimirivanov/k8s-infrastructure/pull/75
[Environment #434]: https://github.com/stanimirivanov/perfeng-environment/issues/434
[the integration bundle 1.0.1]: ../../local-kind-integration/1.0.1/README.md
