from __future__ import annotations

import unittest

from scripts import deployment


class DeploymentValidationTests(unittest.TestCase):
    def test_control_plane_chart_is_restricted_and_requires_external_configuration(self) -> None:
        deployment.validate_control_plane_chart()

    def test_named_checkout_uses_external_read_only_trust_material(self) -> None:
        objects = deployment.render_control_plane(
            "namedCheckoutSecret=external-named-checkout",
            "postgresTrustConfigMap=external-postgres-ca",
        )
        self.assertFalse({"Secret", "ConfigMap"} & {item["kind"] for item in objects})
        pod = deployment.object_by_kind(objects, "Deployment")["spec"]["template"]["spec"]
        container = pod["containers"][0]
        self.assertIn(
            {
                "name": "PERFENG_NAMED_CHECKOUT_CONFIG_FILE",
                "value": "/etc/perfeng/named-checkout/config.json",
            },
            container["env"],
        )
        mounts = {mount["name"]: mount for mount in container["volumeMounts"]}
        self.assertEqual(
            {name: mounts[name]["mountPath"] for name in ("named-checkout", "postgres-trust")},
            {
                "named-checkout": "/etc/perfeng/named-checkout",
                "postgres-trust": "/etc/perfeng/postgres-trust",
            },
        )
        self.assertTrue(
            all(mounts[name]["readOnly"] for name in ("named-checkout", "postgres-trust"))
        )
        volumes = {volume["name"]: volume for volume in pod["volumes"]}
        self.assertEqual(
            volumes["named-checkout"]["secret"],
            {
                "secretName": "external-named-checkout",
                "defaultMode": 288,
                "items": [{"key": key, "path": key} for key in ("config.json", "ca.pem")],
            },
        )
        self.assertEqual(
            volumes["postgres-trust"]["configMap"],
            {"name": "external-postgres-ca", "items": [{"key": "ca.pem", "path": "ca.pem"}]},
        )

    def test_external_trust_material_is_selected_independently(self) -> None:
        checkout_env = "PERFENG_NAMED_CHECKOUT_CONFIG_FILE"
        optional_volumes = {"named-checkout", "postgres-trust"}
        for overrides, expected_volumes, expected_env in (
            ((), set(), set()),
            (("namedCheckoutSecret=external-named-checkout",), {"named-checkout"}, {checkout_env}),
            (("postgresTrustConfigMap=external-postgres-ca",), {"postgres-trust"}, set()),
        ):
            with self.subTest(overrides=overrides):
                objects = deployment.render_control_plane(*overrides)
                pod = deployment.object_by_kind(objects, "Deployment")["spec"]["template"]["spec"]
                container = pod["containers"][0]
                self.assertEqual(
                    {volume["name"] for volume in pod["volumes"]} & optional_volumes,
                    expected_volumes,
                )
                self.assertEqual(
                    {mount["name"] for mount in container["volumeMounts"]} & optional_volumes,
                    expected_volumes,
                )
                self.assertEqual(
                    {entry["name"] for entry in container["env"]} & {checkout_env}, expected_env
                )

    def test_invalid_external_trust_material_names_are_rejected(self) -> None:
        for value in ("namedCheckoutSecret", "postgresTrustConfigMap"):
            with self.subTest(value=value):
                deployment.helm(
                    "template",
                    "control-plane",
                    str(deployment.CONTROL_PLANE_CHART),
                    "--values",
                    str(deployment.CONTROL_PLANE_VALUES),
                    "--set-string",
                    f"{value}=other/config",
                    succeeds=False,
                )

    def test_mutable_control_plane_image_is_rejected(self) -> None:
        deployment.helm(
            "template",
            "control-plane",
            str(deployment.CONTROL_PLANE_CHART),
            "--values",
            str(deployment.CONTROL_PLANE_VALUES),
            "--set-string",
            "image=ghcr.io/stanimirivanov/perfeng-control-plane:latest",
            succeeds=False,
        )

    def test_invalid_image_pull_secret_name_is_rejected(self) -> None:
        deployment.helm(
            "template",
            "control-plane",
            str(deployment.CONTROL_PLANE_CHART),
            "--values",
            str(deployment.CONTROL_PLANE_VALUES),
            "--set-string",
            "imagePullSecret=other/secret",
            succeeds=False,
        )

    def test_registry_mount_cannot_escape_its_volume(self) -> None:
        deployment.helm(
            "template",
            "control-plane",
            str(deployment.CONTROL_PLANE_CHART),
            "--values",
            str(deployment.CONTROL_PLANE_VALUES),
            "--set-string",
            "registryItems[0].path=../escape",
            succeeds=False,
        )


if __name__ == "__main__":
    unittest.main()
