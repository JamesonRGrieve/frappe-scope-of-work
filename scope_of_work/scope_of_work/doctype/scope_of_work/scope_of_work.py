# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import cast

import frappe
from frappe import _
from frappe.model.document import Document
from scope_of_work import scope

DEFAULTS = ("signatory", "tax_note", "provides_general", "exclusions", "assumptions", "changes")


class ScopeofWork(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF
		from scope_of_work.scope_of_work.doctype.scope_of_work_item.scope_of_work_item import ScopeofWorkItem
		from scope_of_work.scope_of_work.doctype.scope_of_work_provision.scope_of_work_provision import (
			ScopeofWorkProvision,
		)

		assumptions: DF.LongText | None
		below_cost: DF.SmallText | None
		changes: DF.LongText | None
		client_key: DF.Data | None
		client_link: DF.Data | None
		client_responded_on: DF.Datetime | None
		company: DF.Link
		contract: DF.Link | None
		currency: DF.Link | None
		date: DF.Date
		deck_card: DF.Data | None
		exclusions: DF.LongText | None
		filed_on: DF.Datetime | None
		intro: DF.SmallText | None
		items: DF.Table[ScopeofWorkItem]
		nextcloud_folder: DF.Data | None
		open_points: DF.LongText | None
		party: DF.DynamicLink
		party_type: DF.Literal["Customer", "Lead", "Prospect"]
		payment_terms: DF.SmallText | None
		prepared_for: DF.Data | None
		price_list: DF.Link
		project: DF.Link | None
		provides: DF.Table[ScopeofWorkProvision]
		provides_general: DF.SmallText | None
		quotation: DF.Link | None
		revision: DF.Int
		signatory: DF.Data | None
		status: DF.Literal["Draft", "Sent", "Accepted", "Withdrawn"]
		subscription: DF.Link | None
		tax_note: DF.Data | None
		title: DF.Data
		total_cost: DF.Currency
		total_hours: DF.Float
		total_margin: DF.Percent
		total_monthly: DF.Currency
		total_price: DF.Currency
	# end: auto-generated types

	def before_insert(self) -> None:
		settings = frappe.get_cached_doc("Scope of Work Settings")
		for field in DEFAULTS:
			if not self.get(field) and settings.get(field):
				self.set(field, settings.get(field))

	def validate(self) -> None:
		if not self.prepared_for:
			self.prepared_for = scope.party_display(self)
		for row in self.items:
			if not row.branch:
				row.branch = cast("str | None", frappe.get_cached_value("Item", row.item_code, "item_group"))
			if not row.item_name:
				row.item_name = cast("str | None", frappe.get_cached_value("Item", row.item_code, "item_name"))
		scope.apply_stack_rules(self)
		self.keep_sent_ids()
		scope.estimate(self, scope.build(self))

	def on_update(self) -> None:
		"""Sending the scope records a revision, unless nothing changed since the last one."""
		before = self.get_doc_before_save()
		if self.status != "Sent" or (before and before.status == "Sent"):
			return
		revision, draft, _changes = scope.revision_state(self)
		if revision == 0 or draft:
			scope.record_revision(self)

	def keep_sent_ids(self) -> None:
		"""Once a scope has gone to the client its IDs are the join to the quote, contract and invoices."""
		before = self.get_doc_before_save()
		if not before or before.status not in scope.FROZEN:
			return
		now = {row.scope_id: row.item_code for row in self.items}
		for row in before.items:
			if now.get(row.scope_id) != row.item_code:
				frappe.throw(
					_(
						"{0} ({1}) went to the client with this ID. Tick Withdrawn instead of removing or renumbering it."
					).format(row.scope_id, row.item_code)
				)
