#!/usr/bin/env python3
"""
Unit tests for ConsoleLinterReporter

"""

import logging
import unittest
import uuid

from megalinter import config
from megalinter.reporters.ConsoleLinterReporter import ConsoleLinterReporter


class FakeLinter:
    def __init__(self, request_id, total_number_errors, return_code, threshold):
        self.request_id = request_id
        self.name = "PYTHON_FAKE"
        self.descriptor_id = "PYTHON"
        self.linter_name = "fake"
        self.is_plugin = False
        self.status = "error"
        self.return_code = return_code
        self.number_errors = 1
        self.total_number_errors = total_number_errors
        self.total_number_warnings = 0
        self.disable_errors_if_less_than = threshold
        self.elapsed_time_s = 1.0
        self.config_file = None
        self.config_file_error = None
        self.ignore_file_label = None
        self.ignore_file_error = None
        self.cli_lint_mode = "project"
        self.files_lint_results = []
        self.lint_cwd_log = "."
        self.lint_command_log = ["fake ."]
        self.log_lines_pre = []
        self.log_lines_post = []
        self.stdout = "fake output"
        self.stdout_human = None
        self.llm_suggestion = None

    def get_linter_version(self):
        return "1.0.0"


class ConsoleLinterReporterTest(unittest.TestCase):
    def setUp(self):
        self.request_id = str(uuid.uuid1())
        config.init_config(self.request_id, None, {})
        self.addCleanup(config.delete, self.request_id)

    def status_line(self, total_number_errors, return_code, threshold):
        linter = FakeLinter(
            self.request_id, total_number_errors, return_code, threshold
        )
        reporter = ConsoleLinterReporter({"master": linter, "report_folder": None})
        with self.assertLogs(level=logging.INFO) as logs:
            reporter.produce_report()
        return logs.records[0].getMessage()

    # N errors already fail with <LINTER_KEY>_DISABLE_ERRORS_IF_LESS_THAN: N, so the
    # status line must not present N as an allowed maximum (issue #9777)
    def test_threshold_reached_is_not_shown_as_allowed_maximum(self):
        line = self.status_line(total_number_errors=3, return_code=1, threshold=3)
        self.assertIn("❌", line)
        self.assertIn("Found 3 error(s) (fewer than 3 allowed)", line)
        self.assertNotIn("max 3 allowed", line)

    def test_errors_under_threshold(self):
        line = self.status_line(total_number_errors=2, return_code=0, threshold=3)
        self.assertIn("☑️", line)
        self.assertIn("Found 2 error(s) (fewer than 3 allowed)", line)

    def test_no_threshold_has_no_suffix(self):
        line = self.status_line(total_number_errors=3, return_code=1, threshold=None)
        self.assertIn("Found 3 error(s) and 0 warning(s)", line)
        self.assertNotIn("allowed", line)
