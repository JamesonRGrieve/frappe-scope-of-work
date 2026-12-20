# SPDX-License-Identifier: AGPL-3.0-or-later
"""A stack component is named by its name, and names what a scope row is built on."""

from __future__ import annotations

from typing import cast

import frappe
from scope_of_work import scope
from scope_of_work.tests.test_scope import SITE, ScopeTestCase


class TestScopeStackComponent(ScopeTestCase):
	def test_a_component_is_named_by_its_name(self) -> None:
		self.assertTrue(frappe.db.exists("Scope Stack Component", "WordPress"))
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		self.assertEqual(
			frappe.get_doc("Scope Stack Component", cast("str", self.rows(doc)[SITE].stack)).name, "WordPress"
		)
