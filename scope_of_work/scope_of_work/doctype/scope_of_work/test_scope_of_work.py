# SPDX-License-Identifier: AGPL-3.0-or-later
"""A saved scope names who it is for, and its rows carry their catalogue branch."""

from __future__ import annotations

from scope_of_work import scope
from scope_of_work.tests.test_scope import GROUPS, OWN, SITE, ScopeTestCase


class TestScopeofWork(ScopeTestCase):
	def test_a_saved_scope_names_its_party_and_branches(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		self.rows(doc)[OWN].default_option = 1
		doc.insert()
		self.assertEqual(doc.prepared_for, scope.party_display(doc), "the party's name when none is given")
		self.assertEqual(self.rows(doc)[SITE].branch, GROUPS["W"])
