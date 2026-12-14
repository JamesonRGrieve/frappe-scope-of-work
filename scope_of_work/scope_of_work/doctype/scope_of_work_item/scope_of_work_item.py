# SPDX-License-Identifier: AGPL-3.0-or-later
from frappe.model.document import Document


class ScopeofWorkItem(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		acceptance: DF.SmallText | None
		any_of: DF.Data | None
		branch: DF.Link | None
		charge: DF.Literal["One-time", "Per month"]
		choice_of: DF.Data | None
		cost: DF.Currency
		default_option: DF.Check
		delivered: DF.Check
		delivers: DF.LongText | None
		hours: DF.Float
		is_choice_group: DF.Check
		item_code: DF.Link
		item_name: DF.Data | None
		later: DF.Check
		margin: DF.Percent
		note: DF.SmallText | None
		opted_in: DF.Check
		parent: DF.Data
		parentfield: DF.Data
		parenttype: DF.Data
		rate: DF.Currency
		reason: DF.SmallText | None
		recommended: DF.Check
		requested: DF.Check
		required: DF.Check
		requires: DF.Data | None
		scope_id: DF.Data
		stack: DF.Link | None
		withdrawn: DF.Check
	# end: auto-generated types

	pass
