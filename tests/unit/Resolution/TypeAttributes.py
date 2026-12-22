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
"""
Type attributes (IEEE Std 1076-2008, 16.2): ``x'subtype``, ``A'element`` and ``T'base`` as type marks, and
``T'range'record`` (IEEE Std 1076-2019, 16.2.6).

``A'range(N)'record`` and ``A'index(N)`` (IEEE Std 1076-2019, 16.2.3) select a dimension of an array;
``P'designated_subtype`` (16.2.2) denotes the designated subtype of an access or a file type.
"""
from pyTooling.Testing       import Testcase

from pyVHDLModel             import Design, VHDLVersion
from pyVHDLModel.Base        import ExpressionUnion, Mode
from pyVHDLModel.Concurrent  import ProcessStatement
from pyVHDLModel.Declaration import Alias
from pyVHDLModel.DesignUnit  import Architecture, Entity, Package
from pyVHDLModel.Expression  import AdditionExpression, AscendingRangeExpression, IntegerLiteral
from pyVHDLModel.Interface   import GenericConstantInterfaceItem, PortSimpleSignalInterfaceItem
from pyVHDLModel.Name        import AttributeName, OpenName, SelectedName, SimpleName, AttributeKind, \
                                    ExternalSignalName, DesignRootPathName, SimplePathName
from pyVHDLModel.Object      import Signal, Variable
from pyVHDLModel.Symbol      import SimpleObjectOrFunctionCallSymbol, SimpleSubtypeSymbol
from pyVHDLModel.Type        import AccessType, ArrayType, FileType, RecordType, RecordTypeElement, Subtype

from tests.unit              import _entitySymbol, _signal, _subtypeSymbol
from tests.unit.Resolution   import _resolve
from tests.unit.Visibility   import _constant, _design, _enumeration, _function, _use


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _attribute(prefix: str, *attributes: str) -> SimpleSubtypeSymbol:
	"""A type mark by an attribute name, e.g. ``s'subtype'element``."""
	name = SimpleName(prefix)
	for attribute in attributes:
		name = AttributeName(attribute, name)

	return SimpleSubtypeSymbol(name)


def _rangeRecord(prefix: str, attribute: str, parameter: ExpressionUnion) -> SimpleSubtypeSymbol:
	"""A type mark ``A'range(N)'record`` by a range attribute with a parameter."""
	return SimpleSubtypeSymbol(AttributeName("record", AttributeName(attribute, SimpleName(prefix), parameter=parameter)))


def _index(prefix: str, parameter: ExpressionUnion) -> SimpleSubtypeSymbol:
	"""A type mark ``A'index(N)``."""
	return SimpleSubtypeSymbol(AttributeName("index", SimpleName(prefix), parameter=parameter))


class TypeAttributes(Testcase):
	"""Attribute names denoting a type."""

	def setUp(self) -> None:
		self._type =  _enumeration("T", "a", "b")
		self._array = ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))

	def _resolve(self, *declaredItems) -> tuple[Architecture, list]:
		"""An architecture with ``T``, ``AT`` and the declared items; the design is analyzed and resolved."""
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, *declaredItems])
		return architecture, _resolve(_design(Entity("e"), architecture, analyze=False))

	def test_Subtype_Object(self) -> None:
		"""``signal s2 : s'subtype;``."""
		signal = _signal("s", "AT")
		other =  Signal(("s2", ), _attribute("s", "subtype"))
		_, warnings = self._resolve(signal, other)

		self.assertListEqual([], warnings)
		self.assertIs(self._array, other.Subtype.Reference)

	def test_Subtype_Type(self) -> None:
		"""``T'subtype`` is illegal: the prefix is a type."""
		other = Signal(("s2", ), _attribute("T", "subtype"))
		_, warnings = self._resolve(other)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'T' of type mark 'T'subtype' isn't an object.", str(warnings[0]))
		self.assertIsNone(other.Subtype.Reference)

	def test_Subtype_NotFound(self) -> None:
		"""``x'subtype`` with an unknown ``x``."""
		other = Signal(("s2", ), _attribute("x", "subtype"))
		_, warnings = self._resolve(other)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'x' of type mark 'x'subtype' not found in: rtl, e.", str(warnings[0]))

	def test_Element_Type(self) -> None:
		"""``subtype ET is AT'element;``."""
		subtype = Subtype("ET", _attribute("AT", "element"))
		_, warnings = self._resolve(subtype)

		self.assertListEqual([], warnings)
		self.assertIs(self._type, subtype.Type.Reference)
		self.assertIs(self._type, subtype.BaseType)

	def test_Element_Object(self) -> None:
		"""``signal e : s'element;``."""
		signal =  _signal("s", "AT")
		element = Signal(("e", ), _attribute("s", "element"))
		_, warnings = self._resolve(signal, element)

		self.assertListEqual([], warnings)
		self.assertIs(self._type, element.Subtype.Reference)

	def test_Element_OfSubtype(self) -> None:
		"""``v'subtype'element``."""
		signal =  _signal("s", "AT")
		element = Signal(("e", ), _attribute("s", "subtype", "element"))
		_, warnings = self._resolve(signal, element)

		self.assertListEqual([], warnings)
		self.assertIs(self._type, element.Subtype.Reference)

	def test_Element_NotAnArray(self) -> None:
		"""``i'element`` of an integer or a record."""
		integer =      _signal("i", "integer")
		record =       RecordType("R", [RecordTypeElement(("x", ), _subtypeSymbol("bit"))])
		recordSignal = _signal("rv", "R")
		first =        Signal(("e1", ), _attribute("i", "element"))
		second =       Signal(("e2", ), _attribute("rv", "element"))
		_, warnings = self._resolve(integer, record, recordSignal, first, second)

		self.assertEqual(2, len(warnings))
		self.assertEqual("Prefix 'i' of type mark 'i'element' isn't an array.", str(warnings[0]))
		self.assertEqual("Prefix 'rv' of type mark 'rv'element' isn't an array.", str(warnings[1]))

	def test_Base_AsTypeMark(self) -> None:
		"""``signal v : ST'base;`` is illegal."""
		subtype = Subtype("ST", _subtypeSymbol("integer"))
		signal =  Signal(("v", ), _attribute("ST", "base"))
		_, warnings = self._resolve(subtype, signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Attribute name 'ST'base' isn't allowed as type mark: 'base is only a prefix of an attribute.",
			str(warnings[0])
		)

	def test_Base_AsPrefix(self) -> None:
		"""``subtype S is AT'base'element;``: ``'base`` as the prefix of another attribute."""
		subtype = Subtype("ST", _subtypeSymbol("AT"))
		element = Subtype("S", _attribute("ST", "base", "element"))
		_, warnings = self._resolve(subtype, element)

		self.assertListEqual([], warnings)
		self.assertIs(self._type, element.Type.Reference)

	def test_OtherAttribute(self) -> None:
		"""``s'range`` doesn't denote a type."""
		signal = _signal("s", "AT")
		other =  Signal(("s2", ), _attribute("s", "range"))
		_, warnings = self._resolve(signal, other)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Attribute name 's'range' doesn't denote a type.", str(warnings[0]))


class RangeRecords(Testcase):
	"""``R'record``: the range record of the type of the range ``R`` (IEEE Std 1076-2019, 16.2.6)."""

	def setUp(self) -> None:
		self._type =  _enumeration("T", "a", "b")
		self._array = ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))

	def _resolve(self, *declaredItems, vhdlVersion: VHDLVersion = VHDLVersion.VHDL2019) -> list:
		"""Resolve an architecture with ``T``, ``AT`` and the declared items."""
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, *declaredItems])
		return _resolve(_design(Entity("e"), architecture, analyze=False, vhdlVersion=vhdlVersion))

	def test_Type(self) -> None:
		"""``subtype R is T'range'record;``."""
		subtype = Subtype("R", _attribute("T", "range", "record"))

		self.assertListEqual([], self._resolve(subtype))
		self.assertIs(self._type.RangeRecord, subtype.Type.Reference)
		self.assertIs(self._type.RangeRecord, subtype.BaseType)

	def test_Subtype(self) -> None:
		"""``subtype ST is T; signal r : ST'reverse_range'record;``: the range record of the base type."""
		subtype = Subtype("ST", _subtypeSymbol("T"))
		signal =  Signal(("r", ), _attribute("ST", "reverse_range", "record"))

		self.assertListEqual([], self._resolve(subtype, signal))
		self.assertIs(self._type.RangeRecord, signal.Subtype.Reference)

	def test_Object(self) -> None:
		"""``signal s : integer; signal r : s'range'record;``."""
		signal = _signal("s", "integer")
		other =  Signal(("r", ), _attribute("s", "range", "record"))

		self.assertListEqual([], self._resolve(signal, other))
		self.assertEqual("integer", signal.Subtype.Reference.Identifier)
		self.assertIs(signal.Subtype.Reference.RangeRecord, other.Subtype.Reference)

	def test_NotARange(self) -> None:
		"""``T'record`` is illegal: the prefix isn't a range."""
		signal =   Signal(("r", ), _attribute("T", "record"))
		warnings = self._resolve(signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'T' of type mark 'T'record' isn't a range attribute.", str(warnings[0]))
		self.assertIsNone(signal.Subtype.Reference)

	def test_NotAScalar(self) -> None:
		"""``Rec'range'record``: the prefix of the range is a record type."""
		record =   RecordType("Rec", [RecordTypeElement(("x", ), _subtypeSymbol("bit"))])
		signal =   Signal(("r", ), _attribute("Rec", "range", "record"))
		warnings = self._resolve(record, signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'Rec' of type mark 'Rec'range'record' isn't of a scalar or an array type.",
			str(warnings[0])
		)

	def test_Scalar_Parameter(self) -> None:
		"""``T'range(1)'record`` is illegal: the range of a scalar type has no parameter."""
		signal =   Signal(("r", ), _rangeRecord("T", "range", IntegerLiteral(1)))
		warnings = self._resolve(signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'T' of type mark 'T'range(1)'record' isn't an array, which a parameter requires.",
			str(warnings[0])
		)
		self.assertIsNone(signal.Subtype.Reference)

	def test_VHDL2008(self) -> None:
		"""``T'range'record`` in a VHDL-2008 document: ``T`` has no range record."""
		signal =   Signal(("r", ), _attribute("T", "range", "record"))
		warnings = self._resolve(signal, vhdlVersion=VHDLVersion.VHDL2008)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Scalar type 'T' of type mark 'T'range'record' has no range record (VHDL-2019).",
			str(warnings[0])
		)


class ArrayRangeRecords(Testcase):
	"""``A'range(N)'record``: the range record of the base type of the index subtype ``N`` of an array."""

	def setUp(self) -> None:
		self._type =  _enumeration("T", "a", "b")
		self._array = ArrayType("AT2", [_subtypeSymbol("natural"), _subtypeSymbol("T")], _subtypeSymbol("bit"))

	def _resolve(self, *declaredItems) -> tuple[Design, list]:
		"""Resolve an architecture with ``T``, ``AT2`` and the declared items in a VHDL-2019 document."""
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, *declaredItems])
		design =       _design(Entity("e"), architecture, analyze=False, vhdlVersion=VHDLVersion.VHDL2019)
		return design, _resolve(design)

	def test_Default(self) -> None:
		"""``AT2'range'record``: the first dimension, ``natural``, a subtype of ``integer``."""
		subtype = Subtype("R", _attribute("AT2", "range", "record"))
		design, warnings = self._resolve(subtype)

		self.assertListEqual([], warnings)
		integer = design.GetPackage("std", "standard").Types["integer"]
		self.assertIs(integer.RangeRecord, subtype.Type.Reference)

	def test_Dimension(self) -> None:
		"""``AT2'range(2)'record``: the second dimension, ``T``."""
		subtype = Subtype("R", _rangeRecord("AT2", "range", IntegerLiteral(2)))
		_, warnings = self._resolve(subtype)

		self.assertListEqual([], warnings)
		self.assertIs(self._type.RangeRecord, subtype.Type.Reference)

	def test_Object(self) -> None:
		"""``signal s : AT2; signal r : s'reverse_range(2)'record;``."""
		signal = _signal("s", "AT2")
		other =  Signal(("r", ), _rangeRecord("s", "reverse_range", IntegerLiteral(2)))
		_, warnings = self._resolve(signal, other)

		self.assertListEqual([], warnings)
		self.assertIs(self._type.RangeRecord, other.Subtype.Reference)

	def test_NotALiteral(self) -> None:
		"""``AT2'range(N)'record``: the dimension isn't an integer literal."""
		constant = _constant("N", "natural")
		signal =   Signal(("r", ), _rangeRecord("AT2", "range", SimpleObjectOrFunctionCallSymbol(SimpleName("N"))))
		_, warnings = self._resolve(constant, signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Parameter 'N?' of 'AT2'range(N?)' in type mark 'AT2'range(N?)'record' isn't an integer literal.",
			str(warnings[0])
		)
		self.assertIsNone(signal.Subtype.Reference)

	def test_OutOfRange(self) -> None:
		"""``AT2'range(3)'record``: ``AT2`` has two dimensions."""
		signal = Signal(("r", ), _rangeRecord("AT2", "range", IntegerLiteral(3)))
		_, warnings = self._resolve(signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Parameter '3' of 'AT2'range(3)' in type mark 'AT2'range(3)'record' is out of range 1..2 of array type 'AT2'.",
			str(warnings[0])
		)


class Indices(Testcase):
	"""``A'index(N)``: the index subtype ``N`` of an array (IEEE Std 1076-2019, 16.2.3)."""

	def setUp(self) -> None:
		self._type =  _enumeration("T", "a", "b")
		self._array = ArrayType("AT2", [_subtypeSymbol("natural"), _subtypeSymbol("T")], _subtypeSymbol("bit"))

	def _resolve(self, *declaredItems) -> tuple[Design, list]:
		"""Resolve an architecture with ``T``, ``AT2`` and the declared items in a VHDL-2019 document."""
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, *declaredItems])
		design =       _design(Entity("e"), architecture, analyze=False, vhdlVersion=VHDLVersion.VHDL2019)
		return design, _resolve(design)

	def test_Type(self) -> None:
		"""``subtype I is AT2'index(2);``."""
		subtype = Subtype("I", _index("AT2", IntegerLiteral(2)))
		_, warnings = self._resolve(subtype)

		self.assertListEqual([], warnings)
		self.assertIs(self._type, subtype.Type.Reference)

	def test_Default(self) -> None:
		"""``subtype I is AT2'index;``: the first dimension."""
		subtype = Subtype("I", _attribute("AT2", "index"))
		design, warnings = self._resolve(subtype)

		self.assertListEqual([], warnings)
		natural = design.GetPackage("std", "standard").Subtypes["natural"]
		self.assertIs(natural, subtype.Type.Reference)

	def test_Object(self) -> None:
		"""``signal s : AT2; signal i : s'index(2);``."""
		signal = _signal("s", "AT2")
		other =  Signal(("i", ), _index("s", IntegerLiteral(2)))
		_, warnings = self._resolve(signal, other)

		self.assertListEqual([], warnings)
		self.assertIs(self._type, other.Subtype.Reference)

	def test_NotAnArray(self) -> None:
		"""``T'index`` is illegal: ``T`` isn't an array type."""
		signal = Signal(("i", ), _attribute("T", "index"))
		_, warnings = self._resolve(signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'T' of type mark 'T'index' isn't an array.", str(warnings[0]))

	def test_NotALiteral(self) -> None:
		"""``AT2'index(1 + 1)``: the dimension isn't an integer literal."""
		signal = Signal(("i", ), _index("AT2", AdditionExpression(IntegerLiteral(1), IntegerLiteral(1))))
		_, warnings = self._resolve(signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Parameter '1 + 1' of 'AT2'index(1 + 1)' in type mark 'AT2'index(1 + 1)' isn't an integer literal.",
			str(warnings[0])
		)

	def test_OutOfRange(self) -> None:
		"""``AT2'index(0)``: dimensions count from 1."""
		signal = Signal(("i", ), _index("AT2", IntegerLiteral(0)))
		_, warnings = self._resolve(signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Parameter '0' of 'AT2'index(0)' in type mark 'AT2'index(0)' is out of range 1..2 of array type 'AT2'.",
			str(warnings[0])
		)

	def test_IndexRange(self) -> None:
		"""``type CA is array (0 to 7) of bit;``: the index range isn't a type mark."""
		indexRange = AscendingRangeExpression(IntegerLiteral(0), IntegerLiteral(7))
		array =      ArrayType("CA", [indexRange], _subtypeSymbol("bit"))
		signal =     Signal(("i", ), _attribute("CA", "index"))
		_, warnings = self._resolve(array, signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Index range 1 of array type 'CA' of type mark 'CA'index' isn't a type mark.", str(warnings[0]))


class DesignatedSubtypes(Testcase):
	"""``P'designated_subtype``: the designated subtype of an access or a file type (IEEE Std 1076-2019, 16.2.2)."""

	def setUp(self) -> None:
		self._type =   _enumeration("T", "a", "b")
		self._array =  ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))
		self._access = AccessType("AP", _subtypeSymbol("AT"))

	def _resolve(self, *declaredItems, statements=()) -> list:
		"""Resolve an architecture with ``T``, ``AT``, ``AP``, the declared items and the statements (VHDL-2019)."""
		architecture = Architecture(
			"rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, self._access, *declaredItems],
			statements=statements
		)
		return _resolve(_design(Entity("e"), architecture, analyze=False, vhdlVersion=VHDLVersion.VHDL2019))

	def test_AccessType(self) -> None:
		"""``subtype D is AP'designated_subtype;``."""
		subtype = Subtype("D", _attribute("AP", "designated_subtype"))

		self.assertListEqual([], self._resolve(subtype))
		self.assertIs(self._array, subtype.Type.Reference)
		self.assertIs(AttributeKind.Subtype, subtype.Type.Name.Kind)

	def test_AccessObject(self) -> None:
		"""``variable v : ptr'designated_subtype;``."""
		pointer =  Variable(("ptr", ), _subtypeSymbol("AP"))
		variable = Variable(("v", ), _attribute("ptr", "designated_subtype"))
		process =  ProcessStatement("proc", declaredItems=[pointer, variable])

		self.assertListEqual([], self._resolve(statements=[process]))
		self.assertIs(self._array, variable.Subtype.Reference)

	def test_FileType(self) -> None:
		"""``type F is file of T; subtype D is F'designated_subtype;``."""
		file =    FileType("F", _subtypeSymbol("T"))
		subtype = Subtype("D", _attribute("F", "designated_subtype"))

		self.assertListEqual([], self._resolve(file, subtype))
		self.assertIs(self._type, subtype.Type.Reference)

	def test_Element(self) -> None:
		"""``subtype E is AP'designated_subtype'element;``."""
		subtype = Subtype("E", _attribute("AP", "designated_subtype", "element"))

		self.assertListEqual([], self._resolve(subtype))
		self.assertIs(self._type, subtype.Type.Reference)

	def test_NotAnAccess(self) -> None:
		"""``AT'designated_subtype`` is illegal: ``AT`` is an array type."""
		subtype =  Subtype("D", _attribute("AT", "designated_subtype"))
		warnings = self._resolve(subtype)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'AT' of type mark 'AT'designated_subtype' isn't of an access or a file type.",
			str(warnings[0])
		)
		self.assertIsNone(subtype.Type.Name.Kind)


class Kinds(Testcase):
	"""The kind of an attribute name of a type mark (:attr:`~pyVHDLModel.Name.AttributeName.Kind`)."""

	def setUp(self) -> None:
		self._type =  _enumeration("T", "a", "b")
		self._array = ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))

	def _resolve(self, *declaredItems, vhdlVersion: VHDLVersion = VHDLVersion.VHDL2019) -> tuple[Design, list]:
		"""Resolve an architecture with ``T``, ``AT`` and the declared items."""
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, *declaredItems])
		design =       _design(Entity("e"), architecture, analyze=False, vhdlVersion=vhdlVersion)
		return design, _resolve(design)

	def test_Subtype(self) -> None:
		"""``signal s2 : s'subtype;``."""
		signal = _signal("s", "AT")
		other =  Signal(("s2", ), _attribute("s", "subtype"))
		name =   other.Subtype.Name

		self.assertIsNone(name.Kind)
		self.assertListEqual([], self._resolve(signal, other)[1])
		self.assertIs(AttributeKind.Subtype, name.Kind)

	def test_Element(self) -> None:
		"""``subtype ET is AT'element;``."""
		subtype = Subtype("ET", _attribute("AT", "element"))
		self._resolve(subtype)

		self.assertIs(AttributeKind.Subtype, subtype.Type.Name.Kind)

	def test_Index(self) -> None:
		"""``subtype I is AT'index(1);``."""
		subtype = Subtype("I", _index("AT", IntegerLiteral(1)))
		self._resolve(subtype)

		self.assertIs(AttributeKind.Subtype, subtype.Type.Name.Kind)

	def test_Base(self) -> None:
		"""``subtype S is ST'base'element;``."""
		subtype = Subtype("ST", _subtypeSymbol("AT"))
		element = Subtype("S", _attribute("ST", "base", "element"))
		self._resolve(subtype, element)

		self.assertIs(AttributeKind.Subtype, element.Type.Name.Kind)
		self.assertIs(AttributeKind.Type, element.Type.Name.Prefix.Kind)

	def test_RangeRecord(self) -> None:
		"""``subtype R is T'range'record;``."""
		subtype = Subtype("R", _attribute("T", "range", "record"))
		self._resolve(subtype)

		self.assertIs(AttributeKind.Type, subtype.Type.Name.Kind)
		self.assertIs(AttributeKind.Range, subtype.Type.Name.Prefix.Kind)

	def test_RangeRecord_VHDL2008(self) -> None:
		"""``T'range'record`` in a VHDL-2008 document: ``T'range`` is a range, but ``T`` has no range record."""
		subtype = Subtype("R", _attribute("T", "range", "record"))
		self._resolve(subtype, vhdlVersion=VHDLVersion.VHDL2008)

		self.assertIsNone(subtype.Type.Name.Kind)
		self.assertIs(AttributeKind.Range, subtype.Type.Name.Prefix.Kind)

	def test_NotResolved(self) -> None:
		"""``T'subtype`` is illegal, ``s'range`` doesn't denote a type: no kind."""
		signal = _signal("s", "AT")
		first =  Signal(("s1", ), _attribute("T", "subtype"))
		second = Signal(("s2", ), _attribute("s", "range"))
		self._resolve(signal, first, second)

		self.assertIsNone(first.Subtype.Name.Kind)
		self.assertIsNone(second.Subtype.Name.Kind)

	def test_ResetAnalysis(self) -> None:
		"""``subtype R is T'range'record;``: no kinds after a reset, the same kinds after the next analysis."""
		subtype = Subtype("R", _attribute("T", "range", "record"))
		design, _ = self._resolve(subtype)

		design.ResetAnalysis()

		self.assertIsNone(subtype.Type.Name.Kind)
		self.assertIsNone(subtype.Type.Name.Prefix.Kind)

		self.assertListEqual([], _resolve(design))
		self.assertIs(AttributeKind.Type, subtype.Type.Name.Kind)
		self.assertIs(AttributeKind.Range, subtype.Type.Name.Prefix.Kind)


class InterfaceLists(Testcase):
	"""A port can't be used in its own interface list, a generic can."""

	def test_Port(self) -> None:
		first =    PortSimpleSignalInterfaceItem(("i", ), Mode.In, _subtypeSymbol("bit"))
		second =   PortSimpleSignalInterfaceItem(("o", ), Mode.Out, _attribute("i", "subtype"))
		warnings = _resolve(_design(Entity("e", portItems=[first, second]), analyze=False))

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'i' of type mark 'i'subtype' isn't usable in its own interface list.",
			str(warnings[0])
		)

	def test_Generic(self) -> None:
		first =  GenericConstantInterfaceItem(("G", ), Mode.Default, _subtypeSymbol("natural"))
		second = GenericConstantInterfaceItem(("H", ), Mode.Default, _attribute("G", "subtype"))
		design = _design(Entity("e", genericItems=[first, second]), analyze=False)

		self.assertListEqual([], _resolve(design))
		self.assertIs(design.GetPackage("std", "standard").Subtypes["natural"], second.Subtype.Reference)


class Prefixes(Testcase):
	"""Object aliases and record elements as prefixes (GHDL accepts)."""

	def setUp(self) -> None:
		self._type =  _enumeration("T", "a", "b")
		self._array = ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))

	def _resolve(self, *declaredItems) -> list:
		"""Resolve an architecture with ``T``, ``AT`` and the declared items."""
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, *declaredItems])
		return _resolve(_design(Entity("e"), architecture, analyze=False))

	def test_ObjectAlias(self) -> None:
		"""``alias al : AT is s; signal sig1 : al'subtype; signal sig2 : al'element;``."""
		signal = _signal("s", "AT")
		alias =  Alias("al", SimpleObjectOrFunctionCallSymbol(SimpleName("s")), _subtypeSymbol("AT"))
		first =  Signal(("sig1", ), _attribute("al", "subtype"))
		second = Signal(("sig2", ), _attribute("al", "element"))

		self.assertListEqual([], self._resolve(signal, alias, first, second))
		self.assertIs(self._array, first.Subtype.Reference)
		self.assertIs(self._type, second.Subtype.Reference)

	def test_RecordElement(self) -> None:
		"""``signal sig1 : rec.f'subtype;``."""
		record = RecordType("R", [RecordTypeElement(("f", ), _subtypeSymbol("AT"))])
		signal = _signal("rec", "R")
		other =  Signal(("sig1", ), SimpleSubtypeSymbol(AttributeName("subtype", SelectedName("f", SimpleName("rec")))))

		self.assertListEqual([], self._resolve(record, signal, other))
		self.assertIs(self._array, other.Subtype.Reference)



class LibrariesAndPackages(Testcase):
	"""Prefixes naming a library, a package and its declarations."""

	def setUp(self) -> None:
		self._type =     _enumeration("T", "a", "b")
		self._array =    ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))
		self._constant = _constant("c", "AT")
		self._package =  Package("p", declaredItems=[self._type, self._array, self._constant])

	def _resolve(self, *declaredItems, contextItems=()) -> list:
		"""Resolve the package ``p`` and an architecture with the declared items."""
		architecture = Architecture("rtl", _entitySymbol("e"), contextItems, declaredItems)
		return _resolve(_design(self._package, Entity("e"), architecture, analyze=False))

	def test_Library(self) -> None:
		"""``signal s : work.p.c'subtype;``."""
		name =   AttributeName("subtype", SelectedName("c", SelectedName("p", SimpleName("work"))))
		signal = Signal(("s", ), SimpleSubtypeSymbol(name))

		self.assertListEqual([], self._resolve(signal))
		self.assertIs(self._array, signal.Subtype.Reference)

	def test_Library_NoPackage(self) -> None:
		"""``work.q.c'subtype``: the library has no package ``q``."""
		name =     AttributeName("subtype", SelectedName("c", SelectedName("q", SimpleName("work"))))
		signal =   Signal(("s", ), SimpleSubtypeSymbol(name))
		warnings = self._resolve(signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'work.q' of type mark 'work.q.c'subtype' isn't a package of library 'lib'.",
			str(warnings[0])
		)

	def test_Package(self) -> None:
		"""``use work.p; signal s : p.c'subtype; signal e : p.AT'element;``."""
		first =  Signal(("s", ), SimpleSubtypeSymbol(AttributeName("subtype", SelectedName("c", SimpleName("p")))))
		second = Signal(("e", ), SimpleSubtypeSymbol(AttributeName("element", SelectedName("AT", SimpleName("p")))))

		self.assertListEqual([], self._resolve(first, second, contextItems=[_use("work.p")]))
		self.assertIs(self._array, first.Subtype.Reference)
		self.assertIs(self._type, second.Subtype.Reference)

	def test_Package_NotFound(self) -> None:
		"""``p.x'subtype``: ``p`` declares no ``x``."""
		signal =   Signal(("s", ), SimpleSubtypeSymbol(AttributeName("subtype", SelectedName("x", SimpleName("p")))))
		warnings = self._resolve(signal, contextItems=[_use("work.p")])

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'p.x' of type mark 'p.x'subtype' not found in: p.", str(warnings[0]))


class OtherPrefixes(Testcase):
	"""Subprograms, unresolved aliases and ``open`` (unsupported) as prefixes."""

	def setUp(self) -> None:
		self._type =  _enumeration("T", "a", "b")
		self._array = ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))

	def _resolve(self, *declaredItems, statements=()) -> list:
		"""Resolve an architecture with ``T``, ``AT``, the declared items and the statements."""
		architecture = Architecture(
			"rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, *declaredItems], statements=statements
		)
		return _resolve(_design(Entity("e"), architecture, analyze=False))

	def test_OpenName(self) -> None:
		"""``open'subtype`` isn't supported: ``open`` is no part of a type mark."""
		other =    Signal(("s2", ), SimpleSubtypeSymbol(AttributeName("subtype", OpenName())))
		warnings = self._resolve(other)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'open' of type mark 'open'subtype' isn't supported: OpenName.", str(warnings[0]))

	def test_ExternalName(self) -> None:
		"""``<<signal .tb.s : bit>>'subtype`` isn't supported: the analysis doesn't resolve the pathname."""
		pathname = SimplePathName("s", SimplePathName("tb", DesignRootPathName()))
		external = ExternalSignalName(pathname, _subtypeSymbol("bit"))
		other =    Signal(("s2", ), SimpleSubtypeSymbol(AttributeName("subtype", external)))
		warnings = self._resolve(other)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix '<<signal .tb.s : bit?>>' of type mark '<<signal .tb.s : bit?>>'subtype' isn't supported: "
			"ExternalSignalName.",
			str(warnings[0])
		)

	def test_Function(self) -> None:
		"""``f'subtype`` with a function ``f``."""
		function = _function("f", "integer")
		other =    Signal(("s2", ), _attribute("f", "subtype"))
		warnings = self._resolve(function, other)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'f' of type mark 'f'subtype' is neither an object, a type nor a package: FunctionDeclaration.",
			str(warnings[0])
		)

	def test_Alias_Unresolved(self) -> None:
		"""``alias al is x; signal s2 : al'subtype;``: the alias' name isn't resolved."""
		alias =    Alias("al", SimpleObjectOrFunctionCallSymbol(SimpleName("x")))
		other =    Signal(("s2", ), _attribute("al", "subtype"))
		warnings = self._resolve(alias, other)

		self.assertEqual(2, len(warnings))
		self.assertEqual("Name of prefix 'al' of type mark 'al'subtype' isn't resolved.", str(warnings[1]))
