# SPDX-License-Identifier: AGPL-3.0-or-later
"""A package row marked as a recommendation adds its item highlighted as recommended."""

from __future__ import annotations

import frappe

from scope_of_work import scope
from scope_of_work.tests.test_scope import ANALYTICS, SITE, ScopeTestCase

NAME = "_Test SOW Package Item Doctype"


class TestScopePackageItem(ScopeTestCase):
	def test_a_recommended_row_is_recommended_on_the_scope(self) -> None:
		frappe.db.delete("Scope Package", {"name": NAME})
		frappe.get_doc(
			{
				"doctype": "Scope Package",
				"package_name": NAME,
				"description": "A site, with analytics recommended.",
				"items": [{"item_code": SITE}, {"item_code": ANALYTICS, "recommended": 1}],
			}
		).insert()
		doc = self.new_scope()
		scope.add_package(doc, NAME)
		self.assertTrue(self.rows(doc)[ANALYTICS].recommended)
		self.assertFalse(self.rows(doc)[SITE].recommended)
