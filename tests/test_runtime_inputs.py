"""Prove the staged, non-secret runtime package preserves the selected bytes."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unittest
from pathlib import Path
from typing import Any

import yaml

from scripts import deployment, kubernetes_bundle

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "bundles/local-kind-integration/1.0.0"
PACKAGE = ROOT / "packages/runtime-inputs/local-kind-integration-1.0.0"
SOURCE_REVISION = "fa718c2b62f4f10b5e9da8dce7b00a3f51daae0b"
RUNTIME_NAME = "perfeng-control-plane-runtime-315a2eede8ff"
REGISTRY_NAME = "perfeng-runtime-registry-7be1d749994e"


def content_name(prefix: str, data: dict[str, str]) -> str:
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return f"{prefix}-{hashlib.sha256(payload).hexdigest()[:12]}"


def render(package: Path = PACKAGE) -> list[dict[str, Any]]:
    result = subprocess.run(
        ["kubectl", "kustomize", str(package)],
        cwd=ROOT,
        capture_output=True,
        check=True,
        timeout=60,
    )
    return list(yaml.safe_load_all(result.stdout.decode("utf-8")))


class RuntimeInputsTests(unittest.TestCase):
    bundle_path = BUNDLE
    package_path = PACKAGE
    source_revision = SOURCE_REVISION
    registry_name = REGISTRY_NAME

    def test_package_renders_only_the_two_current_non_secret_configmaps(self) -> None:
        objects = render(self.package_path)
        self.assertEqual(len(objects), 2)
        self.assertEqual(
            {obj["metadata"]["name"] for obj in objects}, {RUNTIME_NAME, self.registry_name}
        )
        for obj in objects:
            with self.subTest(name=obj["metadata"]["name"]):
                self.assertEqual((obj["apiVersion"], obj["kind"]), ("v1", "ConfigMap"))
                self.assertEqual(obj["metadata"]["namespace"], "perf-platform")
                self.assertEqual(
                    obj["metadata"]["labels"],
                    {"app.kubernetes.io/managed-by": "perfeng-environment"},
                )
                self.assertEqual(
                    obj["metadata"]["annotations"],
                    {"perfeng.io/deployment-revision": self.source_revision},
                )
                self.assertIs(obj["immutable"], True)
                self.assertEqual(set(obj), {"apiVersion", "kind", "metadata", "immutable", "data"})
                self.assertTrue(all(isinstance(value, str) for value in obj["data"].values()))
                prefix = re.sub(r"-[0-9a-f]{12}$", "", obj["metadata"]["name"])
                self.assertEqual(content_name(prefix, obj["data"]), obj["metadata"]["name"])

    def test_registry_mount_data_matches_reviewed_bundle_bytes(self) -> None:
        objects = {obj["metadata"]["name"]: obj for obj in render(self.package_path)}
        actual = objects[self.registry_name]["data"]
        registry = json.loads((self.bundle_path / "registry.json").read_bytes())
        paths = {"registry.json", "jobs/analysis.yaml", "jobs/reporting.yaml"}
        for entry in registry["entries"]:
            paths.add(entry["policy"])
            if "executionTemplate" in entry:
                paths.add(entry["executionTemplate"])
            if "benchmark" in entry:
                paths.add(entry["benchmark"]["environmentFile"])
        expected = {
            path.replace("/", "--"): (self.bundle_path / path).read_bytes().decode("utf-8")
            for path in paths
        }
        self.assertEqual(actual, expected)

    def test_current_chart_references_are_unchanged(self) -> None:
        objects = deployment.render_control_plane(
            f"runtimeConfigMap={RUNTIME_NAME}", f"registryConfigMap={self.registry_name}"
        )
        workload = deployment.object_by_kind(objects, "Deployment")
        pod = workload["spec"]["template"]["spec"]
        container = pod["containers"][0]
        self.assertIn({"configMapRef": {"name": RUNTIME_NAME}}, container["envFrom"])
        self.assertEqual(
            next(volume for volume in pod["volumes"] if volume["name"] == "registry")["configMap"][
                "name"
            ],
            self.registry_name,
        )


class RequalifiedRuntimeInputsTests(RuntimeInputsTests):
    bundle_path = ROOT / "bundles/local-kind-integration/1.0.1"
    package_path = ROOT / "packages/runtime-inputs/local-kind-integration-1.0.1"
    source_revision = "04e4de13c72f3bc5d61f8ecb4aff7eb22b57183b"
    registry_name = "perfeng-runtime-registry-37bfeb2a30f6"

    def test_process_policy_is_unchanged_and_only_new_registry_bytes_are_mounted(self) -> None:
        self.assertEqual(
            (self.package_path / "runtime.env").read_bytes(), (PACKAGE / "runtime.env").read_bytes()
        )
        self.assertNotEqual(self.registry_name, REGISTRY_NAME)
        self.assertEqual(
            (self.package_path / "files/identities/environment.json").read_bytes(),
            (self.bundle_path / "identities/environment.json").read_bytes(),
        )


class CheckoutRuntimeInputsTests(RuntimeInputsTests):
    bundle_path = ROOT / "bundles/local-kind-checkout/1.0.0"
    package_path = ROOT / "packages/runtime-inputs/local-kind-checkout-1.0.0"
    source_revision = "9d2c153608ce19552ada82291dd7c74cc118e44f"
    registry_name = "perfeng-runtime-registry-dc50bed2238f"

    def test_checkout_runtime_settings_keep_the_reviewed_process_policy(self) -> None:
        self.assertEqual(
            (self.package_path / "runtime.env").read_bytes(), (PACKAGE / "runtime.env").read_bytes()
        )

    def test_checkout_helm_mounts_use_rendered_configmaps_and_external_secrets(self) -> None:
        registry_items = [
            {"key": "registry.json", "path": "registry.json"},
            {"key": "jobs--analysis.yaml", "path": "jobs/analysis.yaml"},
            {"key": "jobs--checkout.json", "path": "jobs/checkout.json"},
            {"key": "jobs--reporting.yaml", "path": "jobs/reporting.yaml"},
            {"key": "policies--checkout-smoke.json", "path": "policies/checkout-smoke.json"},
        ]
        chart = deployment.render_control_plane(
            f"runtimeConfigMap={RUNTIME_NAME}",
            f"registryConfigMap={self.registry_name}",
            "runtimeSecret=external-checkout-runtime",
            "authenticationSecret=external-checkout-authentication",
            "imagePullSecret=external-checkout-image-pull",
            *(
                f"registryItems[{index}].{key}={value}"
                for index, item in enumerate(registry_items)
                for key, value in item.items()
            ),
        )
        self.assertFalse({"ConfigMap", "Secret"} & {obj["kind"] for obj in chart})
        pod = deployment.object_by_kind(chart, "Deployment")["spec"]["template"]["spec"]
        volumes = {volume["name"]: volume for volume in pod["volumes"]}
        self.assertEqual(
            pod["containers"][0]["envFrom"],
            [
                {"configMapRef": {"name": RUNTIME_NAME}},
                {"secretRef": {"name": "external-checkout-runtime"}},
            ],
        )
        self.assertEqual(
            volumes["authentication"]["secret"]["secretName"], "external-checkout-authentication"
        )
        self.assertEqual(pod["imagePullSecrets"], [{"name": "external-checkout-image-pull"}])
        self.assertEqual(
            volumes["registry"]["configMap"],
            {"name": self.registry_name, "items": registry_items},
        )
        configmaps = {obj["metadata"]["name"]: obj["data"] for obj in render(self.package_path)}
        self.assertEqual(
            set(configmaps[self.registry_name]), {item["key"] for item in registry_items}
        )


class NamedCheckoutRuntimeInputsTests(CheckoutRuntimeInputsTests):
    bundle_path = ROOT / "bundles/local-kind-checkout/1.1.0"
    package_path = ROOT / "packages/runtime-inputs/local-kind-checkout-1.1.0"
    source_revision = "4bea55410b473524f842d55ba3944c484a935f39"
    registry_name = "perfeng-runtime-registry-d6419600a209"

    def test_candidate_bundle_preserves_the_reviewed_checkout_boundary(self) -> None:
        provenance_bytes = (self.bundle_path / "provenance.json").read_bytes()
        self.assertEqual(
            hashlib.sha256(provenance_bytes).hexdigest(),
            "d493361fa7ee88575cb23d43c75f7880cf5291fb3fb51f4459d2738cea2dbe48",
        )
        provenance = json.loads(provenance_bytes)
        files = kubernetes_bundle.CHECKOUT_SOURCE_FILES | {
            kubernetes_bundle.CHECKOUT_DESCRIPTOR,
            "registry.json",
        }
        kubernetes_bundle.validate_checkout_inventory(
            self.bundle_path, files | {"README.md", "provenance.json"}
        )
        self.assertEqual(
            provenance["files"],
            {
                name: hashlib.sha256((self.bundle_path / name).read_bytes()).hexdigest()
                for name in files
            },
        )
        self.assertEqual(
            provenance["controlPlaneValidator"]["gitSha"],
            "1d031b227fd3828f910406e42e50c7986a0023b5",
        )
        (entry,) = json.loads((self.bundle_path / "registry.json").read_bytes())["entries"]
        self.assertEqual(entry["testId"], "checkout-api")
        self.assertNotIn("benchmark", entry)
        self.assertEqual(entry["principals"], ["local-operator", "perfeng:named-checkout"])
        self.assertEqual(entry["environment"]["version"], "1.1.0")
        self.assertEqual(
            entry["environment"]["sha256"],
            provenance["files"][kubernetes_bundle.CHECKOUT_DESCRIPTOR],
        )


class AnonymousCheckoutRuntimeInputsTests(CheckoutRuntimeInputsTests):
    bundle_path = ROOT / "bundles/local-kind-checkout/1.1.1"
    package_path = ROOT / "packages/runtime-inputs/local-kind-checkout-1.1.1"
    source_revision = "ddf30f7b82df3467c5ba7b0a308fe7a08970e70b"
    registry_name = "perfeng-runtime-registry-39853dea6c97"

    def test_only_execution_pull_references_change(self) -> None:
        previous = NamedCheckoutRuntimeInputsTests.bundle_path
        provenance = json.loads((self.bundle_path / "provenance.json").read_bytes())
        original = json.loads((previous / "provenance.json").read_bytes())
        self.assertEqual(provenance["files"].keys(), original["files"].keys())
        self.assertEqual(provenance["controlPlaneValidator"], original["controlPlaneValidator"])
        for path, digest in provenance["files"].items():
            with self.subTest(path=path):
                data = (self.bundle_path / path).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
                old = (previous / path).read_bytes()
                if path.startswith("jobs/"):
                    job = yaml.safe_load(old)
                    refs = job["spec"]["template"]["spec"].pop("imagePullSecrets")
                    self.assertEqual(refs, [{"name": "perfeng-execution-registry"}])
                    self.assertEqual(yaml.safe_load(data), job)
                else:
                    self.assertEqual(data, old)


if __name__ == "__main__":
    unittest.main()
