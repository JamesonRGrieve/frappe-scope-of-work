# SPDX-License-Identifier: AGPL-3.0-or-later
from frappe.model.document import Document


class ScopeItemStackRule(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		parent: DF.Data
		parentfield: DF.Data
		parenttype: DF.Data
		use_stack: DF.Link
		when_present: DF.Link
	# end: auto-generated types

	pass
