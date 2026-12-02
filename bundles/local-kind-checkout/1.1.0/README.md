# Local kind checkout 1.1.0 qualification candidate

## TL;DR

- This bundle is the checkout-only candidate for Control Plane #384 on the disposable `checkout-384` target.
- It selects the `local-kind-checkout-linux` 1.1.0 descriptor and the existing Contracts 0.13.0 checkout policy and producers. The registry admits the reserved internal `perfeng:named-checkout` principal alongside the earlier `local-operator` selection.
- Review the published Control Plane digest with the mounted bytes, package revision and Environment binding before deployment.

The reviewed registry, policy, checkout Job, analysis Job and reporting Job are the five mounted inputs. `provenance.json` records SHA-256 for each bundle member consumed or referenced by the registry. The selected profile derives from the registered `kind-perfeng-checkout` Infrastructure profile at `e0d3cfa938b0d408e149345185582f811c57ec90`. The historic checkout 1.0.0 bundle is the source of the unchanged identities, templates and policy.

Validate with Control Plane source `1d031b227fd3828f910406e42e50c7986a0023b5`, published as `ghcr.io/stanimirivanov/perfeng-control-plane@sha256:2eecee71078c1071eefcc48288f242701062dff5ed2c06b2d94548348c8a7bc7`. Cluster identity, local trust, credentials and Service grants belong to the private Environment binding.
