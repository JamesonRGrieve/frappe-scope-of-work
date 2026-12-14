// SPDX-License-Identifier: AGPL-3.0-or-later
// The items as sent, as the table the server built (escaped there); the raw snapshot stays in a collapsed section.
frappe.ui.form.on("Scope of Work Revision", {
	refresh(frm) {
		frm.fields_dict.items_as_sent.$wrapper.html(frm.doc.__onload?.items_table || "");
	},
});
