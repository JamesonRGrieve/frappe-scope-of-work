# SPDX-License-Identifier: AGPL-3.0-or-later
"""An item's suggestion rows are offered for a scope that has the item and not yet the suggestion."""

from __future__ import annotations

from scope_of_work import scope
from scope_of_work.tests.test_scope import ANALYTICS, SITE, ScopeTestCase


class TestScopeItemSuggestion(ScopeTestCase):
	def test_a_suggestion_is_offered_with_its_reason(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		offered = {s["item_code"]: s for s in scope.suggestions(doc)}
		self.assertEqual(offered[ANALYTICS]["reasons"], ["See which pages bring customers in."])
		scope.add_items(doc, [ANALYTICS])
		self.assertNotIn(ANALYTICS, {s["item_code"] for s in scope.suggestions(doc)}, "taken: no longer offered")
