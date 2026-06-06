"""Vérifie que les méthodes internes ne sont pas exposées à distance."""

import unittest

from Pyro5.server import _get_exposed_members

from defensive_document_service import DefensiveDocumentService
from naive_document_service import NaiveDocumentService


class TestExposurePolicy(unittest.TestCase):
    def test_defensive_public_methods_exposed(self):
        members = _get_exposed_members(DefensiveDocumentService, only_exposed=True)
        self.assertIn("get", members["methods"])
        self.assertIn("list_documents", members["methods"])

    def test_defensive_internal_methods_not_exposed(self):
        members = _get_exposed_members(DefensiveDocumentService, only_exposed=True)
        for method in ("_reset", "_get_secret_config", "_check_token", "_validate_key"):
            self.assertNotIn(method, members["methods"])

    def test_naive_reset_is_exposed_vulnerability(self):
        members = _get_exposed_members(NaiveDocumentService, only_exposed=True)
        self.assertIn("reset", members["methods"])
        self.assertIn("get", members["methods"])


if __name__ == "__main__":
    unittest.main()
