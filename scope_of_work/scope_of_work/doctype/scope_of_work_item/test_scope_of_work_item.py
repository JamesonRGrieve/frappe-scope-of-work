# SPDX-License-Identifier: AGPL-3.0-or-later
"""A scope row is the catalogue item copied for this client: its ID, price, stack and wording."""

from __future__ import annotations

from scope_of_work import scope
from scope_of_work.tests.test_scope import SITE, ScopeTestCase


class TestScopeofWorkItem(ScopeTestCase):
	def test_a_row_copies_its_catalogue_item(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [SITE], requested=True)
		row = self.rows(doc)[SITE]
		self.assertEqual((row.scope_id, row.rate, row.stack), ("W1", 2500, "WordPress"))
		self.assertEqual((row.hours, row.cost), (12, 3000))
		self.assertTrue(row.requested)
		self.assertEqual(row.charge, "One-time")
