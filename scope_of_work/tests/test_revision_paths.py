# SPDX-License-Identifier: AGPL-3.0-or-later
"""The change-list cases test_revisions.py does not reach, without a bench:
`python3 -m unittest scope_of_work.tests.test_revision_paths`."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from scope_of_work import revisions
from scope_of_work.tests.test_revisions import row


class Diff(unittest.TestCase):
	def test_withdrawn_rows_are_quiet(self) -> None:
		old = [row("W1", withdrawn=1), row("W2", withdrawn=1)]
		new = [row("W1", withdrawn=1), row("W3", withdrawn=1)]
		self.assertEqual(revisions.diff(old, new), [], "added withdrawn, still withdrawn, removed while withdrawn")

	def test_charge_prerequisites_and_opt_in(self) -> None:
		old = [row("W1"), row("W2")]
		new = [row("W1", charge="Per month", requires="F1"), row("W2", opted_in=1)]
		self.assertEqual(
			revisions.diff(old, new),
			[
				"W1 Item W1: now charged per month (was one-time).",
				"W1 Item W1: prerequisites changed.",
				"W2 Item W2: opted in.",
			],
		)

	def test_groups_and_later_items_carry_no_price(self) -> None:
		old = [row("H1", is_choice_group=1, rate=0), row("X1", later=1, rate=0)]
		new = [row("H1", is_choice_group=1, rate=5, charge="Per month"), row("X1", later=1, rate=5)]
		self.assertEqual(revisions.diff(old, new), [])

	def test_a_stack_named_for_the_first_time(self) -> None:
		self.assertEqual(
			revisions.diff([row("W1", stack="")], [row("W1", stack="WordPress")]),
			["W1 Item W1: now built on WordPress (was not named)."],
		)


class Snapshot(unittest.TestCase):
	def test_a_document_row_reads_like_a_dict(self) -> None:
		document_row = SimpleNamespace(scope_id="W1", item_name="Site", rate=None, delivers=" One \n")
		self.assertEqual(
			revisions.snapshot_row(document_row),
			{
				"id": "W1",
				"name": "Site",
				"stack": "",
				"rate": 0.0,
				"charge": "",
				"requires": "",
				"any_of": "",
				"delivers": "One",
				"acceptance": "",
				"note": "",
				"later": False,
				"opted_in": False,
				"withdrawn": False,
				"is_choice_group": False,
			},
		)


if __name__ == "__main__":
	unittest.main()
