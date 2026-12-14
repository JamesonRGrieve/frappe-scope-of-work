# SPDX-License-Identifier: AGPL-3.0-or-later
"""An item's stack rule proposes another component when the scope already uses the one it names."""

from __future__ import annotations

from scope_of_work import scope
from scope_of_work.tests.test_scope import FILES, PASSWORDS, ScopeTestCase


class TestScopeItemStackRule(ScopeTestCase):
	def test_the_rule_follows_what_the_scope_is_built_on(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [PASSWORDS])
		self.assertEqual(self.rows(doc)[PASSWORDS].stack, "Vaultwarden", "no Nextcloud: the item's own stack")
		scope.add_items(doc, [FILES])
		scope.apply_stack_rules(doc)
		self.assertEqual(self.rows(doc)[PASSWORDS].stack, "Nextcloud Passwords", "Nextcloud present: the rule's")
