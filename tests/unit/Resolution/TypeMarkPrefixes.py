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
#
"""
Prefixes of type marks: names of objects without a declaration (``m(0)'subtype``) and of enclosing regions.

An element (IEEE Std 1076-2008, 8.4), a slice (8.5), the object an access value designates (8.3); expanded names of
enclosing declarative regions (8.3), e.g. ``e.x'subtype``.
"""
from pyTooling.Testing      import Testcase

from pyVHDLModel.Base       import Direction, Mode, SimpleRange
from pyVHDLModel.Concurrent import ProcessStatement
from pyVHDLModel.DesignUnit import Architecture, Entity, Package
from pyVHDLModel.Expression import AscendingRangeExpression, IntegerLiteral
from pyVHDLModel.Interface  import PortSimpleSignalInterfaceItem
from pyVHDLModel.Name       import AllName, AttributeKind, AttributeName, IndexedName, Name, ParenthesisName, \
                                   SelectedName, SimpleName, SlicedName
from pyVHDLModel.Object     import Constant, Signal, Variable
from pyVHDLModel.Symbol     import IndexedObjectOrFunctionCallSymbol, SimpleSubtypeSymbol
from pyVHDLModel.Type       import AccessType, ArrayType, RecordType, RecordTypeElement, Subtype

from tests.unit             import _entitySymbol, _signal, _subtypeSymbol
from tests.unit.Resolution  import _resolve
from tests.unit.Visibility  import _constant, _design, _enumeration, _function


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _subtypeOf(name: Name) -> SimpleSubtypeSymbol:
	"""A type mark ``<name>'subtype``."""
	return SimpleSubtypeSymbol(AttributeName("subtype", name))


def _range(left: int, right: int) -> SimpleRange:
	"""An ascending range ``left to right``."""
	return SimpleRange(IntegerLiteral(left), IntegerLiteral(right), Direction.To)


class Elements(Testcase):
	"""Indexed names ``m(0)``: an element of an array object, of the array's element subtype."""

	def setUp(self) -> None:
		self._type =   _enumeration("T", "a", "b")
		self._array =  ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))
		self._matrix = ArrayType("MT", [_subtypeSymbol("natural"), _subtypeSymbol("natural")], _subtypeSymbol("T"))
		self._nested = ArrayType("NT", [_subtypeSymbol("natural")], _subtypeSymbol("AT"))

	def _resolve(self, *declaredItems, statements=()) -> list:
		"""Resolve an architecture with ``T``, ``AT``, ``MT``, ``NT``, the declared items and the statements."""
		architecture = Architecture(
			"rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, self._matrix, self._nested, *declaredItems],
			statements=statements
		)
		return _resolve(_design(Entity("e"), architecture, analyze=False))

	def test_IndexedName(self) -> None:
		"""``signal s2 : m(0)'subtype;``."""
		signal = _signal("m", "AT")
		other =  Signal(("s2", ), _subtypeOf(IndexedName(SimpleName("m"), [IntegerLiteral(0)])))

		self.assertListEqual([], self._resolve(signal, other))
		self.assertIs(self._type, other.Subtype.Reference)
		self.assertIs(AttributeKind.Subtype, other.Subtype.Name.Kind)

	def test_ParenthesisName(self) -> None:
		"""``signal s2 : m(0)'subtype;`` as pyGHDL reads it: a parenthesis name."""
		signal = _signal("m", "AT")
		other =  Signal(("s2", ), _subtypeOf(ParenthesisName(SimpleName("m"), [IntegerLiteral(0)])))

		self.assertListEqual([], self._resolve(signal, other))
		self.assertIs(self._type, other.Subtype.Reference)
		self.assertIs(AttributeKind.Subtype, other.Subtype.Name.Kind)

	def test_TwoDimensions(self) -> None:
		"""``signal s2 : m(0, 1)'subtype;`` of a two-dimensional array."""
		signal = _signal("m", "MT")
		first =  Signal(("s2", ), _subtypeOf(IndexedName(SimpleName("m"), [IntegerLiteral(0), IntegerLiteral(1)])))
		second = Signal(("s3", ), _subtypeOf(ParenthesisName(SimpleName("m"), [IntegerLiteral(0), IntegerLiteral(1)])))

		self.assertListEqual([], self._resolve(signal, first, second))
		self.assertIs(self._type, first.Subtype.Reference)
		self.assertIs(self._type, second.Subtype.Reference)

	def test_IndexCount(self) -> None:
		"""``m(0)'subtype`` of a two-dimensional array: one index value per dimension."""
		signal =   _signal("m", "MT")
		first =    Signal(("s2", ), _subtypeOf(IndexedName(SimpleName("m"), [IntegerLiteral(0)])))
		second =   Signal(("s3", ), _subtypeOf(ParenthesisName(SimpleName("m"), [IntegerLiteral(0)])))
		warnings = self._resolve(signal, first, second)

		self.assertEqual(2, len(warnings))
		self.assertEqual(
			"Name 'm(0)' of type mark 'm(0)'subtype' doesn't have one index value per dimension of array type 'MT'.",
			str(warnings[0])
		)
		self.assertEqual(str(warnings[0]), str(warnings[1]))
		self.assertIsNone(first.Subtype.Reference)

	def test_NotAnArray(self) -> None:
		"""``u(0)'subtype`` of an object of an enumeration type."""
		signal =   _signal("u", "T")
		first =    Signal(("s2", ), _subtypeOf(IndexedName(SimpleName("u"), [IntegerLiteral(0)])))
		second =   Signal(("s3", ), _subtypeOf(ParenthesisName(SimpleName("u"), [IntegerLiteral(0)])))
		warnings = self._resolve(signal, first, second)

		self.assertEqual(2, len(warnings))
		self.assertEqual("Prefix 'u' of type mark 'u(0)'subtype' isn't an array object.", str(warnings[0]))
		self.assertEqual(str(warnings[0]), str(warnings[1]))

	def test_TypeConversion(self) -> None:
		"""``AT(x)'subtype``: a type conversion denotes a value."""
		other =    Signal(("s2", ), _subtypeOf(ParenthesisName(SimpleName("AT"), [IntegerLiteral(0)])))
		warnings = self._resolve(other)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'AT' of type mark 'AT(0)'subtype' isn't an array object.", str(warnings[0]))

	def test_FunctionCall(self) -> None:
		"""``f(0)'subtype``: a function call denotes a value."""
		function = _function("f", "integer")
		other =    Signal(("s2", ), _subtypeOf(ParenthesisName(SimpleName("f"), [IntegerLiteral(0)])))
		warnings = self._resolve(function, other)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'f' of type mark 'f(0)'subtype' is neither an object, a type nor a package: FunctionDeclaration.",
			str(warnings[0])
		)

	def test_Nested(self) -> None:
		"""``signal s2 : n(0)(1)'subtype;``: an element of an element."""
		signal = _signal("n", "NT")
		name =   ParenthesisName(ParenthesisName(SimpleName("n"), [IntegerLiteral(0)]), [IntegerLiteral(1)])
		other =  Signal(("s2", ), _subtypeOf(name))

		self.assertListEqual([], self._resolve(signal, other))
		self.assertIs(self._type, other.Subtype.Reference)

	def test_Element(self) -> None:
		"""``signal s2 : n(0)'element;``: an attribute of an element."""
		signal = _signal("n", "NT")
		name =   AttributeName("element", IndexedName(SimpleName("n"), [IntegerLiteral(0)]))
		other =  Signal(("s2", ), SimpleSubtypeSymbol(name))

		self.assertListEqual([], self._resolve(signal, other))
		self.assertIs(self._type, other.Subtype.Reference)

	def test_Base(self) -> None:
		"""``n(0)'base'element`` is illegal: ``'base`` takes a type (IEEE Std 1076-2008, 16.2.2)."""
		signal =   _signal("n", "NT")
		name =     AttributeName("element", AttributeName("base", IndexedName(SimpleName("n"), [IntegerLiteral(0)])))
		other =    Signal(("s2", ), SimpleSubtypeSymbol(name))
		warnings = self._resolve(signal, other)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'n(0)' of type mark 'n(0)'base'element' isn't a type.", str(warnings[0]))

	def test_RecordElement(self) -> None:
		"""``signal s2 : rs(0).f'subtype;``: a record element of an element."""
		record =  RecordType("R", [RecordTypeElement(("f", ), _subtypeSymbol("AT"))])
		array =   ArrayType("RA", [_subtypeSymbol("natural")], _subtypeSymbol("R"))
		signal =  _signal("rs", "RA")
		element = SelectedName("f", ParenthesisName(SimpleName("rs"), [IntegerLiteral(0)]))
		other =   Signal(("s2", ), _subtypeOf(element))

		self.assertListEqual([], self._resolve(record, array, signal, other))
		self.assertIs(self._array, other.Subtype.Reference)

	def test_Access(self) -> None:
		"""``variable v : pa(0)'subtype;``: the prefix of an access type is dereferenced (8.1)."""
		access =   AccessType("AP", _subtypeSymbol("AT"))
		pointer =  Variable(("pa", ), _subtypeSymbol("AP"))
		variable = Variable(("v", ), _subtypeOf(IndexedName(SimpleName("pa"), [IntegerLiteral(0)])))
		process =  ProcessStatement("proc", declaredItems=[pointer, variable])

		self.assertListEqual([], self._resolve(access, statements=[process]))
		self.assertIs(self._type, variable.Subtype.Reference)


class Slices(Testcase):
	"""Slice names ``v(1 to 2)``: a slice of a one-dimensional array object, of the array's base type."""

	def setUp(self) -> None:
		self._type =   _enumeration("T", "a", "b")
		self._array =  ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))
		self._matrix = ArrayType("MT", [_subtypeSymbol("natural"), _subtypeSymbol("natural")], _subtypeSymbol("T"))

	def _resolve(self, *declaredItems, statements=()) -> list:
		"""Resolve an architecture with ``T``, ``AT``, ``MT``, the declared items and the statements."""
		architecture = Architecture(
			"rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, self._matrix, *declaredItems],
			statements=statements
		)
		return _resolve(_design(Entity("e"), architecture, analyze=False))

	def test_SlicedName(self) -> None:
		"""``signal s2 : v(1 to 2)'subtype;``."""
		signal = _signal("v", "AT")
		other =  Signal(("s2", ), _subtypeOf(SlicedName(SimpleName("v"), _range(1, 2))))

		self.assertListEqual([], self._resolve(signal, other))
		self.assertIs(self._array, other.Subtype.Reference)
		self.assertIs(AttributeKind.Subtype, other.Subtype.Name.Kind)

	def test_Subtype(self) -> None:
		"""``subtype ST is AT; signal v : ST; signal s2 : v(1 to 2)'subtype;``: the type of the slice is the base type."""
		subtype = Subtype("ST", _subtypeSymbol("AT"))
		signal =  _signal("v", "ST")
		other =   Signal(("s2", ), _subtypeOf(SlicedName(SimpleName("v"), _range(1, 2))))

		self.assertListEqual([], self._resolve(subtype, signal, other))
		self.assertIs(self._array, other.Subtype.Reference)

	def test_ParenthesisName_Range(self) -> None:
		"""``signal s2 : v(1 to 2)'subtype;`` as pyGHDL reads it: a parenthesis name with a range expression."""
		signal = _signal("v", "AT")
		name =   ParenthesisName(SimpleName("v"), [AscendingRangeExpression(IntegerLiteral(1), IntegerLiteral(2))])
		other =  Signal(("s2", ), _subtypeOf(name))

		self.assertListEqual([], self._resolve(signal, other))
		self.assertIs(self._array, other.Subtype.Reference)

	def test_ParenthesisName_RangeAttribute(self) -> None:
		"""``signal s2 : v(w'range)'subtype;``: a parenthesis name with a range attribute name."""
		first =  _signal("v", "AT")
		second = _signal("w", "AT")
		rng =    IndexedObjectOrFunctionCallSymbol(AttributeName("range", SimpleName("w")))
		other =  Signal(("s2", ), _subtypeOf(ParenthesisName(SimpleName("v"), [rng])))

		self.assertListEqual([], self._resolve(first, second, other))
		self.assertIs(self._array, other.Subtype.Reference)

	def test_TwoDimensions(self) -> None:
		"""``m(1 to 2)'subtype``: only a one-dimensional array has slices."""
		signal =   _signal("m", "MT")
		first =    Signal(("s2", ), _subtypeOf(SlicedName(SimpleName("m"), _range(1, 2))))
		rng =      AscendingRangeExpression(IntegerLiteral(1), IntegerLiteral(2))
		second =   Signal(("s3", ), _subtypeOf(ParenthesisName(SimpleName("m"), [rng])))
		warnings = self._resolve(signal, first, second)

		self.assertEqual(2, len(warnings))
		self.assertEqual(
			"Prefix 'm' of slice 'm(1 to 2)' in type mark 'm(1 to 2)'subtype' isn't a one-dimensional array.",
			str(warnings[0])
		)
		self.assertEqual(str(warnings[0]), str(warnings[1]))

	def test_NotAnArray(self) -> None:
		"""``u(1 to 2)'subtype`` of an object of an enumeration type."""
		signal =   _signal("u", "T")
		other =    Signal(("s2", ), _subtypeOf(SlicedName(SimpleName("u"), _range(1, 2))))
		warnings = self._resolve(signal, other)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'u' of type mark 'u(1 to 2)'subtype' isn't an array object.", str(warnings[0]))

	def test_Access(self) -> None:
		"""``variable v : pa(1 to 2)'subtype;``: the prefix of an access type is dereferenced (8.1)."""
		access =   AccessType("AP", _subtypeSymbol("AT"))
		pointer =  Variable(("pa", ), _subtypeSymbol("AP"))
		variable = Variable(("v", ), _subtypeOf(SlicedName(SimpleName("pa"), _range(1, 2))))
		process =  ProcessStatement("proc", declaredItems=[pointer, variable])

		self.assertListEqual([], self._resolve(access, statements=[process]))
		self.assertIs(self._array, variable.Subtype.Reference)


class DesignatedObjects(Testcase):
	"""``ptr.all``: the object an access value designates, of the designated subtype."""

	def setUp(self) -> None:
		self._type =   _enumeration("T", "a", "b")
		self._array =  ArrayType("AT", [_subtypeSymbol("natural")], _subtypeSymbol("T"))
		self._record = RecordType("R", [RecordTypeElement(("f", ), _subtypeSymbol("AT"))])
		self._access = AccessType("AP", _subtypeSymbol("AT"))

	def _resolve(self, *declaredItems) -> list:
		"""Resolve an architecture with ``T``, ``AT``, ``R``, ``AP`` and a process with the declared items."""
		process =      ProcessStatement("proc", declaredItems=declaredItems)
		architecture = Architecture(
			"rtl", _entitySymbol("e"), declaredItems=[self._type, self._array, self._record, self._access],
			statements=[process]
		)
		return _resolve(_design(Entity("e"), architecture, analyze=False))

	def test_AllName(self) -> None:
		"""``variable v : ptr.all'subtype;``."""
		pointer =  Variable(("ptr", ), _subtypeSymbol("AP"))
		variable = Variable(("v", ), _subtypeOf(AllName(SimpleName("ptr"))))

		self.assertListEqual([], self._resolve(pointer, variable))
		self.assertIs(self._array, variable.Subtype.Reference)
		self.assertIs(AttributeKind.Subtype, variable.Subtype.Name.Kind)

	def test_Element(self) -> None:
		"""``variable v : ptr.all'element;``."""
		pointer =  Variable(("ptr", ), _subtypeSymbol("AP"))
		variable = Variable(("v", ), SimpleSubtypeSymbol(AttributeName("element", AllName(SimpleName("ptr")))))

		self.assertListEqual([], self._resolve(pointer, variable))
		self.assertIs(self._type, variable.Subtype.Reference)

	def test_RecordElement(self) -> None:
		"""``variable v1 : pr.all.f'subtype; variable v2 : pr.f'subtype;``: implicit dereference by the second (8.3)."""
		access =  AccessType("RP", _subtypeSymbol("R"))
		pointer = Variable(("pr", ), _subtypeSymbol("RP"))
		first =   Variable(("v1", ), _subtypeOf(SelectedName("f", AllName(SimpleName("pr")))))
		second =  Variable(("v2", ), _subtypeOf(SelectedName("f", SimpleName("pr"))))

		self.assertListEqual([], self._resolve(access, pointer, first, second))
		self.assertIs(self._array, first.Subtype.Reference)
		self.assertIs(self._array, second.Subtype.Reference)

	def test_NotAnAccess(self) -> None:
		"""``s.all'subtype`` of an array object."""
		other =    Variable(("s", ), _subtypeSymbol("AT"))
		variable = Variable(("v", ), _subtypeOf(AllName(SimpleName("s"))))
		warnings = self._resolve(other, variable)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 's' of type mark 's.all'subtype' isn't an object of an access type.", str(warnings[0]))

	def test_Type(self) -> None:
		"""``AP.all'subtype`` is illegal: ``AP`` is a type."""
		variable = Variable(("v", ), _subtypeOf(AllName(SimpleName("AP"))))
		warnings = self._resolve(variable)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'AP' of type mark 'AP.all'subtype' isn't an object of an access type.",
			str(warnings[0])
		)


class ExpandedNames(Testcase):
	"""Expanded names of enclosing declarative regions: ``e.x``, ``rtl.m``, ``proc.v``, ``p.c`` (8.3)."""

	def setUp(self) -> None:
		self._type = _enumeration("T", "a", "b")
		self._port = PortSimpleSignalInterfaceItem(("x", ), Mode.In, _subtypeSymbol("bit"))

	def _resolve(self, *declaredItems, statements=()) -> list:
		"""Resolve entity ``e`` (port ``x``, type ``T``) and an architecture with the declared items and statements."""
		entity =       Entity("e", portItems=[self._port], declaredItems=[self._type])
		architecture = Architecture("rtl", _entitySymbol("e"), declaredItems=declaredItems, statements=statements)
		return _resolve(_design(entity, architecture, analyze=False))

	def test_Entity(self) -> None:
		"""``signal s : e.x'subtype;``: a port of the entity."""
		signal = Signal(("s", ), _subtypeOf(SelectedName("x", SimpleName("e"))))

		self.assertListEqual([], self._resolve(signal))
		self.assertIs(self._port.Subtype.Reference, signal.Subtype.Reference)

	def test_Architecture(self) -> None:
		"""``signal s : rtl.m'subtype;``: a signal of the architecture."""
		other =  _signal("m", "T")
		signal = Signal(("s", ), _subtypeOf(SelectedName("m", SimpleName("rtl"))))

		self.assertListEqual([], self._resolve(other, signal))
		self.assertIs(self._type, signal.Subtype.Reference)

	def test_Process(self) -> None:
		"""``variable w : proc.v'subtype;``: a variable of the process."""
		other =    Variable(("v", ), _subtypeSymbol("T"))
		variable = Variable(("w", ), _subtypeOf(SelectedName("v", SimpleName("proc"))))
		process =  ProcessStatement("proc", declaredItems=[other, variable])

		self.assertListEqual([], self._resolve(statements=[process]))
		self.assertIs(self._type, variable.Subtype.Reference)

	def test_Package(self) -> None:
		"""``constant d : p.c'subtype;`` in package ``p``."""
		first =    _constant("c", "T")
		second =   Constant(("d", ), _subtypeOf(SelectedName("c", SimpleName("p"))), IntegerLiteral(1))
		package =  Package("p", declaredItems=[_enumeration("T", "a", "b"), first, second])
		warnings = _resolve(_design(package, analyze=False))

		self.assertListEqual([], warnings)
		self.assertIs(first.Subtype.Reference, second.Subtype.Reference)

	def test_NotFound(self) -> None:
		"""``rtl.y'subtype``: the architecture declares no ``y``."""
		signal =   Signal(("s", ), _subtypeOf(SelectedName("y", SimpleName("rtl"))))
		warnings = self._resolve(signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'rtl.y' of type mark 'rtl.y'subtype' not found in: rtl.", str(warnings[0]))

	def test_EntityOfArchitecture(self) -> None:
		"""``e.m'subtype``: a signal of the architecture isn't declared by the entity (GHDL)."""
		other =    _signal("m", "T")
		signal =   Signal(("s", ), _subtypeOf(SelectedName("m", SimpleName("e"))))
		warnings = self._resolve(other, signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Prefix 'e.m' of type mark 'e.m'subtype' not found in: e.", str(warnings[0]))

	def test_NoRegion(self) -> None:
		"""``q.y'subtype``: ``q`` is neither visible nor an enclosing region."""
		signal =   Signal(("s", ), _subtypeOf(SelectedName("y", SimpleName("q"))))
		warnings = self._resolve(signal)

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'q' of type mark 'q.y'subtype' isn't a visible package or an enclosing region.",
			str(warnings[0])
		)

	def test_Hidden(self) -> None:
		"""``a.m'subtype`` in architecture ``a``: the enumeration literal ``a`` hides the architecture (GHDL, nvc)."""
		other =        _signal("m", "T")
		signal =       Signal(("s", ), _subtypeOf(SelectedName("m", SimpleName("a"))))
		architecture = Architecture("a", _entitySymbol("e"), declaredItems=[other, signal])
		warnings =     _resolve(_design(Entity("e", declaredItems=[self._type]), architecture, analyze=False))

		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Prefix 'a' of type mark 'a.m'subtype' is neither an object, a type nor a package: EnumerationLiteral.",
			str(warnings[0])
		)
