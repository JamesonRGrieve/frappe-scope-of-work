# SPDX-License-Identifier: AGPL-3.0-or-later
"""Every rule, layout case and output branch of the tree that test_tree.py's tour does not reach, without a bench:
`python3 -m unittest scope_of_work.tests.test_tree_paths`."""

from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET
from decimal import Decimal
from typing import Unpack

from scope_of_work import tree as t
from scope_of_work.tests.test_tree import BRANCHES, ScopeFields, entries, find, scope


def broken(items: list[t.Entry], **values: Unpack[ScopeFields]) -> list[str]:
	try:
		t.Tree(scope(items, **values))
	except t.TreeError as error:
		return error.problems
	raise AssertionError("the tree built")


def minimal() -> list[t.Entry]:
	"""One root and one item in another branch."""
	return [
		t.Entry("F1", "Root", "F", stack="ERPNext"),
		t.Entry("W1", "Site", "W", requires=["F1"], stack="WordPress"),
	]


class Refusals(unittest.TestCase):
	def test_an_item_in_a_branch_without_a_letter(self) -> None:
		items = minimal()
		items[1].branch = "Q"
		self.assertIn("W1 is in branch 'Q', which has no letter and colour", broken(items))

	def test_an_option_of_something_that_is_not_a_group(self) -> None:
		items = minimal() + [t.Entry("W2", "Option", "W", choice_of="F1", stack="ERPNext")]
		self.assertIn("W2 is an option of F1, which is not a choice group", broken(items))
		items[-1].choice_of = "Z9"
		self.assertIn("W2 is an option of Z9, which is not a choice group", broken(items))

	def test_an_option_with_prerequisites_of_its_own(self) -> None:
		items = entries()
		find(items, "H1b").requires = ["F1"]
		self.assertIn("H1b is an option; its prerequisites belong on the group H1", broken(items))

	def test_a_later_choice_group(self) -> None:
		items = entries()
		find(items, "H1").later = True
		self.assertIn("H1 is a choice group and cannot be a later item", broken(items))

	def test_a_later_item_cannot_be_priced_or_opted_into(self) -> None:
		items = entries()
		find(items, "X1").rate = Decimal("10")
		self.assertIn("X1 is a later item and cannot be priced or opted into", broken(items))
		items = entries()
		find(items, "X1").opted_in = True
		self.assertIn("X1 is a later item and cannot be priced or opted into", broken(items))

	def test_one_default_and_one_opted_in_option_per_group(self) -> None:
		items = entries()
		find(items, "H1b").default_option = True
		self.assertIn("choice group H1 has more than one default option: H1a, H1b", broken(items))
		items = entries()
		find(items, "H1a").opted_in = find(items, "H1b").opted_in = True
		self.assertIn("choice group H1 has more than one option opted in: H1a, H1b", broken(items))

	def test_option_letters_run_out(self) -> None:
		used = {"H1"} | {f"H1{c}" for c in "abcdefghijklmnopqrstuvwxyz"}
		with self.assertRaises(t.TreeError) as caught:
			t.next_id(used, "", option_of="H1")
		self.assertEqual(caught.exception.problems, ["choice group H1 has no option letters left"])


class Taking(unittest.TestCase):
	def optional_group(self) -> list[t.Entry]:
		"""An optional group G1 under the root, and W1 needing it."""
		return [
			t.Entry("F1", "Root", "F", stack="ERPNext", required=True),
			t.Entry("G1", "Mail", "W", is_choice=True, requires=["F1"]),
			t.Entry("G1a", "Hosted mail", "W", choice_of="G1", stack="Stalwart", rate=Decimal("20")),
			t.Entry("G1b", "Own mail", "W", choice_of="G1", stack="Postfix", rate=Decimal("30"), default_option=True),
			t.Entry("W1", "Newsletter", "W", requires=["G1"], stack="Listmonk"),
		]

	def test_an_optional_group_is_taken_through_an_option(self) -> None:
		items = self.optional_group()
		find(items, "W1").opted_in = True
		self.assertIn("W1 is opted in but needs G1, which is not opted in or delivered", broken(items))
		find(items, "G1a").opted_in = True
		tree = t.Tree(scope(items))
		self.assertTrue(tree.taken("G1"))
		self.assertTrue(tree.counted(find(items, "G1a")))
		self.assertFalse(tree.counted(find(items, "G1b")), "an option opted in beats the default")

	def test_a_delivered_group_is_taken(self) -> None:
		items = self.optional_group()
		find(items, "G1").delivered = True
		find(items, "W1").opted_in = True
		tree = t.Tree(scope(items))
		self.assertTrue(tree.taken("G1"))

	def test_the_default_counts_only_for_a_required_or_opted_in_group(self) -> None:
		items = self.optional_group()
		tree = t.Tree(scope(items))
		self.assertFalse(tree.counted(find(items, "G1b")))
		self.assertEqual(t.undecided_groups(tree), [], "an optional group is never undecided")
		items = self.optional_group()
		find(items, "G1").opted_in = True
		tree = t.Tree(scope(items))
		self.assertTrue(tree.counted(find(items, "G1b")))

	def test_a_required_group_whose_own_prerequisite_is_not_taken_is_not_a_problem(self) -> None:
		items = self.optional_group()
		find(items, "F1").required = False
		find(items, "G1").required = True
		tree = t.Tree(scope(items))
		self.assertTrue(tree.taken("G1"))

	def test_a_delivered_group_is_not_undecided(self) -> None:
		items = entries()
		find(items, "H1a").default_option = False
		find(items, "H1").delivered = True
		self.assertEqual(t.undecided_groups(t.Tree(scope(items))), [])

	def test_priced_and_later(self) -> None:
		tree = t.Tree(scope())
		self.assertEqual([e.id for e in tree.later()], ["X1"])
		self.assertNotIn("X1", [e.id for e in tree.priced()])
		self.assertIn("W1", [e.id for e in tree.priced()])


class EmptyTree(unittest.TestCase):
	def test_an_empty_scope_still_draws_and_writes(self) -> None:
		tree = t.Tree(scope([]))
		self.assertEqual(tree.row, {})
		ET.fromstring(t.svg(tree))
		document = t.markdown(tree)
		self.assertIn("**Branches** group items that build on each other: .", document)
		self.assertIn("1. Payment terms.", document)


class Drawing(unittest.TestCase):
	def test_every_kind_of_box(self) -> None:
		items = entries()
		find(items, "H1").required = False
		find(items, "F1").required = False
		find(items, "F1").delivered = True
		find(items, "H1b").opted_in = True
		find(items, "I1").opted_in = True  # no tags, so its "opted in" has room to print whole
		find(items, "W1").requested = find(items, "W1").recommended = True
		unused = t.Branch("Q", "Unused", "#000000")
		tree = t.Tree(t.Scope("Retail Platform", "Test Client", "2026-11-24", items, [*BRANCHES, unused]))
		drawing = t.svg(tree)
		ET.fromstring(drawing)
		self.assertIn("optional · choose one or none", drawing)
		self.assertIn(">delivered</text>", drawing)
		self.assertIn(">opted in</text>", drawing)
		self.assertIn(">opt-in</text>", drawing)
		self.assertNotIn("Unused (Q)", drawing, "a branch with no items has no legend entry")

	def test_a_required_box(self) -> None:
		self.assertIn(">required</text>", t.svg(t.Tree(scope())))


class Tiers(unittest.TestCase):
	def test_the_drawings_columns_as_a_list(self) -> None:
		tree = t.Tree(scope())
		listed = t.tiers(tree)
		self.assertEqual([label for label, _boxes in listed][:2], ["TIER 0: ROOT", "TIER 1"])
		self.assertEqual([e.id for e in listed[0][1]], ["H1"], "a choice group's options hang off the group")
		self.assertEqual([e.id for e in listed[1][1]], ["F1"])
		ids = [e.id for _label, boxes in listed for e in boxes]
		self.assertEqual(sorted(ids), sorted(e.id for e in tree.entries if not e.choice_of))
		for label, boxes in listed:
			self.assertEqual({tree.tier[e.id] for e in boxes}, {int(label.split()[1].rstrip(":"))})


class Document(unittest.TestCase):
	def test_intro_payment_terms_changes_and_general_provides(self) -> None:
		document = t.markdown(
			t.Tree(
				scope(
					intro="Hello.",
					payment_terms="Net 30",
					changes=["Our own change rule."],
					provides_general="Access to the office.",
				)
			)
		)
		self.assertIn("## 1. How this scope works\n\nHello.\n", document)
		self.assertIn("Payment terms: Net 30.", document)
		self.assertIn("- Our own change rule.", document)
		self.assertNotIn("Defects in an accepted item", document)
		self.assertIn("## 6. What the client provides\n\nAccess to the office.\n", document)
		self.assertNotIn("| Item | The client provides |", document)
		self.assertNotIn("Payment terms.", document.split("Open Points")[1])

	def test_optional_group_notes_and_delivered_marks(self) -> None:
		items = entries()
		h1 = find(items, "H1")
		h1.required, h1.note = False, "Pick where it runs."
		find(items, "F1").required = False
		find(items, "F1").delivered = True
		find(items, "F1").note = "Done last year."
		find(items, "H1b").opted_in = True
		find(items, "W1").opted_in = True
		document = t.markdown(t.Tree(scope(items)))
		self.assertIn("and at most one is taken", document)
		self.assertIn("#### H1. Hosting (choose one)\n\nPick where it runs.\n\nOptions: H1a, H1b.", document)
		self.assertIn("**Note:** Done last year.", document)
		self.assertIn("| F1 | Foundation | H1 | CAD 6,000.00 | one-time | Delivered |", document)
		self.assertIn("| H1b | ↳ Hosted |  | CAD 150.00 | per month | ◉ |", document)
		self.assertIn("| W1 | Brochure site | F1 | CAD 2,500.00 | one-time | ☑ |", document)
		self.assertIn("◉ H1b Hosted", document)
		self.assertNotIn("**Required:**", document)

	def test_requests_already_covered_need_nothing_more(self) -> None:
		items = entries()
		find(items, "W1").requested = True
		find(items, "H1a").recommended = True
		find(items, "H1a").requested = True
		document = t.markdown(t.Tree(scope(items)))
		self.assertIn("## 2. Your requests and our recommendations", document)
		self.assertNotIn("Your requests also need", document)
		self.assertIn("◯ H1a Own server  [requested]  [recommended]", document)

	def test_an_item_with_both_requirements_and_alternatives(self) -> None:
		items = entries() + [t.Entry("W4", "Loyalty", "W", requires=["W1"], any_of=["I1", "W2"], stack="ERPNext")]
		document = t.markdown(t.Tree(scope(items)))
		self.assertIn("W4 Loyalty   (and one of I1 or W2)", document)

	def test_a_branch_of_only_later_items_has_no_delivers_heading(self) -> None:
		items = entries() + [t.Entry("X2", "Robots", "H", requires=["F1"], later=True, stack="ROS")]
		items = [e for e in items if e.branch != "H" or e.id == "X2"]
		for e in items:
			e.requires = [p for p in e.requires if p != "H1"]
		document = t.markdown(t.Tree(scope(items)))
		self.assertNotIn("### Hosting branch", document)
		self.assertIn("| X2 | Robots | ROS | F1 |", document)

	def test_every_item_priced_or_none(self) -> None:
		items = [t.Entry("F1", "Root", "F", stack="ERPNext")]
		self.assertIn("1. Price of each item.", t.markdown(t.Tree(scope(items))))
		items = [t.Entry("F1", "Root", "F", stack="ERPNext", rate=Decimal("5"))]
		document = t.markdown(t.Tree(scope(items, payment_terms="Net 30")))
		self.assertIn("## 7. Open Points\n\nNone.\n", document)


if __name__ == "__main__":
	unittest.main()
