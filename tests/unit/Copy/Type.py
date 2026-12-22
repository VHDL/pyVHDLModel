# ==================================================================================================================== #
#             __     ___   _ ____  _     __  __           _      _                                                     #
#   _ __  _   \ \   / / | | |  _ \| |   |  \/  | ___   __| | ___| |                                                    #
#  | '_ \| | | \ \ / /| |_| | | | | |   | |\/| |/ _ \ / _` |/ _ \ |                                                    #
#  | |_) | |_| |\ V / |  _  | |_| | |___| |  | | (_) | (_| |  __/ |                                                    #
#  | .__/ \__, | \_/  |_| |_|____/|_____|_|  |_|\___/ \__,_|\___|_|                                                    #
#  |_|    |___/                                                                                                        #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
#
"""
Copy tests for types and their parts (:mod:`pyVHDLModel.Type`).
"""
from pyTooling.Testing      import Testcase

from pyVHDLModel            import Type as TypeModule
from pyVHDLModel.Base       import Direction, SimpleRange
from pyVHDLModel.Expression import EnumerationLiteral, IntegerLiteral, PhysicalIntegerLiteral
from pyVHDLModel.Sequential import ReturnStatement
from pyVHDLModel.Subprogram import FunctionDeclaration, FunctionBody
from pyVHDLModel.Type       import AnonymousType, EnumeratedType, FullType, PhysicalType, PhysicalUnit, ProtectedType, \
                                   ProtectedTypeBody, RecordTypeElement

from tests.unit             import _Element, _subtypeSymbol, _variable
from tests.unit.Copy        import _concreteModelClasses, _copyAboveConstructor


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class CopyMethods(Testcase):
	def test_Constructor(self) -> None:
		"""Every type class has a ``Copy()`` calling its own constructor, the record type element class too."""
		classes = _concreteModelClasses(TypeModule)

		self.assertIn(ProtectedTypeBody, classes)
		self.assertIn(RecordTypeElement, classes)
		self.assertListEqual([], _copyAboveConstructor(classes))


class Types(Testcase):
	def test_FullType(self) -> None:
		original = FullType("t", "Documentation.", _Element())

		copy = original.Copy()

		self.assertIs(FullType, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertEqual("t", copy.Identifier)
		self.assertEqual("Documentation.", copy.Documentation)

	def test_Anonymous(self) -> None:
		"""``type node;``: an incomplete type."""
		original = AnonymousType("node", parent=_Element())

		copy = original.Copy()

		self.assertIs(AnonymousType, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertEqual("node", copy.Identifier)

	def test_Enumerated(self) -> None:
		"""``type state is (idle, busy);``: the literals are copies."""
		original = EnumeratedType("state", [EnumerationLiteral("idle"), EnumerationLiteral("busy")], "Documentation.")

		copy = original.Copy()

		self.assertIs(EnumeratedType, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertListEqual(["idle", "busy"], [literal.Value for literal in copy.Literals])
		for originalLiteral, literal in zip(original.Literals, copy.Literals):
			self.assertIsNot(originalLiteral, literal)
			self.assertIs(copy, literal.Parent)

	def test_Physical(self) -> None:
		"""``type distance is range 0 to 1000 units um; mm = 1000 um; end units;``: range and units are copies."""
		original = PhysicalType(
			"distance",
			SimpleRange(IntegerLiteral(0), IntegerLiteral(1000), Direction.To),
			PhysicalUnit("um"),
			[PhysicalUnit("mm", PhysicalIntegerLiteral(1000, "um"))]
		)

		copy = original.Copy()

		self.assertIs(PhysicalType, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNot(original.Range, copy.Range)
		self.assertIsNot(original.PrimaryUnit, copy.PrimaryUnit)
		self.assertIs(copy, copy.PrimaryUnit.Parent)
		self.assertEqual("mm", copy.SecondaryUnits[0].Identifier)
		self.assertIs(copy, copy.SecondaryUnits[0].Parent)

	def test_PhysicalUnit(self) -> None:
		"""``mm = 1000 um``: the value is a copy."""
		original = PhysicalUnit("mm", PhysicalIntegerLiteral(1000, "um"), documentation="Documentation.", parent=_Element())

		copy = original.Copy()

		self.assertIs(PhysicalUnit, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertIsNot(original.Value, copy.Value)
		self.assertIs(copy, copy.Value.Parent)

	def test_PhysicalUnit_Primary(self) -> None:
		"""The primary unit has no value."""
		copy = PhysicalUnit("um").Copy()

		self.assertIsNone(copy.Value)

	def test_Protected(self) -> None:
		"""``type pt is protected function get return T; end protected;``: the methods are copies."""
		original = ProtectedType("pt", [FunctionDeclaration("get", _subtypeSymbol("T"))], "Documentation.")

		copy = original.Copy()

		self.assertIs(ProtectedType, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertIsNot(original.Methods[0], copy.Methods[0])
		self.assertIs(copy, copy.Methods[0].Parent)

	def test_ProtectedBody(self) -> None:
		"""A protected type body's declared items are copies, a method body with its statements."""
		original = ProtectedTypeBody(
			"pt",
			[_variable("value", "T"), FunctionBody("get", _subtypeSymbol("T"), statements=[ReturnStatement()])]
		)

		copy = original.Copy()

		self.assertIs(ProtectedTypeBody, type(copy))
		self.assertIsNone(copy.Parent)
		for originalItem, item in zip(original.DeclaredItems, copy.DeclaredItems):
			self.assertIsNot(originalItem, item)
			self.assertIs(copy, item.Parent)

		self.assertIs(copy.Methods[0], copy.Methods[0].Statements[0].Parent)


class RecordTypeElements(Testcase):
	def test_Copy(self) -> None:
		subtype = _subtypeSymbol("bit")
		original = RecordTypeElement(("a", "b"), subtype, "Documentation.", _Element())

		copy = original.Copy()

		self.assertIs(RecordTypeElement, type(copy))
		self.assertIsNot(original, copy)
		self.assertIsNone(copy.Parent)
		self.assertTupleEqual(("a", "b"), copy.Identifiers)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertIsNot(subtype, copy.Subtype)
		self.assertIsNot(subtype.Name, copy.Subtype.Name)
		self.assertEqual("bit", copy.Subtype.Name.Identifier)
