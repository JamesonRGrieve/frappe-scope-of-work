# SPDX-License-Identifier: AGPL-3.0-or-later
from frappe.model.document import Document


class ScopeStackComponent(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		component_name: DF.Data
		description: DF.SmallText | None
	# end: auto-generated types

	pass
