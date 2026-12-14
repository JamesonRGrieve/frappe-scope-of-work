# SPDX-License-Identifier: AGPL-3.0-or-later
"""The settings' terms are copied into a scope once, when it is created; later edits leave it alone."""

from __future__ import annotations

import frappe

from scope_of_work import scope
from scope_of_work.tests.test_scope import OWN, SITE, ScopeTestCase


class TestScopeofWorkSettings(ScopeTestCase):
	def test_terms_are_copied_at_creation_only(self) -> None:
		settings = frappe.get_single("Scope of Work Settings")
		settings.tax_note = "Plus GST."
		settings.save()
		try:
			doc = self.new_scope()
			scope.add_items(doc, [SITE])
			self.rows(doc)[OWN].default_option = 1
			doc.insert()
			settings.tax_note = "Plus HST."
			settings.save()
			doc.reload()
			doc.save()
		finally:
			settings.tax_note = ""
			settings.save()
		self.assertEqual(doc.tax_note, "Plus GST.", "a saved scope keeps the terms it was created with")
