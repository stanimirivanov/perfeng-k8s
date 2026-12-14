# Linux named checkout 1.1.1

This checkout profile pulls the public k6 and analysis images by digest without a registry credential. The checkout, analysis and reporting Job templates retain the evidence-transfer credentials and security settings from 1.1.0. The private Control Plane image has a separately owned pull Secret.

The registry, policy, environment identity and image digests are inherited from the named checkout 1.1.0 bundle. See provenance.json for the source revision, reviewed files and pinned runtime validator.
