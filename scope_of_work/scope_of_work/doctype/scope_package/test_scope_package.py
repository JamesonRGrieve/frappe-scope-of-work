# SPDX-License-Identifier: AGPL-3.0-or-later
"""A package needs what it is for, and adds its items to a scope in one go."""

from __future__ import annotations

import frappe

from scope_of_work import scope
from scope_of_work.tests.test_scope import INTAKE, SITE, ScopeTestCase

NAME = "_Test SOW Package Doctype"


class TestScopePackage(ScopeTestCase):
	def setUp(self) -> None:
		frappe.db.delete("Scope Package", {"name": NAME})

	def test_a_package_needs_a_description(self) -> None:
		package = frappe.get_doc({"doctype": "Scope Package", "package_name": NAME, "items": [{"item_code": SITE}]})
		with self.assertRaises(frappe.MandatoryError):
			package.insert()

	def test_a_package_adds_its_items(self) -> None:
		frappe.get_doc(
			{
				"doctype": "Scope Package",
				"package_name": NAME,
				"description": "A site and an intake form.",
				"items": [{"item_code": SITE}, {"item_code": INTAKE}],
			}
		).insert()
		doc = self.new_scope()
		scope.add_package(doc, NAME)
		self.assertLessEqual({SITE, INTAKE}, set(self.rows(doc)))
