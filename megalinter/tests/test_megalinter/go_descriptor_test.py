#!/usr/bin/env python3
"""Unit tests for the GO descriptor and its linters."""

import os
import tempfile
import unittest
import uuid

import yaml
from megalinter import config, linter_factory, utils

NO_GO_MODULE_ERROR = "[GO_GOLANGCI_LINT_ERROR_NO_GO_MODULE]"

# Linters enabled by golangci-lint when a configuration does not set linters.default
GOLANGCI_LINT_STANDARD_LINTERS = [
    "errcheck",
    "govet",
    "ineffassign",
    "staticcheck",
    "unused",
]


class GoDescriptorTest(unittest.TestCase):
    def setUp(self):
        self.request_id = str(uuid.uuid1())
        config.init_config(self.request_id, None, {})

    def tearDown(self):
        config.delete(self.request_id)

    def _build_golangci_lint(self, workspace):
        rules_dir = os.path.join(workspace, ".github", "linters")
        os.makedirs(rules_dir, exist_ok=True)
        return linter_factory.build_linter(
            "GO",
            "golangci-lint",
            {
                "default_linter_activation": True,
                "enable_descriptors": [],
                "enable_linters": [],
                "disable_descriptors": [],
                "disable_linters": [],
                "disable_errors_linters": [],
                "github_workspace": workspace,
                "workspace": workspace,
                "linter_rules_path": rules_dir,
                "default_rules_location": utils.get_default_rules_location(),
                "post_linter_status": True,
                "request_id": self.request_id,
            },
        )

    def _apply_common_linter_errors(self, return_code, output):
        with tempfile.TemporaryDirectory() as tmp_workspace:
            golangci_lint = self._build_golangci_lint(tmp_workspace)
            return golangci_lint.apply_common_linter_errors(return_code, output)

    def test_golangci_lint_go_mod_in_subfolder_gets_guidance(self):
        output = (
            'level=error msg="[linters_context] typechecking error: pattern ./...: '
            "directory prefix . does not contain main module or its selected "
            'dependencies"'
        )
        return_code, stdout = self._apply_common_linter_errors(7, output)
        self.assertEqual(return_code, 7)
        self.assertTrue(stdout.startswith(output))
        self.assertIn(NO_GO_MODULE_ERROR, stdout)
        self.assertIn("go.mod", stdout)
        self.assertIn("go.work", stdout)
        self.assertIn("GO_GOLANGCI_LINT_ARGUMENTS", stdout)

    def test_golangci_lint_subfolder_argument_outside_module_gets_guidance(self):
        output = (
            'level=error msg="[linters_context] typechecking error: pattern '
            "./src/...: directory prefix src does not contain main module or its "
            'selected dependencies"'
        )
        _, stdout = self._apply_common_linter_errors(7, output)
        self.assertIn(NO_GO_MODULE_ERROR, stdout)

    def test_golangci_lint_go_work_without_root_module_gets_guidance(self):
        output = (
            'level=error msg="[linters_context] typechecking error: pattern ./...: '
            "directory prefix . does not contain modules listed in go.work or "
            'their selected dependencies"'
        )
        _, stdout = self._apply_common_linter_errors(7, output)
        self.assertIn(NO_GO_MODULE_ERROR, stdout)

    def test_golangci_lint_no_go_files_gets_guidance(self):
        output = (
            'level=error msg="Running error: context loading failed: no go files '
            'to analyze: running `go mod tidy` may solve the problem"'
        )
        _, stdout = self._apply_common_linter_errors(5, output)
        self.assertIn(NO_GO_MODULE_ERROR, stdout)

    def test_golangci_lint_findings_get_no_module_guidance(self):
        output = "\n".join(
            [
                "golang_bad_01.go:7:2: ineffectual assignment to value (ineffassign)",
                "\tvalue = 2",
                "\t^",
                "golang_bad_02.go:3:6: func unusedHelper is unused (unused)",
                "func unusedHelper() int {",
                "     ^",
                "2 issues:",
                "* ineffassign: 1",
                "* unused: 1",
            ]
        )
        return_code, stdout = self._apply_common_linter_errors(1, output)
        self.assertEqual(return_code, 1)
        self.assertEqual(stdout, output)

    def test_golangci_lint_default_config_keeps_standard_linters(self):
        default_config_file = os.path.join(
            utils.get_default_rules_location(), ".golangci.yml"
        )
        with open(default_config_file, "r", encoding="utf-8") as f:
            default_config = yaml.safe_load(f)

        self.assertEqual(default_config["linters"]["default"], "none")
        for linter_name in GOLANGCI_LINT_STANDARD_LINTERS:
            self.assertIn(linter_name, default_config["linters"]["enable"])
