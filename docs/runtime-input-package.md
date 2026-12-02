# Staged non-secret control-plane runtime input package

## TL;DR

- For the named-user checkout demo, select the exact chart and package revisions in the [1.1.0 release handoff](#named-user-checkout-package-110).
- `packages/runtime-inputs/local-kind-checkout-1.0.0` is the Linux checkout-only candidate for the #434 review.
- `packages/runtime-inputs/local-kind-integration-1.0.0` renders the two existing immutable non-secret ConfigMaps.
- The new 1.0.1 package is prepared for the rebuilt cluster; downstream environment selection requires a separate review.
- It retains the current content-addressed names and exact registry mount bytes; Secrets remain external.
- Run the offline render and repository gates before reviewing a future environment selection.

## Checkout-only package 1.0.0

[The package](../packages/runtime-inputs/local-kind-checkout-1.0.0/kustomization.yaml)
renders two immutable ConfigMaps in `perf-platform`. Use the source and package
pins from [Packaging #74] and verify each against [ADR 0005].

| Selection | Pin |
|:--|:--|
| Bundle | [`local-kind-checkout` 1.0.0](../bundles/local-kind-checkout/1.0.0/README.md) |
| Bundle-bearing revision | `9d2c153608ce19552ada82291dd7c74cc118e44f` |
| Argo CD package | `packages/runtime-inputs/local-kind-checkout-1.0.0` at the package-bearing revision recorded in the #74 review handoff |
| Control-plane chart | `charts/control-plane` 0.4.0 at the selected package-bearing revision |
| Runtime ConfigMap | `perfeng-control-plane-runtime-315a2eede8ff` with the reviewed 34 process settings |
| Registry ConfigMap | `perfeng-runtime-registry-dc50bed2238f` with five exact bundle files |
| Runtime ConfigMap data SHA-256 | `315a2eede8ffd1d3ea85c55657ad658b6decf7cbec87029b7b6e1b0b6e6e55db` |
| Registry ConfigMap data SHA-256 | `dc50bed2238fc73a92bc8dba37a0ca6451c33504773fb7ab9443bf5fc54bb9ac` |
| Registry SHA-256 | `53f6716ea157a536b655c1b6170a189fa3b4e94a23fba01f403e2d2a05c548dd` |
| Bundle checksum closure | [`provenance.json`](../bundles/local-kind-checkout/1.0.0/provenance.json) SHA-256 `3a7a16cd1aea473de698c16e96654002040628387ed17e10eac6c11dcc8e28a2` |
| Contracts | `0.13.0` |
| Checkout environment | `local-kind-checkout-linux` 1.0.0 |
| Descriptor SHA-256 | `adc1fb60f6ef1f64f62084cb4bc902fefa468226f6b1f9616fd700a0ac9a3024` |
| Profile fingerprint | `dbf7130efe97be5235cc1f786843ec2f2d6de15ddbc87c94cc972078ebca542d` |
| Checkout policy | `checkout-api` 1.0.0, SHA-256 `e64925fbc0c95880be672687c123a182917d129bc472edff07cac3e1f699abf1` |

Both ConfigMaps carry the bundle-bearing revision in
`perfeng.io/deployment-revision`. Keep that commit and the package-bearing
commit reachable in the reviewed branch history. Select the package-bearing
revision in Argo CD. Render the chart with the two ConfigMap names and the
runtime, authentication and image-pull Secret references supplied by
Environment. The `registryItems` values project exactly these files.

| ConfigMap key | Mounted path under `/etc/perfeng/registry` |
|:--|:--|
| `registry.json` | `registry.json` |
| `jobs--analysis.yaml` | `jobs/analysis.yaml` |
| `jobs--checkout.json` | `jobs/checkout.json` |
| `jobs--reporting.yaml` | `jobs/reporting.yaml` |
| `policies--checkout-smoke.json` | `policies/checkout-smoke.json` |

| Image role | Immutable image |
|:--|:--|
| kind node | `kindest/node:v1.35.0@sha256:452d707d4862f52530247495d180205e029056831160e22870e37e3f6c1ac31f` |
| Checkout candidate | `docker.io/library/python@sha256:782412e85d0f0984994c290652577d4018aff08145c85b262bb63dc0c7522254` |
| k6 runner | `ghcr.io/stanimirivanov/perfeng-k6@sha256:f40f15780dd4eb8124a327c5d7a051848276494bec77f2c18590520be5c5c962` |
| Analysis and reporting | `ghcr.io/stanimirivanov/perfeng-analysis@sha256:450de3e28fe4b61627d49e053549c94e7f0a6bb4dc3df8d53bbabe5474f02ed9` |
| Job transfer | `amazon/aws-cli:2.36.37@sha256:be6228bd99b4b0b9787543952aebfe93c66b5503121b68a724647c523c957a9d` |

```sh
kubectl kustomize packages/runtime-inputs/local-kind-checkout-1.0.0
make verify
make runtime-registry
```

The offline suite checks ConfigMap hashes and exact file bytes and projects
all five files through the Helm chart. Environment reviews the exact
Deployment Lock and binds it to the live cluster before activation.
Control Plane verifies the mounted inputs with its selected release and
rehearses the integrated checkout selection on a disposable target.

## Named-user checkout package 1.1.0

Select the [checkout Runtime Input Package] and [checkout Runtime Registry Bundle]
for the named-user demo at the exact package-bearing commit below. The same
chart and mounted bytes were used in the Control Plane #384 live qualification.
[Packaging #76] · [Control Plane #384 qualification receipt]

### Immutable source and deployment pins

| Selection | Pin |
|:--|:--|
| Packaging repository | `https://github.com/stanimirivanov/perfeng-k8s` |
| Deployment revision | [`8678185529e58226663d6d253b19c9423fed6e4e`][Checkout deployment commit] |
| Chart | `charts/control-plane` 0.5.0, Git tree `f2c96508dc6f8fcc148a25bc78059118bb1f98d3` |
| Bundle | `bundles/local-kind-checkout/1.1.0`, Git tree `e71b6d8d28637dc09ea8853ffba19a1c0567c500` |
| Runtime package | `packages/runtime-inputs/local-kind-checkout-1.1.0`, Git tree `80ff0bc1852d56000a3bff72d8f0412a0fbc73f8` |
| Bundle-bearing provenance revision | `4bea55410b473524f842d55ba3944c484a935f39` |
| Bundle provenance SHA-256 | [`provenance.json`][Checkout provenance], `d493361fa7ee88575cb23d43c75f7880cf5291fb3fb51f4459d2738cea2dbe48` |
| Registry manifest SHA-256 | `3177f8c8dd425386bd4673c925f71045b4cf761629f61b36e0fd4345f7e80b26` |
| Control Plane source | `1d031b227fd3828f910406e42e50c7986a0023b5` |
| Control Plane image | `ghcr.io/stanimirivanov/perfeng-control-plane@sha256:2eecee71078c1071eefcc48288f242701062dff5ed2c06b2d94548348c8a7bc7` (`linux/amd64`) |

The bundle provenance lists SHA-256 for all ten registry members and identifies
the original checkout 1.0.0 source and the selected Control Plane validator
source. The provenance revision is an ancestor of the deployment revision.
Keep the remote `refs/heads/qualification/checkout-384` branch at the exact
deployment revision if PR #77 is squash-merged or rebased. A merge that
preserves both commits in the target branch history also keeps the pins
reachable after the PR branch is deleted. Before downstream selection, fetch
the retained qualification ref or the merged target branch and use
`git merge-base --is-ancestor` to verify that both pinned revisions are
reachable from it. Pin the deployment revision when selecting the chart and
package. [Checkout provenance]

| Contract surface | Bundle, API and source pin |
|:--|:--|
| Registry entries and checkout producers | Contracts 0.13.0, `badd9206a88a48042dda54a25c6e362088d23858` |
| CreateRun and Run snapshots | Contracts 0.21.0, Run API 0.4.0, `143daa58774d8807f1745f8410ccab8b610170a0` |
| Named-reader operations | Contracts 0.30.0, Run API 0.7.0, `22d2638d4983abafe845d63a228e523bd30d2e00` |

The registry selects the `checkout-api` smoke entry with policy 1.0.0
(`e64925fbc0c95880be672687c123a182917d129bc472edff07cac3e1f699abf1`),
workload `checkout-smoke` 1.0.0, catalogue `platform-tests` 1.2.0 and
environment `local-kind-checkout-linux` 1.1.0. The entry allows
`perfeng:named-checkout` and `local-operator`. It reuses the kind node,
checkout candidate, k6, analysis/reporting and transfer image digests listed
for 1.0.0 above, with k6 2.2.0 at source
`a916ef3bcbfe9337504bdba6ddddcafe46f32b81` and perfeng-analysis 0.8.1 at
source `4eba58456f9b8dd3e75e2e986da60db51b13fb99`. [Checkout Runtime Registry Bundle]

### Rendered resources

Render the package with `kubectl kustomize packages/runtime-inputs/local-kind-checkout-1.1.0`.
It produces two immutable ConfigMaps in `perf-platform`, labeled
`app.kubernetes.io/managed-by: perfeng-environment` and annotated
`perfeng.io/deployment-revision: 4bea55410b473524f842d55ba3944c484a935f39`.

| ConfigMap | SHA-256 of sorted compact JSON of its complete data map |
|:--|:--|
| `perfeng-control-plane-runtime-315a2eede8ff` | `315a2eede8ffd1d3ea85c55657ad658b6decf7cbec87029b7b6e1b0b6e6e55db` |
| `perfeng-runtime-registry-d6419600a209` | `d6419600a209b115d28b13435a0638fac6603b5b7c2d0e79bfe213ac9e794ef3` |

Use these names for `runtimeConfigMap` and `registryConfigMap` and the same
five `registryItems` mappings listed for 1.0.0 above. Use the qualified image
digest, release name `control-plane`, release namespace `perf-platform` and
`executionNamespace: perf-generators`. Helm renders the `control-plane`
Deployment, Service and ServiceAccount in `perf-platform` and the
`control-plane-job-controller` Role and RoleBinding in `perf-generators`.
The binding grants the ServiceAccount the scoped Job and Pod permissions used
for checkout. The registry has one checkout entry, and the graph excludes a
benchmark dispatcher and its authority.

Set `namedCheckoutSecret` to the Environment-managed Secret containing
`config.json` and the issuer `ca.pem`, and `postgresTrustConfigMap` to the
Environment-managed ConfigMap containing the PostgreSQL `ca.pem`. Helm
mounts them read-only at `/etc/perfeng/named-checkout` and
`/etc/perfeng/postgres-trust`, respectively. Environment supplies the runtime
DSN with `sslmode=verify-full` and the separate runtime, authentication and
image-pull Secret references. Run `helm lint --strict` and `helm template`
with the same selection before reviewing the Deployment Lock.

### Qualification and downstream selection

`make runtime-registry` checks the candidate alongside historical bundles
with the repository-pinned Control Plane source validator. The qualified
image's runtime loader accepted the five rendered files, the
candidate bundle, eight historical bundles and the repository fixture. The
loader refused a missing policy reference. The provenance checksum gate
refused a policy byte change even when the changed file still parsed.

On the disposable checkout target, named machine admission returned HTTP
`201` and the Run reached `COMPLETED`. The named reader received HTTP `200`
for Run detail, the artifact list and the original Analysis Report, whose
bytes matched the registered SHA-256. An unrelated reader received `404`
on all three endpoints. After the grant was revoked, the first report request
with the same unexpired token and the later Run detail and artifact list
requests all returned `404`. [Control Plane #384 qualification receipt]

Environment owns the Deployment Lock, local trust, routes, credentials,
Service grants and activation. For its independent review, retrieve the
exact revision, compare the pinned Git trees and provenance hashes, then
render and compare the ConfigMap data and chart references before binding
the lock to the target. [Environment #439]

## Requalified package 1.0.1

[local-kind-integration-1.0.1](../packages/runtime-inputs/local-kind-integration-1.0.1/kustomization.yaml)
contains the exact mounted files from [bundle 1.0.1](../bundles/local-kind-integration/1.0.1/README.md).
It retains the 34 process-policy values and runtime ConfigMap name
`perfeng-control-plane-runtime-315a2eede8ff`. The new registry name is
`perfeng-runtime-registry-37bfeb2a30f6`, derived from its complete data map.
Both immutable ConfigMaps record source snapshot `04e4de13c72f3bc5d61f8ecb4aff7eb22b57183b`,
which contains the complete new bundle and its verified qualification provenance.
The package is prepared in the following source commit; its source annotation is not a
self-reference to its own commit. All historical package/bundle files remain unchanged.

The consumer must separately select the final package-bearing Git commit, source snapshot,
bundle checksum and both ConfigMap names. No active environment selection or live ConfigMap
is changed by this PR. Retained resources with conflicting provenance must be inspected,
not force-adopted or overwritten. No Secret or runtime grant is included.

```sh
kubectl kustomize packages/runtime-inputs/local-kind-integration-1.0.1
```

The same shape, exact mounted-byte parity, content-hash and chart-reference tests apply to
both package versions. Runtime policy bytes are also compared across versions.

## Original package bytes and ownership

The [Kustomize package](../packages/runtime-inputs/local-kind-integration-1.0.0/kustomization.yaml)
contains the 34 existing non-secret process-policy values and eight mounted
files from [bundle 1.0.0](../bundles/local-kind-integration/1.0.0/README.md).
It renders only:

| Resource | Current name | Purpose |
|:--|:--|:--|
| Runtime policy ConfigMap | `perfeng-control-plane-runtime-315a2eede8ff` | `envFrom` values |
| Registry ConfigMap | `perfeng-runtime-registry-7be1d749994e` | Exact files under `/etc/perfeng/registry` |

Both resources are immutable in `perf-platform` and keep the original selected
`perfeng-k8s` revision `fa718c2b62f4f10b5e9da8dce7b00a3f51daae0b`
as historical provenance. Their suffix is the first 12 hexadecimal characters
of SHA-256 over sorted compact JSON of the complete `data` map. The copied
registry files are compared byte for byte with the selected bundle by
`tests/test_runtime_inputs.py`. [ADR 0003](adr/0003-package-non-secret-runtime-inputs.md)
records why the package is separate from the workload chart.

The control-plane chart still accepts these names as values and requires
separately managed runtime, authentication and image-pull Secrets. The package
contains no credential values and grants no Kubernetes permissions.

## Offline inspection

```sh
kubectl kustomize packages/runtime-inputs/local-kind-integration-1.0.0
make verify
make validate
```

The render must contain exactly the two ConfigMaps above, with the expected
namespace, owner label, source revision annotation, immutable flag and data
hashes. The repository test also renders the existing chart with those names
and confirms its runtime and registry references. `make runtime-registry`
checks that the pinned control-plane loader accepts the unchanged bundle.

## Adoption boundary and recovery

The new 1.0.1 package does not alter `perfeng-environment`'s deployment lock.
A downstream selection must separately select the package in Argo CD, prove that each
live resource has matching immutable bytes and the expected owner, inspect the diff, and retain manual control-plane
activation. The current `control_plane_runtime.py` path remains operational
until that adoption is accepted.

If the live ConfigMap differs, do not force adoption or overwrite it. Preserve
the running workload and its Secrets, inspect the selected bundle and lock,
then prepare a new reviewed content-addressed resource or an explicit recovery
decision. An old package revision remains available for diagnosis; pruning and
credential rotation are outside this slice.

[Packaging #74]: https://github.com/stanimirivanov/perfeng-k8s/issues/74
[ADR 0005]: adr/0005-separate-checkout-package-from-benchmark-qualification.md

[Packaging #76]: https://github.com/stanimirivanov/perfeng-k8s/issues/76
[Control Plane #384 qualification receipt]: https://github.com/stanimirivanov/perfeng-control-plane/issues/384#issuecomment-7329989515
[Checkout deployment commit]: https://github.com/stanimirivanov/perfeng-k8s/commit/8678185529e58226663d6d253b19c9423fed6e4e
[Checkout Runtime Input Package]: ../packages/runtime-inputs/local-kind-checkout-1.1.0/kustomization.yaml
[Checkout Runtime Registry Bundle]: ../bundles/local-kind-checkout/1.1.0/README.md
[Checkout provenance]: ../bundles/local-kind-checkout/1.1.0/provenance.json
[Environment #439]: https://github.com/stanimirivanov/perfeng-environment/issues/439
