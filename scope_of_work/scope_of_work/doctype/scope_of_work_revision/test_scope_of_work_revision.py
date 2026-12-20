# SPDX-License-Identifier: AGPL-3.0-or-later
"""Record Revision keeps the scope as sent, numbered, with its document."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import frappe
from scope_of_work import scope
from scope_of_work.tests.test_scope import OWN, SITE, ScopeTestCase

if TYPE_CHECKING:
	from scope_of_work.scope_of_work.doctype.scope_of_work_revision.scope_of_work_revision import (
		ScopeofWorkRevision,
	)


class TestScopeofWorkRevision(ScopeTestCase):
	def test_recording_keeps_the_rows_and_document(self) -> None:
		doc = self.new_scope()
		scope.add_items(doc, [SITE])
		self.rows(doc)[OWN].default_option = 1
		doc.save()
		revision: ScopeofWorkRevision = cast(
			"ScopeofWorkRevision", frappe.get_doc("Scope of Work Revision", scope.record_revision(doc))
		)
		self.assertEqual((revision.scope, revision.revision), (doc.name, 1))
		self.assertEqual(revision.name, f"{doc.name}-R1")
		self.assertIn(doc.title, cast("str", revision.document))
		self.assertEqual(doc.revision, 1)
		with self.assertRaises(frappe.ValidationError):
			scope.record_revision(doc)  # nothing has changed since revision 1
