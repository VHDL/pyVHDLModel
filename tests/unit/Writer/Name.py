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
"""Tests for writing names with pyVHDLModel.Formatting.VHDL."""
from pyTooling.Testing           import Testcase

from pyVHDLModel.Association     import ParameterAssociationItem
from pyVHDLModel.Base            import Direction, SimpleRange, RangeFromName
from pyVHDLModel.Expression      import AdditionExpression, DescendingRangeExpression, IntegerLiteral
from pyVHDLModel.Formatting.VHDL import KeywordCase, VHDLStyle, VHDLWriter
from pyVHDLModel.Name            import SimpleName, ParenthesisName, IndexedName, SlicedName, SelectedName, \
                                        AttributeName, AllName, OpenName, DesignRootPathName, LibraryRootPathName, \
                                        RelativeUpPathName, SimplePathName, IndexedPathName, ExternalConstantName, \
                                        ExternalSignalName, ExternalVariableName
from pyVHDLModel.Subprogram      import SubprogramSignature
from pyVHDLModel.Symbol          import RangeAttributeSymbol

from tests.unit                  import _subtypeSymbol
from tests.unit.Writer           import _object


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class Names(Testcase):
	def test_SimpleName(self) -> None:
		self.assertEqual("Clock", VHDLWriter().Format(SimpleName("Clock")))

	def test_SelectedName(self) -> None:
		name = SelectedName("numeric_std", SimpleName("ieee"))

		self.assertEqual("ieee.numeric_std", VHDLWriter().Format(name))

	def test_AllName(self) -> None:
		name = AllName(SelectedName("numeric_std", SimpleName("ieee")))

		self.assertEqual("ieee.numeric_std.all", VHDLWriter().Format(name))

	def test_AllName_UpperCase(self) -> None:
		name = AllName(SelectedName("numeric_std", SimpleName("ieee")))

		self.assertEqual("ieee.numeric_std.ALL", VHDLWriter(VHDLStyle(KeywordCase.Upper)).Format(name))

	def test_AttributeName(self) -> None:
		name = AttributeName("range", SimpleName("v"))

		self.assertEqual("v'range", VHDLWriter().Format(name))

	def test_AttributeName_Selected(self) -> None:
		name = AttributeName("length", SelectedName("data", SimpleName("r")))

		self.assertEqual("r.data'length", VHDLWriter().Format(name))

	def test_AttributeName_Parameter(self) -> None:
		name = AttributeName("range", SimpleName("m"), parameter=IntegerLiteral(2))

		self.assertEqual("m'range(2)", VHDLWriter().Format(name))

	def test_AttributeName_Signature(self) -> None:
		signature = SubprogramSignature([_subtypeSymbol("integer")], _subtypeSymbol("bit"))
		name =      AttributeName("path_name", SimpleName("f"), signature=signature)

		self.assertEqual("f[integer return bit]'path_name", VHDLWriter().Format(name))

	def test_AttributeName_SignatureReturnOnly(self) -> None:
		name = AttributeName("path_name", SimpleName("g"), signature=SubprogramSignature([], _subtypeSymbol("bit")))

		self.assertEqual("g[return bit]'path_name", VHDLWriter().Format(name))

	def test_AttributeName_Chain(self) -> None:
		"""``m'range(2)'record``: the prefix of an attribute name has a parameter."""
		name = AttributeName("record", AttributeName("range", SimpleName("m"), parameter=IntegerLiteral(2)))

		self.assertEqual("m'range(2)'record", VHDLWriter().Format(name))

	def test_IndexedName(self) -> None:
		name = IndexedName(SimpleName("m"), [_object("i"), IntegerLiteral(1)])

		self.assertEqual("m(i, 1)", VHDLWriter().Format(name))

	def test_OpenName(self) -> None:
		self.assertEqual("open", VHDLWriter().Format(OpenName()))

	def test_SlicedName(self) -> None:
		name = SlicedName(SimpleName("v"), SimpleRange(IntegerLiteral(3), IntegerLiteral(0), Direction.DownTo))

		self.assertEqual("v(3 downto 0)", VHDLWriter().Format(name))

	def test_SlicedName_Bounds(self) -> None:
		"""``v(i + 3 downto i)``: the bounds are simple expressions."""
		leftBound = AdditionExpression(_object("i"), IntegerLiteral(3))
		name =      SlicedName(SimpleName("v"), SimpleRange(leftBound, _object("i"), Direction.DownTo))

		self.assertEqual("v(i + 3 downto i)", VHDLWriter().Format(name))

	def test_SlicedName_RangeFromName(self) -> None:
		rng =  RangeFromName(RangeAttributeSymbol(AttributeName("range", SimpleName("m"), parameter=IntegerLiteral(2))))
		name = SlicedName(SimpleName("v"), rng)

		self.assertEqual("v(m'range(2))", VHDLWriter().Format(name))


class ParenthesisNames(Testcase):
	def test_AssociationItems(self) -> None:
		name = ParenthesisName(SimpleName("resize"), [
			ParameterAssociationItem(None, _object("a")),
			ParameterAssociationItem(SimpleName("new_size"), IntegerLiteral(8))
		])

		self.assertEqual("resize(a, new_size => 8)", VHDLWriter().Format(name))

	def test_Expressions(self) -> None:
		"""pyGHDL passes the actuals as plain expressions."""
		name = ParenthesisName(SimpleName("maximum"), [_object("a"), _object("b")])

		self.assertEqual("maximum(a, b)", VHDLWriter().Format(name))

	def test_Slice(self) -> None:
		name = ParenthesisName(SimpleName("v"), [DescendingRangeExpression(IntegerLiteral(3), IntegerLiteral(0))])

		self.assertEqual("v(3 downto 0)", VHDLWriter().Format(name))

	def test_Selected(self) -> None:
		name = ParenthesisName(SelectedName("to_unsigned", SimpleName("numeric_std")), [_object("n"), IntegerLiteral(8)])

		self.assertEqual("numeric_std.to_unsigned(n, 8)", VHDLWriter().Format(name))


class ExternalNames(Testcase):
	def test_Signal(self) -> None:
		pathname = SimplePathName("s", SimplePathName("dut", SimplePathName("tb", DesignRootPathName())))
		name =     ExternalSignalName(pathname, _subtypeSymbol("bit"))

		self.assertEqual("<<signal .tb.dut.s : bit>>", VHDLWriter().Format(name))

	def test_Signal_Index(self) -> None:
		"""``gen(i + 1)``: a generate statement label with an index."""
		index =   AdditionExpression(SimpleName("i"), IntegerLiteral(1))
		indexed = IndexedPathName("gen", index, SimplePathName("tb", DesignRootPathName()))
		name =    ExternalSignalName(SimplePathName("s", indexed), _subtypeSymbol("bit"))

		self.assertEqual("<<signal .tb.gen(i + 1).s : bit>>", VHDLWriter().Format(name))

	def test_Constant(self) -> None:
		outer =    SimplePathName("outer", LibraryRootPathName("lib"))
		pathname = SimplePathName("c", SimplePathName("inner", outer))
		name =     ExternalConstantName(pathname, _subtypeSymbol("natural"))

		self.assertEqual("<<constant @lib.outer.inner.c : natural>>", VHDLWriter().Format(name))

	def test_Variable(self) -> None:
		pathname = SimplePathName("v", SimplePathName("dut", RelativeUpPathName(RelativeUpPathName())))
		name =     ExternalVariableName(pathname, _subtypeSymbol("integer"))

		self.assertEqual("<<variable ^.^.dut.v : integer>>", VHDLWriter().Format(name))

	def test_Variable_ObjectOnly(self) -> None:
		name = ExternalVariableName(SimplePathName("v"), _subtypeSymbol("integer"))

		self.assertEqual("<<variable v : integer>>", VHDLWriter().Format(name))

	def test_Variable_RelativeIndex(self) -> None:
		"""``gen(2).v``: a relative pathname starting with a generate statement label with an index."""
		pathname = SimplePathName("v", IndexedPathName("gen", IntegerLiteral(2)))
		name =     ExternalVariableName(pathname, _subtypeSymbol("integer"))

		self.assertEqual("<<variable gen(2).v : integer>>", VHDLWriter().Format(name))

	def test_UpperCase(self) -> None:
		name = ExternalSignalName(SimplePathName("s", RelativeUpPathName()), _subtypeSymbol("bit"))

		self.assertEqual("<<SIGNAL ^.s : bit>>", VHDLWriter(VHDLStyle(KeywordCase.Upper)).Format(name))

	def test_Prefix(self) -> None:
		"""``<<signal .tb.v : bit_vector>>(0)``: an external name as the prefix of an indexed name."""
		pathname = SimplePathName("v", SimplePathName("tb", DesignRootPathName()))
		external = ExternalSignalName(pathname, _subtypeSymbol("bit_vector"))
		name =     IndexedName(external, [IntegerLiteral(0)])

		self.assertEqual("<<signal .tb.v : bit_vector>>(0)", VHDLWriter().Format(name))
