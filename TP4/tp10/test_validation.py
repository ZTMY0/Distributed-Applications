"""Tests unitaires de validation — TP10.3 (sans name server)."""

import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, ".")

from server_docs import DocumentService, _VALID_TOKEN


class TestDocumentValidation(unittest.TestCase):
    def setUp(self):
        self.service = DocumentService()

    def test_valid_doc_id(self):
        content = self.service.get_document_content("doc_001", _VALID_TOKEN)
        self.assertIn("Rapport annuel", content)

    def test_missing_doc_raises_key_error(self):
        with self.assertRaises(KeyError) as ctx:
            self.service.get_document_content("doc_999", _VALID_TOKEN)
        self.assertEqual(ctx.exception.args[0], "Document introuvable")

    def test_path_traversal_rejected(self):
        with self.assertRaises(ValueError) as ctx:
            self.service.get_document_content("../../etc", _VALID_TOKEN)
        self.assertEqual(str(ctx.exception), "Identifiant invalide")

    def test_int_type_rejected(self):
        with self.assertRaises(TypeError) as ctx:
            self.service.get_document_content(12345, _VALID_TOKEN)
        self.assertEqual(str(ctx.exception), "Paramètre invalide")

    def test_empty_string_rejected(self):
        with self.assertRaises(ValueError) as ctx:
            self.service.get_document_content("", _VALID_TOKEN)
        self.assertEqual(str(ctx.exception), "Identifiant invalide")

    def test_too_long_rejected(self):
        with self.assertRaises(ValueError) as ctx:
            self.service.get_document_content("a" * 100, _VALID_TOKEN)
        self.assertEqual(str(ctx.exception), "Identifiant invalide")

    def test_none_rejected(self):
        with self.assertRaises(TypeError) as ctx:
            self.service.get_document_content(None, _VALID_TOKEN)
        self.assertEqual(str(ctx.exception), "Paramètre invalide")

    def test_sql_injection_pattern_rejected(self):
        with self.assertRaises(ValueError) as ctx:
            self.service.get_document_content("doc;DROP", _VALID_TOKEN)
        self.assertEqual(str(ctx.exception), "Identifiant invalide")

    def test_invalid_token_rejected(self):
        with self.assertRaises(PermissionError) as ctx:
            self.service.get_document_content("doc_001", "bad-token")
        self.assertEqual(str(ctx.exception), "Accès refusé")

    @patch("server_docs._RATE_LIMIT_CALLS", 3)
    @patch("server_docs._RATE_LIMIT_WINDOW_SEC", 60)
    def test_rate_limit(self):
        for _ in range(3):
            self.service.list_documents(_VALID_TOKEN)
        with self.assertRaises(RuntimeError):
            self.service.list_documents(_VALID_TOKEN)


if __name__ == "__main__":
    unittest.main()
