"""Promotion regressions for exact identities, closed inputs and isolated execution authority."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import yaml

from scripts import contained_inputs as inputs
from scripts import kubernetes_bundle as bundle


class KubernetesBundleTests(unittest.TestCase):
    promotion = bundle.ORIGINAL

    @property
    def bundle_root(self) -> Path:
        return self.promotion.root

    def test_reviewed_bundle_is_complete_and_keeps_distinct_workload_cohorts(self):
        bundle.validate(self.bundle_root, self.promotion)
        benchmark, checkout = bundle.document(self.bundle_root, "registry.json")["entries"]
        self.assertEqual(benchmark["workload"]["id"], "pod-startup-contained")
        self.assertEqual(checkout["workload"]["id"], "checkout-smoke")
        self.assertNotEqual(benchmark["environment"], checkout["environment"])
        self.assertEqual(benchmark["benchmark"]["clusterUid"], self.promotion.cluster_uid)
        self.assertEqual(
            bundle.document(self.bundle_root, "policies/pod-startup.json")["spec"]["rules"][0][
                "regression"
            ]["reference"]["baselineId"],
            bundle.BASELINE_ID,
        )

    def test_rehashed_registry_cannot_change_identity_admission_or_principals(self):
        cases = (
            (("entries", 0, "rawProducer", "artifact", "image"), "example.invalid/runner:latest"),
            (("entries", 0, "benchmark"), None),
            (("entries", 0, "benchmark", "clusterUid"), "11111111-1111-4111-8111-111111111111"),
            (("entries", 0, "environment", "fingerprint"), "a" * 64),
            (("entries", 0, "workload", "id"), "pod-startup-smoke"),
            (("entries", 0, "principals"), ["*"]),
            (("entries", 0, "normalizerProducer", "image"), "example.invalid/analysis:latest"),
            (("entries", 1, "environment", "fingerprint"), self.promotion.fingerprint),
        )
        for keys, value in cases:
            with self.subTest(keys=keys), tempfile.TemporaryDirectory() as temporary:
                root = self.copy_bundle(Path(temporary))
                registry = bundle.document(root, "registry.json")
                current: Any = registry
                for key in keys[:-1]:
                    current = current[key]
                current[keys[-1]] = value
                self.write_and_rehash(root, "registry.json", inputs.encode(registry))
                with self.assertRaisesRegex(ValueError, "registry identity"):
                    bundle.validate(root, self.promotion)

    def test_template_rehash_cannot_restore_wrong_storage_bindings_or_share_tokens(self):
        for mutation in ("endpoint", "key", "token", "run identity"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                root = self.copy_bundle(Path(temporary))
                job = bundle.document(root, "jobs/benchmark.json")
                pod = job["spec"]["template"]["spec"]
                publisher = pod["containers"][0]
                if mutation == "endpoint":
                    publisher["env"][0]["value"] = (
                        "http://seaweedfs-s3.perf-platform.svc.cluster.local:8333"
                    )
                elif mutation == "key":
                    publisher["env"][1]["valueFrom"]["secretKeyRef"]["key"] = "access-key-id"
                elif mutation == "token":
                    publisher["volumeMounts"].append({"name": "api", "mountPath": "/token"})
                else:
                    job["metadata"] = {"name": "perf-20261015-120000-abcdef12"}
                self.write_and_rehash(root, "jobs/benchmark.json", inputs.encode(job))
                with self.assertRaisesRegex(ValueError, "jobs/benchmark.json differs"):
                    bundle.validate(root, self.promotion)

    def test_transfer_credentials_and_publication_cannot_drift_after_rehash(self):
        for name in ("analysis.yaml", "reporting.yaml"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                root = self.copy_bundle(Path(temporary))
                job = yaml.safe_load(bundle.read(root, "jobs/" + name))
                pod = job["spec"]["template"]["spec"]
                pod["containers"][0]["env"] = pod["initContainers"][0]["env"]
                self.write_and_rehash(root, "jobs/" + name, yaml.safe_dump(job).encode())
                with self.assertRaisesRegex(ValueError, "transfer or credential boundary"):
                    bundle.validate(root, self.promotion)

    def test_source_bytes_receipt_and_file_inventory_are_not_replaceable(self):
        for mutation in ("environment", "workload", "receipt", "extra file", "checksum"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                root = self.copy_bundle(Path(temporary))
                if mutation == "environment":
                    self.write_and_rehash(root, "identities/environment.json", b"{}\n")
                elif mutation == "workload":
                    path = "identities/workloads/pod-startup-contained.json"
                    self.write_and_rehash(root, path, b"{}\n")
                elif mutation == "receipt":
                    document = bundle.document(root, "provenance.json")
                    document["qualification"]["reviewedStatus"] = "UNKNOWN"
                    (root / "provenance.json").write_bytes(inputs.encode(document))
                elif mutation == "extra file":
                    (root / "unreviewed.json").write_bytes(b"{}\n")
                else:
                    with (root / "registry.json").open("ab") as output:
                        output.write(b" ")
                with self.assertRaises(ValueError):
                    bundle.validate(root, self.promotion)

    def test_rehashed_receipt_provenance_cannot_authorize_another_capture(self):
        cases = (
            (("sha256",), "a" * 64),
            (("sizeBytes",), self.promotion.receipt_size + 1),
            (("captureWindow", "end"), "2026-10-26T08:00:00.000000Z"),
            (("environmentSource", "gitSha"), "b" * 40),
            (("profileSha256",), "c" * 64),
        )
        for keys, value in cases:
            with self.subTest(keys=keys), tempfile.TemporaryDirectory() as temporary:
                root = self.copy_bundle(Path(temporary))
                document = bundle.document(root, "provenance.json")
                current: Any = document["qualification"]
                for key in keys[:-1]:
                    current = current[key]
                current[keys[-1]] = value
                (root / "provenance.json").write_bytes(inputs.encode(document))
                with self.assertRaisesRegex(ValueError, "provenance"):
                    bundle.validate(root, self.promotion)

    def test_validator_pin_is_the_same_in_make_ci_and_provenance(self):
        makefile = (bundle.ROOT / "Makefile").read_text()
        workflow = (bundle.ROOT / ".github/workflows/validate.yml").read_text()
        self.assertIn("REGISTRY_VALIDATOR_REVISION := " + bundle.VALIDATOR_REVISION, makefile)
        self.assertIn("ref: " + bundle.VALIDATOR_REVISION, workflow)
        self.assertEqual(
            bundle.document(self.bundle_root, "provenance.json")["controlPlaneValidator"]["gitSha"],
            bundle.VALIDATOR_REVISION,
        )

    def copy_bundle(self, root: Path) -> Path:
        destination = root / "bundle"
        shutil.copytree(self.bundle_root, destination)
        return destination

    def write_and_rehash(self, root: Path, name: str, content: bytes) -> None:
        (root / name).write_bytes(content)
        provenance = bundle.document(root, "provenance.json")
        provenance["files"][name] = inputs.digest(content)
        (root / "provenance.json").write_bytes(inputs.encode(provenance))


class RequalifiedKubernetesBundleTests(KubernetesBundleTests):
    promotion = bundle.REBUILT

    def test_requalification_keeps_execution_and_checkout_bytes(self):
        for name in bundle.FILES - {"registry.json", "identities/environment.json"}:
            with self.subTest(name=name):
                self.assertEqual(
                    bundle.read(self.bundle_root, name), bundle.read(bundle.BUNDLE, name)
                )
        previous = bundle.document(bundle.BUNDLE, "registry.json")["entries"]
        current = bundle.document(self.bundle_root, "registry.json")["entries"]
        self.assertEqual(current[1], previous[1])
        self.assertEqual(current[0]["environment"]["version"], "1.0.0")
        self.assertNotEqual(
            current[0]["environment"]["fingerprint"], previous[0]["environment"]["fingerprint"]
        )
        with self.assertRaisesRegex(ValueError, "provenance"):
            bundle.validate(self.bundle_root, bundle.ORIGINAL)

    def test_old_descriptor_cannot_be_rehashed_into_new_cluster_binding(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.copy_bundle(Path(temporary))
            self.write_and_rehash(
                root,
                "identities/environment.json",
                bundle.read(bundle.BUNDLE, "identities/environment.json"),
            )
            with self.assertRaisesRegex(ValueError, "accepted environment bytes"):
                bundle.validate(root, self.promotion)


class CheckoutBundleTests(unittest.TestCase):
    bundle_root = bundle.ROOT / "bundles/local-kind-checkout/1.0.0"

    def test_checkout_admits_only_the_reviewed_linux_workload(self) -> None:
        [checkout] = bundle.document(self.bundle_root, "registry.json")["entries"]
        self.assertEqual(checkout["testId"], "checkout-api")
        self.assertEqual(checkout["contractsVersion"], "0.13.0")
        self.assertEqual(checkout["principals"], ["local-operator"])
        self.assertNotIn("benchmark", checkout)
        self.assertEqual(checkout["environment"]["id"], "local-kind-checkout-linux")
        self.assertEqual(checkout["environment"]["version"], "1.0.0")
        bundle.validate_checkout(self.bundle_root)

    def test_inventory_rejects_unknown_directories_and_redirected_members(self) -> None:
        for redirected in (False, True):
            with self.subTest(redirected=redirected), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary) / "bundle"
                shutil.copytree(self.bundle_root, root)
                if redirected:
                    (root / "README.md").unlink()
                    (root / "README.md").symlink_to(self.bundle_root / "README.md")
                else:
                    (root / "unreviewed").mkdir()
                with self.assertRaisesRegex(ValueError, "checkout inventory|redirected bundle"):
                    bundle.validate_checkout(root)

    def test_transfer_jobs_require_native_ephemeral_storage_bounds(self) -> None:
        for name in ("jobs/analysis.yaml", "jobs/reporting.yaml"):
            with self.subTest(name=name):
                job = yaml.safe_load(bundle.read(self.bundle_root, name))
                pod = job["spec"]["template"]["spec"]
                for container in pod["initContainers"] + pod["containers"]:
                    self.assertEqual(
                        container["resources"]["requests"].get("ephemeral-storage"), "64Mi"
                    )
                    self.assertEqual(
                        container["resources"]["limits"].get("ephemeral-storage"), "256Mi"
                    )

    def test_checkout_source_cannot_drift_even_if_checkout_is_updated_to_match(self) -> None:
        historical_path = bundle.REBUILT.root.relative_to(bundle.ROOT)
        name = "policies/checkout-smoke.json"
        with tempfile.TemporaryDirectory() as temporary:
            repository = Path(temporary)
            source = repository / historical_path
            shutil.copytree(bundle.REBUILT.root, source)
            root = repository / "checkout"
            shutil.copytree(self.bundle_root, root)
            content = b" " + (source / name).read_bytes()
            (source / name).write_bytes(content)
            self.write_and_rehash(root, name, content)
            with mock.patch.object(bundle, "ROOT", repository):
                with self.assertRaisesRegex(ValueError, "reviewed checkout source checksum"):
                    bundle.validate_checkout(root)

    def test_self_consistently_rehashed_files_cannot_change_the_checkout_selection(self) -> None:
        cases = (
            ("registry.json", "checkout registry identity"),
            ("identities/checkout-environment.json", "descriptor bytes differ"),
            ("policies/checkout-smoke.json", "checkout source bytes differ"),
        )
        for name, diagnostic in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary) / "bundle"
                shutil.copytree(self.bundle_root, root)
                self.write_and_rehash(root, name, b" " + (root / name).read_bytes())
                with self.assertRaisesRegex(ValueError, diagnostic):
                    bundle.validate_checkout(root)

    def write_and_rehash(self, root: Path, name: str, content: bytes) -> None:
        (root / name).write_bytes(content)
        provenance = bundle.document(root, "provenance.json")
        provenance["files"][name] = inputs.digest(content)
        (root / "provenance.json").write_bytes(inputs.encode(provenance))
