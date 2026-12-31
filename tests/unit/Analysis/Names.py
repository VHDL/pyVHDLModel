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
# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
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
"""Tests for the values of literals, enumeration literals and constants, and for the lookup of names."""
from pyTooling.Testing          import Testcase

from pyVHDLModel.Analysis.Names import NameResolver, StaticValue, enclosingRegionOf
from pyVHDLModel.Base           import Direction, SimpleRange
from pyVHDLModel.Concurrent     import ProcessStatement
from pyVHDLModel.Declaration    import Alias
from pyVHDLModel.DesignUnit     import Architecture
from pyVHDLModel.Expression     import AdditionExpression, CharacterEnumerationLiteral, CharacterLiteral, \
                                       EnumerationLiteral, HexadecimalBitStringLiteral, IntegerLiteral, StringLiteral, \
                                       SubExpression
from pyVHDLModel.Name           import SelectedName, SimpleName
from pyVHDLModel.Object         import Constant
from pyVHDLModel.Sequential     import IndexedChoice, RangedChoice
from pyVHDLModel.Symbol         import SimpleObjectOrFunctionCallSymbol
from pyVHDLModel.Type           import EnumeratedType, Subtype

from tests.unit                 import _entitySymbol, _signal, _subtypeSymbol
from tests.unit.Analysis        import _name


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class Values(Testcase):
	"""Values in a process of an architecture, without a previous analysis of the design."""

	_process: ProcessStatement

	def setUp(self) -> None:
		def constant(identifier: str, value) -> Constant:
			"""``constant <identifier> : bit := <value>;``"""
			return Constant((identifier, ), _subtypeSymbol("bit"), value)

		self._process = ProcessStatement("proc")
		Architecture("rtl", _entitySymbol("e"), declaredItems=[
			EnumeratedType("t", [EnumerationLiteral(name) for name in ("Idle", "Run", "Done")]),
			Subtype("ts", _subtypeSymbol("t")),
			constant("C_IDLE", _name("Idle")),
			constant("C_FIRST", _name("C_IDLE")),
			constant("C_ZERO", StringLiteral("0000")),
			constant("C_SUM", AdditionExpression(IntegerLiteral(1), IntegerLiteral(2))),
			constant("C_LOOP", _name("C_LOOP")),
			Alias("A_RUN", _name("Run"))
		], statements=[self._process])

	def _value(self, expression) -> str:
		"""The value of an expression as text."""
		return repr(NameResolver().ValueOf(expression, self._process))

	def test_Literals(self) -> None:
		self.assertEqual("StaticValue: '1'", self._value(SubExpression(CharacterLiteral("1"))))
		self.assertEqual("StaticValue: 7", self._value(IntegerLiteral(7)))
		self.assertEqual("StaticValue: \"0000\"", self._value(StringLiteral("0000")))
		self.assertEqual("StaticValue: \"0000\"", self._value(HexadecimalBitStringLiteral("0")))

	def test_Names(self) -> None:
		"""A constant and an alias have the value of what they name."""
		self.assertEqual("StaticValue: idle", self._value(_name("IDLE")))
		self.assertEqual("StaticValue: idle", self._value(_name("c_first")))
		self.assertEqual("StaticValue: run", self._value(_name("a_run")))
		self.assertEqual("StaticValue: \"0000\"", self._value(_name("C_ZERO")))

	def test_Unknown(self) -> None:
		"""The value of another expression isn't known."""
		self.assertEqual("StaticValue: c_sum?", self._value(_name("C_SUM")))
		self.assertEqual("StaticValue: c_loop?", self._value(_name("C_LOOP")))
		self.assertEqual("StaticValue: unknown?", self._value(_name("Unknown")))
		self.assertEqual("StaticValue: r.e?", self._value(
			SimpleObjectOrFunctionCallSymbol(SelectedName("e", SimpleName("r")))
		))

	def test_Value(self) -> None:
		value = StaticValue("idle", True)

		self.assertEqual("idle", value.Key)
		self.assertTrue(value.IsKnown)

	def _choice(self, choice) -> object:
		"""The values of a choice as text, or ``None``."""
		values = NameResolver().ValuesOf(choice, self._process)
		return None if values is None else [value.Key for value in values]

	def test_Choices(self) -> None:
		"""Ranges of enumeration literals and integers are expanded."""
		def rng(left, direction: Direction, right) -> RangedChoice:
			"""``<left> <direction> <right>``"""
			return RangedChoice(SimpleRange(left, right, direction))

		self.assertListEqual(["run"], self._choice(IndexedChoice(_name("Run"))))
		self.assertListEqual(["idle", "run"], self._choice(rng(_name("Idle"), Direction.To, _name("Run"))))
		self.assertListEqual(["run", "done"], self._choice(rng(_name("Done"), Direction.DownTo, _name("Run"))))
		self.assertListEqual(["2", "3", "4"], self._choice(rng(IntegerLiteral(2), Direction.To, IntegerLiteral(4))))
		self.assertIsNone(self._choice(rng(IntegerLiteral(0), Direction.To, IntegerLiteral(1024))))
		self.assertIsNone(self._choice(rng(_name("Unknown"), Direction.To, _name("Run"))))
		self.assertIsNone(self._choice(IndexedChoice(_name("ts"))))

	def test_EnumeratedType(self) -> None:
		"""A subtype is followed. A type with character literals isn't returned."""
		architecture = self._process.Parent
		bit =          EnumeratedType("b", [CharacterEnumerationLiteral("0"), CharacterEnumerationLiteral("1")])
		architecture.AddDeclaredItem(bit)
		for subtype, expected in (
			("t",       architecture.DeclaredItems[0]),
			("ts",      architecture.DeclaredItems[0]),
			("b",       None),
			("unknown", None)
		):
			with self.subTest(subtype=subtype):
				signal = _signal(f"s_{subtype}", subtype)
				architecture.AddDeclaredItem(signal)

				self.assertIs(expected, NameResolver().EnumeratedTypeOf(signal))

	def test_EnclosingRegion(self) -> None:
		architecture = self._process.Parent

		self.assertIs(architecture, enclosingRegionOf(self._process))
		self.assertIs(architecture, enclosingRegionOf(architecture.DeclaredItems[0]))
		self.assertIsNone(enclosingRegionOf(architecture))
