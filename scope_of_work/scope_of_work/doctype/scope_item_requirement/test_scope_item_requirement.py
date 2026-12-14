# SPDX-License-Identifier: AGPL-3.0-or-later
"""A catalogue item's requirement rows pull their items into a scope with it."""

from __future__ import annotations

from scope_of_work import scope
from scope_of_work.tests.test_scope import FOUNDATION, HOSTING, SITE, ScopeTestCase


class TestScopeItemRequirement(ScopeTestCase):
	def test_a_requirement_comes_with_its_item(self) -> None:
		taken = scope.with_prerequisites([SITE])
		self.assertIn(FOUNDATION, taken, "the site's requirement row")
		self.assertIn(HOSTING, taken, "and the foundation's own, in turn")
		self.assertLess(taken.index(FOUNDATION), taken.index(SITE), "a prerequisite comes first")
