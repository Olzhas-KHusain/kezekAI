"""Test offline deployment context using synthetic metadata only."""

import importlib.util
import unittest
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "config" / "deployment_context.py"


SPEC = importlib.util.spec_from_file_location(
    "deployment_context", SOURCE
)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class DeploymentContextTests(unittest.TestCase):
    def assert_report(self, actual, expected):
        self.assertEqual(actual, expected)
        self.assertIs(actual["live_verified"], False)

    def assert_unavailable(self, metadata):
        self.assert_report(
            module.summarize_deployment(metadata),
            {
                "status": "unavailable",
                "previous_commit": None,
                "current_commit": None,
                "changed_files_count": None,
                "source": "local_fixture",
                "live_verified": False,
            },
        )

    def test_valid_metadata(self):
        metadata = {
            "previous_commit": "a" * 40,
            "current_commit": "b" * 40,
            "changed_files": [
                "example.py",
                "example_test.py",
                "example.md",
            ],
        }

        self.assert_report(
            module.summarize_deployment(metadata),
            {
                "status": "available",
                "previous_commit": "a" * 40,
                "current_commit": "b" * 40,
                "changed_files_count": 3,
                "source": "local_fixture",
                "live_verified": False,
            },
        )

    def test_missing_metadata(self):
        self.assert_report(
            module.summarize_deployment(None),
            {
                "status": "unavailable",
                "previous_commit": None,
                "current_commit": None,
                "changed_files_count": None,
                "source": "local_fixture",
                "live_verified": False,
            },
        )

    def test_invalid_sha(self):
        metadata = {
            "previous_commit": "invalid-sha",
            "current_commit": "b" * 40,
            "changed_files": ["example.py"],
        }

        self.assert_report(
            module.summarize_deployment(metadata),
            {
                "status": "unavailable",
                "previous_commit": None,
                "current_commit": None,
                "changed_files_count": None,
                "source": "local_fixture",
                "live_verified": False,
            },
        )

    def test_identical_commits(self):
        metadata = {
            "previous_commit": "a" * 40,
            "current_commit": "a" * 40,
            "changed_files": [],
        }

        self.assert_report(
            module.summarize_deployment(metadata),
            {
                "status": "available",
                "previous_commit": "a" * 40,
                "current_commit": "a" * 40,
                "changed_files_count": 0,
                "source": "local_fixture",
                "live_verified": False,
            },
        )

    def test_invalid_changed_files_type(self):
        metadata = {
            "previous_commit": "a" * 40,
            "current_commit": "b" * 40,
            "changed_files": "example.py",
        }

        self.assert_report(
            module.summarize_deployment(metadata),
            {
                "status": "unavailable",
                "previous_commit": None,
                "current_commit": None,
                "changed_files_count": None,
                "source": "local_fixture",
                "live_verified": False,
            },
        )

    def test_duplicate_files(self):
        metadata = {
            "previous_commit": "a" * 40,
            "current_commit": "b" * 40,
            "changed_files": ["example.py", "example.py"],
        }

        self.assert_report(
            module.summarize_deployment(metadata),
            {
                "status": "unavailable",
                "previous_commit": None,
                "current_commit": None,
                "changed_files_count": None,
                "source": "local_fixture",
                "live_verified": False,
            },
        )

    def test_inconsistent_revisions(self):
        metadata = {
            "previous_commit": "a" * 40,
            "current_commit": "a" * 40,
            "changed_files": ["example.py"],
        }

        self.assert_report(
            module.summarize_deployment(metadata),
            {
                "status": "unavailable",
                "previous_commit": None,
                "current_commit": None,
                "changed_files_count": None,
                "source": "local_fixture",
                "live_verified": False,
            },
        )

    def test_empty_file_names(self):
        for name in ("", "   "):
            with self.subTest(name=name):
                metadata = {
                    "previous_commit": "a" * 40,
                    "current_commit": "b" * 40,
                    "changed_files": [name],
                }

                self.assert_report(
                    module.summarize_deployment(metadata),
                    {
                        "status": "unavailable",
                        "previous_commit": None,
                        "current_commit": None,
                        "changed_files_count": None,
                        "source": "local_fixture",
                        "live_verified": False,
                    },
                )

    def test_offline_provenance_cannot_be_overridden(self):
        metadata = {
            "previous_commit": "a" * 40,
            "current_commit": "b" * 40,
            "changed_files": ["example.py"],
            "source": "live",
            "live_verified": True,
        }

        self.assert_report(
            module.summarize_deployment(metadata),
            {
                "status": "available",
                "previous_commit": "a" * 40,
                "current_commit": "b" * 40,
                "changed_files_count": 1,
                "source": "local_fixture",
                "live_verified": False,
            },
        )

    def test_missing_required_fields(self):
        for field in (
            "previous_commit", "current_commit", "changed_files"
        ):
            with self.subTest(field=field):
                metadata = {
                    "previous_commit": "a" * 40,
                    "current_commit": "b" * 40,
                    "changed_files": ["example.py"],
                }
                del metadata[field]
                self.assert_unavailable(metadata)

    def test_invalid_file_elements(self):
        for value in (None, 123, True, [], {}):
            with self.subTest(value=value):
                metadata = {
                    "previous_commit": "a" * 40,
                    "current_commit": "b" * 40,
                    "changed_files": [value],
                }
                self.assert_unavailable(metadata)

    def test_invalid_current_sha(self):
        for value in (None, 123, "A" * 40, "g" * 40, "a" * 39):
            with self.subTest(value=value):
                metadata = {
                    "previous_commit": "a" * 40,
                    "current_commit": value,
                    "changed_files": [],
                }
                self.assert_unavailable(metadata)

    def test_different_revisions_without_file_changes(self):
        metadata = {
            "previous_commit": "a" * 40,
            "current_commit": "b" * 40,
            "changed_files": [],
        }

        self.assert_report(
            module.summarize_deployment(metadata),
            {
                "status": "available",
                "previous_commit": "a" * 40,
                "current_commit": "b" * 40,
                "changed_files_count": 0,
                "source": "local_fixture",
                "live_verified": False,
            },
        )


    def test_file_name_with_null_character(self):
        self.assert_unavailable({
            "previous_commit": "a" * 40,
            "current_commit": "b" * 40,
            "changed_files": ["example" + chr(0) + ".py"],
        })

    def test_unhashable_string_subclass(self):
        class UnhashableString(str):
            __hash__ = None

        self.assert_unavailable({
            "previous_commit": "a" * 40,
            "current_commit": "b" * 40,
            "changed_files": [UnhashableString("example.py")],
        })


    def test_metadata_dict_subclass(self):
        class CustomDict(dict):
            pass

        self.assert_unavailable(CustomDict({
            "previous_commit": "a" * 40,
            "current_commit": "b" * 40,
            "changed_files": ["example.py"],
        }))

    def test_changed_files_list_subclass(self):
        class CustomList(list):
            pass

        self.assert_unavailable({
            "previous_commit": "a" * 40,
            "current_commit": "b" * 40,
            "changed_files": CustomList(["example.py"]),
        })

    def test_sha_string_subclass(self):
        class CustomString(str):
            pass

        for field in ("previous_commit", "current_commit"):
            with self.subTest(field=field):
                metadata = {
                    "previous_commit": "a" * 40,
                    "current_commit": "b" * 40,
                    "changed_files": ["example.py"],
                }
                metadata[field] = CustomString(metadata[field])
                self.assert_unavailable(metadata)


if __name__ == "__main__":
    unittest.main()
