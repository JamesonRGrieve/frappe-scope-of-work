# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the client provides for an item is copied to the scope as a provision row for that item's ID."""

from __future__ import annotations

from scope_of_work import scope
from scope_of_work.tests.test_scope import SITE, ScopeTestCase


class TestScopeofWorkProvision(ScopeTestCase):
	def test_an_items_provision_is_listed_against_its_id(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		provisions = {p.items: p.provides for p in doc.provides}
		self.assertEqual(provisions[self.rows(doc)[SITE].scope_id], "The domain.")
		self.assertIn((self.rows(doc)[SITE].scope_id, "The domain."), scope.to_scope(doc).provides)
