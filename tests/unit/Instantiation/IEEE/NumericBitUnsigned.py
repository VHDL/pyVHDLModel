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
"""Tests for pyVHDLModel.IEEE.NumericBitUnsignedPkg."""
from pyTooling.Testing       import Testcase
from pyTooling.Warning       import WarningCollector

from pyVHDLModel             import Design, VHDLVersion
from pyVHDLModel.Base        import Mode
from pyVHDLModel.Declaration import Alias
from pyVHDLModel.Expression  import StringLiteral
from pyVHDLModel.Interface   import ParameterConstantInterfaceItem
from pyVHDLModel.Object      import Constant
from pyVHDLModel.Subprogram  import Function, Operator
from pyVHDLModel.IEEE        import Numeric_Bit_Unsigned


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class NumericBitUnsigneds(Testcase):
	"""Package ``ieee.numeric_bit_unsigned`` (IEEE Std 1076-2008, 16.8)."""

	def test_Declarations(self) -> None:
		"""The constant first, then 81 functions and 4 aliases; all with the package as parent."""
		numericBitUnsigned = Numeric_Bit_Unsigned()
		declarations =       numericBitUnsigned.DeclaredItems

		self.assertIsInstance(declarations[0], Constant)
		self.assertTupleEqual(("copyrightnotice", ), declarations[0].Identifiers)
		self.assertEqual(81, len([declaration for declaration in declarations if isinstance(declaration, Function)]))
		self.assertEqual(4, len([declaration for declaration in declarations if isinstance(declaration, Alias)]))
		self.assertEqual(86, len(declarations))
		for declaration in declarations:
			self.assertIs(numericBitUnsigned, declaration.Parent)

	def test_Overloads(self) -> None:
		"""The number of overloads per designator."""
		numericBitUnsigned = Numeric_Bit_Unsigned()

		self.assertDictEqual(
			{
				"+": 5, "-": 5, "*": 3, "/": 3, "rem": 3, "mod": 3, "find_leftmost": 1, "find_rightmost": 1,
				">": 3, "<": 3, "<=": 3, ">=": 3, "=": 3, "/=": 3, "minimum": 3, "maximum": 3,
				"?>": 3, "?<": 3, "?<=": 3, "?>=": 3, "?=": 3, "?/=": 3,
				"shift_left": 1, "shift_right": 1, "rotate_left": 1, "rotate_right": 1,
				"sll": 1, "srl": 1, "rol": 1, "ror": 1, "sla": 1, "sra": 1,
				"resize": 2, "to_integer": 1, "to_bitvector": 2
			},
			{identifier: len(overloads) for identifier, overloads in numericBitUnsigned.Functions.items()}
		)
		self.assertDictEqual({}, numericBitUnsigned.Procedures)

	def test_Operators(self) -> None:
		"""A function with an operator symbol is an :class:`Operator`, the others aren't."""
		numericBitUnsigned = Numeric_Bit_Unsigned()

		for identifier in ("+", "mod", ">", "?=", "sll", "sra"):
			for function in numericBitUnsigned.Functions[identifier]:
				self.assertIsInstance(function, Operator)

		for identifier in ("find_leftmost", "minimum", "shift_left", "resize", "to_integer", "to_bitvector"):
			for function in numericBitUnsigned.Functions[identifier]:
				self.assertNotIsInstance(function, Operator)

	def test_Constant(self) -> None:
		"""``constant CopyRightNotice : STRING := "Copyright (c) 2008 IEEE. All rights reserved.";``"""
		notice = Numeric_Bit_Unsigned().Constants["copyrightnotice"]

		self.assertEqual("string", notice.Subtype.Name.Identifier)
		self.assertIsInstance(notice.DefaultExpression, StringLiteral)
		self.assertEqual("Copyright \u00a9 2008 IEEE. All rights reserved.", notice.DefaultExpression.Value)

	def test_Constant_VHDL2019(self) -> None:
		"""``constant CopyRightNotice : STRING := "Copyright IEEE P1076 WG. Licensed Apache 2.0";`` (VHDL-2019)."""
		notice = Numeric_Bit_Unsigned(VHDLVersion.VHDL2019).Constants["copyrightnotice"]

		self.assertEqual("string", notice.Subtype.Name.Identifier)
		self.assertIsInstance(notice.DefaultExpression, StringLiteral)
		self.assertEqual("Copyright IEEE P1076 WG. Licensed Apache 2.0", notice.DefaultExpression.Value)

	def test_Operands(self) -> None:
		"""``"+" (L, R : BIT_VECTOR)`` has one interface item ``L, R``; ``(L : BIT_VECTOR; R : BIT)`` has two."""
		sameType, mixed = Numeric_Bit_Unsigned().Functions["+"][0:2]

		self.assertEqual(1, len(sameType.ParameterItems))
		self.assertTupleEqual(("L", "R"), sameType.ParameterItems[0].Identifiers)
		self.assertEqual("bit_vector", sameType.ReturnType.Name.Identifier)
		self.assertListEqual(["bit_vector", "bit"], [item.Subtype.Name.Identifier for item in mixed.ParameterItems])
		for item in (*sameType.ParameterItems, *mixed.ParameterItems):
			self.assertIsInstance(item, ParameterConstantInterfaceItem)
			self.assertIs(Mode.In, item.Mode)

	def test_Relational(self) -> None:
		"""``">"`` returns ``BOOLEAN``, the matching ``"?>"`` returns ``BIT``."""
		numericBitUnsigned = Numeric_Bit_Unsigned()

		for function in numericBitUnsigned.Functions[">"]:
			self.assertEqual("boolean", function.ReturnType.Name.Identifier)

		for function in numericBitUnsigned.Functions["?>"]:
			self.assertEqual("bit", function.ReturnType.Name.Identifier)

	def test_Shift(self) -> None:
		"""``function "sll" (ARG : BIT_VECTOR; COUNT : INTEGER) return BIT_VECTOR;`` and ``shift_left`` with ``NATURAL``."""
		numericBitUnsigned = Numeric_Bit_Unsigned()
		operator =           numericBitUnsigned.Functions["sll"][0]
		function =           numericBitUnsigned.Functions["shift_left"][0]

		self.assertListEqual(["ARG", "COUNT"], [item.Identifiers[0] for item in operator.ParameterItems])
		self.assertListEqual(["bit_vector", "integer"], [item.Subtype.Name.Identifier for item in operator.ParameterItems])
		self.assertEqual("natural", function.ParameterItems[1].Subtype.Name.Identifier)
		self.assertEqual("bit_vector", operator.ReturnType.Name.Identifier)

	def test_ToBitVector(self) -> None:
		"""``function To_BitVector (ARG, SIZE : NATURAL) return BIT_VECTOR;`` and the ``SIZE_RES`` form."""
		withSize, withSizeRes = Numeric_Bit_Unsigned().Functions["to_bitvector"]

		self.assertTupleEqual(("ARG", "SIZE"), withSize.ParameterItems[0].Identifiers)
		self.assertEqual("natural", withSize.ParameterItems[0].Subtype.Name.Identifier)
		self.assertEqual("bit_vector", withSize.ReturnType.Name.Identifier)
		self.assertListEqual(
			["natural", "bit_vector"],
			[item.Subtype.Name.Identifier for item in withSizeRes.ParameterItems]
		)

	def test_Analyze(self) -> None:
		"""Every type mark of the package resolves, e.g. ``BIT_VECTOR`` of ``std.standard``."""
		design = Design("design")
		design.LoadStdLibrary()
		design.LoadIEEELibrary()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		numericBitUnsigned = design.Libraries["ieee"].Packages["numeric_bit_unsigned"]
		self.assertIsNotNone(numericBitUnsigned.Functions["+"][1].ParameterItems[1].Subtype.Reference)
		self.assertIsNotNone(numericBitUnsigned.Functions["to_bitvector"][0].ReturnType.Reference)

	def test_Aliases(self) -> None:
		"""``alias To_BV is To_BitVector [NATURAL, NATURAL return BIT_VECTOR];``: 4 aliases with a signature."""
		aliases = [declaration for declaration in Numeric_Bit_Unsigned().DeclaredItems if isinstance(declaration, Alias)]

		self.assertListEqual(
			["to_bit_vector", "to_bv", "to_bit_vector", "to_bv"],
			[alias.Identifier for alias in aliases]
		)
		self.assertListEqual(
			["to_bitvector"] * 4,
			[alias.Name.Name.Identifier for alias in aliases]
		)
		self.assertListEqual(
			[
				*(["[natural, natural return bit_vector]"] * 2),
				*(["[natural, bit_vector return bit_vector]"] * 2)
			],
			[str(alias.Signature) for alias in aliases]
		)
		for alias in aliases:
			self.assertIsNone(alias.Subtype)
			self.assertIs(alias, alias.Signature.Parent)
			self.assertTrue(alias.IsOverloadable)

	def test_AnalyzeAliases(self) -> None:
		"""The analysis resolves the name of each alias to the function of the package of the signature's type profile."""
		design = Design("design")
		design.LoadStdLibrary()
		design.LoadIEEELibrary()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		package = design.Libraries["ieee"].Packages["numeric_bit_unsigned"]
		aliases = [declaration for declaration in package.DeclaredItems if isinstance(declaration, Alias)]
		self.assertEqual(4, len(aliases))
		for alias in aliases:
			self.assertIsNotNone(alias.Name.Reference)
			self.assertEqual(alias.Name.Name.Identifier, alias.Name.Reference.NormalizedDesignator)
			self.assertTrue(alias.Name.Reference.Signature.HasSameTypeProfile(alias.Signature))

		self.assertIs(package.Functions["to_bitvector"][0], aliases[1].Name.Reference)
		self.assertIs(package.Functions["to_bitvector"][1], aliases[3].Name.Reference)
