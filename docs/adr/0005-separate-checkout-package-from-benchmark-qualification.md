# ADR-0005: Separate checkout packaging from benchmark qualification

- Status: Proposed
- Date: 2026-11-30
- Milestone: M05 — Operator Visibility and Diagnostics
- Decider: Project owner

## TL;DR

- Q1–Q20 were agreed under [Packaging #73].
- Publish a separately versioned, immutable Runtime Input Package for Linux checkout.
- Bind the live cluster incarnation separately in the Environment deployment selection.
- Reuse compatible native Jobs for fresh-install preparation, with checkout-specific inputs.
- Rehearse the selected Control Plane and package on a disposable Linux cluster before #434 activation.
- Keep the approved deployment and original report available through the #408 return visit.

## Context

The historical mixed registry carries a checkout environment identity for Windows
and a pod-startup qualification tied to a previous cluster incarnation. The
retained Linux deployment for [Environment #434] needs a checkout selection it
can review independently of benchmark qualification.

## Q1 — Checkout-only package

`perfeng-k8s` owns a new immutable Runtime Registry Bundle and a separately
versioned Runtime Input Package with `checkout-api` as its sole registry entry.
Start with the reviewed checkout policy and k6, Analysis, and Contracts pins
from the mixed package. Verify these inputs against the actual consumers.
Historical mixed bundles and packages remain available at their published
revisions for existing deployments and retained evidence.

## Q2 — Linux checkout identity and cluster binding

Give checkout a new versioned Linux environment identity with an exact
descriptor SHA-256 and fingerprint. The Run request and report must identify
the selected environment. `perfeng-environment` owns the deployment selection
that binds the approved package and Deployment Lock digest to the live
`kube-system` UID. A cluster rebuilt under the same name requires a new
review and binding, even when it can use the same package. A retained
checkpoint is evidence for its original deployment incarnation.

## Q3 — Package layout

Render two immutable, content-addressed Kustomize ConfigMaps. One holds the
non-secret process settings. The other holds the registry and the exact bytes
selected by its checkout entry. Derive mounts from the selected registry.
The five files selected today are the registry, the checkout policy, the
execution template, and the Analysis and reporting templates.
`perfeng-environment` reviews the local settings and supplies the Secrets
through its existing ownership path. [Runtime input package guide]

## Q4 — Linux profile fingerprint

Base the checkout environment fingerprint on a reviewed, versioned Linux kind
profile that identifies the exact cluster configuration and node image
digest. Environment verifies that the target matches this profile before
selecting the package. A profile change requires a new identity review.
An equivalent rebuild can use the same profile and package after approval of
its new cluster UID and deployment binding.

## Q5 — Fresh-install preparation

`perfeng-environment` owns fresh-install admission and preparation. Reuse the
reviewed native Jobs and existing tools for bucket setup, database roles,
migration, schema checks and grants where their inputs, permissions and
prerequisites fit. Review first-install admission separately from the
adopted-deployment database workflow. Verify access to the image digests the
checkout lock selects, including k6 and Analysis. Version a Job definition
when its existing inputs assume the mixed bundle, as the registry-access Job
does for kube-burner. [Environment selection record]

## Q6 — Qualification before retained activation

Validate the exact bundle with the pinned registry loader. Render the
Kustomize package and Helm chart and verify the immutable resource names,
mounted bytes and approved references. Rehearse the same selected package
and Control Plane release on a disposable Linux cluster. Observe actual
image pulls, complete checkout through the normal Run API and verify the
report. Show that an authenticated `pod-startup-k8s` request is refused
before it creates a Run, reservation or Job. Review the rehearsal evidence
before authorizing activation on #434. [Environment selection record]

## Q7 — Control Plane release

Start with the source revision and image digest in the reference Deployment
Lock after verifying their publication provenance and pull access. If that
candidate fails verification, the Control Plane owner approves a replacement
source revision and image digest and rehearses that exact release. For the
checkout report, use the approved private delivery of original bytes and
verify the registered size and digest. Scoped report API adoption is tracked
separately. [Environment selection record] [Report delivery decision]

## Q8 — Package handoff

Use the existing Deployment Lock and a single review record. Packaging
records the exact Git revision, chart, bundle and package paths and versions,
provenance revision, content hashes, ConfigMap names, checkout policy and
image pins. Control Plane records actual-consumer rehearsal results.
Environment selects the exact inputs in its lock and records the live UID
binding in the private handoff. [Environment selection record]

## Q9 — Retention across both visits

Preserve the approved deployment, lock, operator identity and first report
through the return visit. The return visit requires a distinct second Run
and independent verification of the first report's original digest. A
replacement cluster requires a newly reviewed first pass. Recovering
historical report bytes preserves that evidence under its original
deployment identity. [Environment #407] [Environment #408]

## Q10 — Later benchmark activation

Environment qualifies the intended cluster incarnation and records the
accepted benchmark descriptor and receipt. Packaging binds those identities
into a new immutable benchmark-enabled bundle and Runtime Input Package.
Control Plane verifies benchmark admission and cleanup. Environment reviews
the new lock and benchmark permissions before authorizing activation.
Each benchmark Run requires fresh measurement-scoped evidence.
[Benchmark packaging precedent]

## Q11 — Package and identity names

Use `bundles/local-kind-checkout/1.0.0` and
`packages/runtime-inputs/local-kind-checkout-1.0.0` for the first checkout-only
bundle and Runtime Input Package. Use `local-kind-checkout-linux` version
`1.0.0` for the independently versioned checkout environment identity.

## Q12 — Profile source

Cite the exact reviewed Infrastructure provisioning revision in the Linux
descriptor and fingerprint its shared cluster configuration. Verify the
pinned node image, one control plane, and the generator and SUT labels on
the two workers on both the rehearsal target and #434. Confirm the shared
profile against the approved #434 record. Environment records each target's
name, endpoint and live UID in its separate deployment binding.
[Three-node provisioning source]

## Q13 — Implementation slices and order

Packaging prepares the immutable bundle and package candidate with offline
checks for both the checkout-only and historical inputs. Environment then
prepares the exact deployment selection and fresh-install procedure against
the candidate. Control Plane reviews the integrated rehearsal. Track any
compatibility fix in its owning repository and rerun the rehearsal against
the resulting selection before #434 approval. Keep each owner's change
independently reviewable. [Environment selection record]

## Q14 — Job execution and recovery

Environment explicitly invokes the bounded preparation Jobs using versioned
native manifests and existing commands. Reuse a reviewed workflow entry point
where it fits the selected inputs. Record Job and Pod identities and outcomes,
then review the preparation results before manually syncing the Control Plane.
Argo CD reconciles persistent workloads. On failure or timeout, retain the
Job evidence and inspect the affected state before retrying.
[Environment selection record]

## Q15 — Sample workload and policy

Use the same pinned `sample-sut` fixture and reviewed checkout policy for
the disposable rehearsal and [Environment #407]. Verify the exact policy
bytes at the versioned object key before Control Plane activation. Reuse a
matching object. For an absent key, use the existing conditional-create and
readback procedure. Stop preparation on a digest mismatch.
[Policy publication]

## Q16 — Benchmark permissions

The checkout-only GitOps selection excludes the benchmark AppProject,
Application and Kubernetes permissions. Verify their absence in the rendered
resources and verify benchmark dispatch refusal through the live Run API.
Keep the shared database schema and grants required by the pinned checkout
worker. Its ordinary claim query references the benchmark reservation table.
[Environment selection record] [Pinned worker query]

## Q17 — Operator commands

Adapt the existing operator commands from [Environment draft #409] to read
the expected lock and cluster UID from the reviewed checkout deployment
selection. Keep preview offline. Verify the live UID through the dedicated
context before activation. After sync, use the live check to verify the
Control Plane and selected inputs before submitting a Run. Use the existing
operator entry points for these steps.

## Q18 — Retrievable package provenance

Preserve the reviewed bundle-bearing commit in the release history. The
ConfigMaps reference that source revision. Environment separately pins the
final package-bearing revision that Argo CD renders. Both revisions must
remain retrievable after merge. [Runtime input package guide]

## Q19 — Both registry loader versions

Add the checkout bundle to the existing `make runtime-registry` gate with
its pinned loader. Also use the selected Control Plane release's
`validate-registry` binary against the exact registry files that will be
mounted. The disposable rehearsal verifies server behavior through the
checkout report and benchmark refusal. [Reference release build]

## Q20 — Completion gate for #73

Complete [Packaging #73] after the exact candidate passes offline
verification and the disposable rehearsal, and the owners review the
evidence, pins and rollout order. Environment uses the handoff to review
the exact retained selection. [Environment #407] owns the first retained
checkout decision and [Environment #408] owns the return visit.

## Alternatives considered

The mixed package would couple the first checkout to a new pod-startup
qualification. Embedding the new live UID in checkout's identity would require
republishing that identity after an otherwise equivalent cluster rebuild.
Separating the identity from the deployment binding lets the Environment owner
review that rebuild independently while preserving historical evidence.

[Packaging #73]: https://github.com/stanimirivanov/perfeng-k8s/issues/73
[Environment #434]: https://github.com/stanimirivanov/perfeng-environment/issues/434
[Environment #407]: https://github.com/stanimirivanov/perfeng-environment/issues/407
[Environment #408]: https://github.com/stanimirivanov/perfeng-environment/issues/408
[Runtime input package guide]: ../runtime-input-package.md
[Environment selection record]: https://github.com/stanimirivanov/perfeng-environment/blob/8a61a8e02733dc90214bc94eca9de36f7862a3ae/docs/retained-checkout-selection.md
[Report delivery decision]: https://github.com/stanimirivanov/perfeng-environment/issues/407#issuecomment-7173719612
[Benchmark packaging precedent]: ../../bundles/local-kind-integration/1.0.1/README.md
[Three-node provisioning source]: https://github.com/stanimirivanov/k8s-infrastructure/blob/86ddee734de4903136459f7c6369d3610c1f7242/clusters/local-kind/iac-pilot/main.tf#L24-L55
[Policy publication]: https://github.com/stanimirivanov/perfeng-environment/blob/9fd91043488ff2b15b415b14813cb8fdd33aafc5/docs/policy-publication.md
[Pinned worker query]: https://github.com/stanimirivanov/perfeng-control-plane/blob/2a74a20f69773fd9d43072e41668087612cdbf9e/internal/postgres/claims.go#L74-L95
[Environment draft #409]: https://github.com/stanimirivanov/perfeng-environment/pull/409/files
[Reference release build]: https://github.com/stanimirivanov/perfeng-control-plane/blob/2a74a20f69773fd9d43072e41668087612cdbf9e/Dockerfile#L11-L28
