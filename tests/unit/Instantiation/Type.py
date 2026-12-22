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
"""Tests for pyVHDLModel.Type."""
from pathlib                import Path
from typing                 import Optional as Nullable

from pyTooling.Testing      import Testcase

from pyVHDLModel            import Document, VHDLVersion
from pyVHDLModel.Base       import Direction, Mode, RangeFromName, SimpleRange
from pyVHDLModel.DesignUnit import Package
from pyVHDLModel.Name       import SimpleName, AttributeName
from pyVHDLModel.Symbol     import RangeAttributeSymbol, SimpleSubtypeSymbol, ConstrainedScalarSubtypeSymbol, \
                                   ResolutionFunctionSymbol, ArrayElementResolution, ConstrainedArraySubtypeSymbol, \
                                   SimpleObjectOrFunctionCallSymbol
from pyVHDLModel.Expression import IntegerLiteral, FloatingPointLiteral, EnumerationLiteral, \
                                   CharacterEnumerationLiteral, PhysicalIntegerLiteral
from pyVHDLModel.Object     import Variable
from pyVHDLModel.Interface  import ParameterConstantInterfaceItem, ParameterVariableInterfaceItem, \
                                   ParameterFileInterfaceItem
from pyVHDLModel.Subprogram import ProcedureDeclaration, Function, FunctionDeclaration, Operator, PredefinedOperator, \
                                   PredefinedFunction, PredefinedProcedure, SubprogramDeclarationMixin
from pyVHDLModel.Type       import BaseType, Subtype, RangedScalarType, EnumeratedType, IntegerType, RealType, \
                                   PhysicalType, PhysicalUnit, ArrayType, RecordTypeElement, RecordType, \
                                   ProtectedType, ProtectedTypeBody, AccessType, FileType
from pyVHDLModel.STD        import Bit, Boolean, Standard

from tests.unit             import _Element, _subtypeSymbol


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _range(left: int = 0, right: int = 15, direction: Direction = Direction.To) -> SimpleRange:
	return SimpleRange(IntegerLiteral(left), IntegerLiteral(right), direction)


def _signatures(fullType) -> list[tuple[str, tuple[str, ...], Nullable[str]]]:
	"""
	The implicit operations of a type as (designator, parameter type marks, return type mark) tuples; the return type
	mark of a procedure is ``None``.
	"""
	return [
		(
			operation.Identifier,
			tuple(item.Subtype.Name.Identifier for item in operation.ParameterItems),
			operation.ReturnType.Name.Identifier if isinstance(operation, Function) else None
		)
		for operation in fullType.ImplicitOperations
	]


def _array(identifier: str, element: Nullable[BaseType], elementName: str = "e", dimensions: int = 1) -> ArrayType:
	"""An array type indexed by ``natural``; its element type mark references ``element``, as after resolution."""
	elementSymbol =            _subtypeSymbol(elementName)
	elementSymbol._reference = element

	return ArrayType(identifier, [_subtypeSymbol("natural") for _ in range(dimensions)], elementSymbol)


def _element(identifier: str, elementType: BaseType) -> RecordTypeElement:
	"""A record element; its type mark references ``elementType``, as after resolution."""
	symbol =            _subtypeSymbol(elementType.Identifier)
	symbol._reference = elementType

	return RecordTypeElement((identifier, ), symbol)


def _file(identifier: str, values: Nullable[BaseType], valuesName: str) -> FileType:
	"""A file type; the type mark of its values references ``values``, as after resolution."""
	symbol =            _subtypeSymbol(valuesName)
	symbol._reference = values

	return FileType(identifier, symbol)


def _fileSignatures(
	name:         str,
	readAndWrite: list[tuple[str, tuple[str, ...], None]]
) -> list[tuple[str, tuple[str, ...], Nullable[str]]]:
	"""The file operations of a file type (IEEE Std 1076-2008, 5.5.2), with ``READ`` and ``WRITE`` given."""
	return [
		("file_open",  (name, "string", "file_open_kind"),                     None),
		("file_open",  ("file_open_status", name, "string", "file_open_kind"), None),
		("file_close", (name,),                                                None),
		*readAndWrite,
		("flush",      (name,),                                                None),
		("endfile",    (name,),                                                "boolean")
	]


def _fileSignatures2019(
	name:         str,
	readAndWrite: list[tuple[str, tuple[str, ...], None]]
) -> list[tuple[str, tuple[str, ...], Nullable[str]]]:
	"""The file operations of a file type (IEEE Std 1076-2019, 5.5.2), with ``READ`` and ``WRITE`` given."""
	return [
		("file_open",     (name, "string", "file_open_kind"),                     None),
		("file_open",     ("file_open_status", name, "string", "file_open_kind"), None),
		("file_open",     (name, "string", "file_open_kind"),                     "file_open_status"),
		("file_rewind",   (name,),                                                None),
		("file_seek",     (name, "integer", "file_origin_kind"),                  None),
		("file_truncate", (name, "integer", "file_origin_kind"),                  None),
		("file_state",    (name,),                                                "file_open_state"),
		("file_mode",     (name,),                                                "file_open_kind"),
		("file_position", (name, "file_origin_kind"),                             "integer"),
		("file_size",     (name,),                                                "integer"),
		("file_canseek",  (name,),                                                "boolean"),
		("file_close",    (name,),                                                None),
		*readAndWrite,
		("flush",         (name,),                                                None),
		("endfile",       (name,),                                                "boolean")
	]


def _declare(vhdlVersion: VHDLVersion, *declaredItems: BaseType) -> None:
	"""Declare types in a package of a document of a VHDL version."""
	document = Document(Path("p.vhdl"), vhdlVersion=vhdlVersion)
	document._AddDesignUnit(Package("p", declaredItems=declaredItems))


def _concatenationSignatures(name: str, element: str) -> list[tuple[str, tuple[str, ...], str]]:
	"""The concatenation operators of a one-dimensional array type."""
	return [
		("&", (name,    name),    name),
		("&", (name,    element), name),
		("&", (element, name),    name),
		("&", (element, element), name)
	]


def _orderingSignatures(name: str) -> list[tuple[str, tuple[str, ...], str]]:
	"""The ordering operators and ``MINIMUM``/``MAXIMUM`` of a discrete array type."""
	return [
		("<",       (name, name), "boolean"),
		("<=",      (name, name), "boolean"),
		(">",       (name, name), "boolean"),
		(">=",      (name, name), "boolean"),
		("minimum", (name, name), name),
		("maximum", (name, name), name)
	]


def _logicalSignatures(name: str, element: str) -> list[tuple[str, tuple[str, ...], str]]:
	"""The logical, shift and logical reduction operators of an array type of ``bit`` or ``boolean``."""
	signatures = [("not", (name,), name)]
	for operatorSymbol in ("and", "or", "nand", "nor", "xor", "xnor"):
		signatures.append((operatorSymbol, (name, name), name))

	for operatorSymbol in ("sll", "srl", "sla", "sra", "rol", "ror"):
		signatures.append((operatorSymbol, (name, "integer"), name))

	for operatorSymbol in ("and", "or", "nand", "nor", "xor", "xnor"):
		signatures.append((operatorSymbol, (element, name), name))
		signatures.append((operatorSymbol, (name, element), name))

	for operatorSymbol in ("and", "or", "nand", "nor", "xor", "xnor"):
		signatures.append((operatorSymbol, (name,), element))

	return signatures


def _scalarSignatures(name: str) -> list[tuple[str, tuple[str, ...], str]]:
	"""The implicit operations every scalar type declares."""
	return [
		("=",         (name, name), "boolean"),
		("/=",        (name, name), "boolean"),
		("<",         (name, name), "boolean"),
		("<=",        (name, name), "boolean"),
		(">",         (name, name), "boolean"),
		(">=",        (name, name), "boolean"),
		("minimum",   (name, name), name),
		("maximum",   (name, name), name),
		("to_string", (name,),      "string")
	]


class ParentAndDocumentationWiringAcrossAllLeafTypes(Testcase):
	"""
	Parent and documentation of every concrete type class.

	``BaseType`` provides identifier/documentation/parent handling and the (private,
	regression-tested-here) ``_objectVertex`` slot to every type class - but ``Type``, ``AnonymousType``,
	``FullType``, ``ScalarType``, ``CompositeType`` and ``RangedScalarType`` are pure taxonomy markers
	with no VHDL construct of their own (never directly instantiated anywhere in pyGHDL.dom, confirmed
	by grep) and either add no ``__init__`` override at all, or (``RangedScalarType``) are only ever
	reached through a further concrete subclass - so they are deliberately not instantiated directly
	here. Instead, every *concrete* leaf type below is checked directly, one by one, rather than
	assuming "tested once via the base class" is enough.

	That assumption is exactly what let a real bug through: unlike a true mixin (one shared
	implementation), each concrete leaf class below defines its *own* ``__init__`` that independently
	forwards to ``BaseType.__init__``, so each one carries its own, separate risk of getting that
	forwarding call wrong. Confirmed and fixed here: every single one of them called
	``super().__init__(identifier, parent)`` positionally, which ``BaseType``'s
	``(identifier, documentation=None, parent=None)`` signature silently misinterprets - ``parent``
	landed in the ``documentation`` slot, and the real ``Parent`` chain was never set (e.g.
	``ProtectedType("pt", parent=parent)`` previously left ``.Parent`` as ``None`` and
	``.Documentation`` holding the parent object itself).

	None of these classes exposed their own ``documentation`` parameter at all (only ``BaseType``
	did) - fixed alongside the ``Parent`` bug, since it's the same forwarding call: every constructor
	below now accepts ``documentation`` in the same position as ``BaseType`` itself, so each
	``super().__init__(identifier, documentation, parent)`` call is a plain, correctly-ordered
	positional forward - no ``parent=`` keyword workaround needed anymore.
	"""

	def test_AllLeafTypes(self) -> None:
		parent = _Element()
		builders = (
			("Subtype", lambda: Subtype("t", _subtypeSymbol("natural"), "doc", parent)),
			("EnumeratedType", lambda: EnumeratedType("t", [], "doc", parent)),
			("IntegerType", lambda: IntegerType("t", _range(), "doc", parent)),
			("RealType", lambda: RealType("t", _range(), "doc", parent)),
			("PhysicalType", lambda: PhysicalType("t", _range(), PhysicalUnit("ps"), [], "doc", parent)),
			("ArrayType", lambda: ArrayType("t", [], _subtypeSymbol("natural"), "doc", parent)),
			("RecordType", lambda: RecordType("t", None, "doc", parent)),
			("ProtectedType", lambda: ProtectedType("t", None, "doc", parent)),
			("ProtectedTypeBody", lambda: ProtectedTypeBody("t", None, "doc", parent)),
			("AccessType", lambda: AccessType("t", _subtypeSymbol("natural"), "doc", parent)),
			("FileType", lambda: FileType("t", _subtypeSymbol("natural"), "doc", parent)),
		)
		for name, build in builders:
			with self.subTest(type=name):
				instance = build()

				self.assertIs(parent, instance.Parent)
				self.assertEqual("doc", instance.Documentation)

	def test_ObjectVertexRegression(self) -> None:
		"""
		A type's object vertex is initialized to ``None``.

		Regression test, checked once via ``EnumeratedType`` as a representative leaf class (the
		bug was in ``BaseType.__init__`` itself, shared unchanged by every leaf type): the constructor
		previously assigned a bare local variable (``_objectVertex = None``) instead of
		``self._objectVertex = None``, so the declared slot was never actually initialized by the
		constructor - only ever set from the outside, later, by the object-graph builder in
		pyVHDLModel/__init__.py. There's no public property for it (unlike
		``Object.Obj.ObjectVertex``), so this is checked via the private attribute directly.
		"""
		enumType = EnumeratedType("t", [])

		self.assertIsNone(enumType._objectVertex)


class Subtypes(Testcase):
	def test_Construction(self) -> None:
		symbol = _subtypeSymbol("std_logic")
		subtype = Subtype("my_std_logic", symbol)

		self.assertEqual("my_std_logic", subtype.Identifier)
		self.assertIs(symbol, subtype.Type)
		self.assertIsNone(subtype.BaseType)
		self.assertIsNone(subtype.Range)
		self.assertIsNone(subtype.ResolutionFunction)
		self.assertEqual("subtype my_std_logic is None", str(subtype))

	def test_RangeConstraint(self) -> None:
		"""``subtype nibble is integer range 0 to 15;``: the range is the constraint of the subtype indication."""
		rng =     SimpleRange(IntegerLiteral(0), IntegerLiteral(15), Direction.To)
		symbol =  ConstrainedScalarSubtypeSymbol(SimpleName("integer"), rng)
		subtype = Subtype("nibble", symbol)

		self.assertIs(symbol, subtype.Type)
		self.assertIs(rng, subtype.Range)

	def test_ResolutionFunction(self) -> None:
		"""``subtype std_logic is resolved std_ulogic;``: the function the resolution function name references."""
		resolution = ResolutionFunctionSymbol(SimpleName("resolved"))
		subtype =    Subtype("std_logic", SimpleSubtypeSymbol(SimpleName("std_ulogic"), resolution=resolution))

		self.assertIsNone(subtype.ResolutionFunction)

		function =            FunctionDeclaration("resolved", SimpleSubtypeSymbol(SimpleName("std_ulogic")))
		resolution.Function = function

		self.assertIs(function, subtype.ResolutionFunction)

	def test_ResolutionFunction_ArrayElementResolution(self) -> None:
		"""``subtype std_logic_vector is (resolved) std_ulogic_vector;``: the resolution function resolves the elements."""
		function =          ResolutionFunctionSymbol(SimpleName("resolved"))
		function.Function = FunctionDeclaration("resolved", SimpleSubtypeSymbol(SimpleName("std_ulogic")))
		resolution =        ArrayElementResolution(function)
		subtype =           Subtype(
			"std_logic_vector",
			SimpleSubtypeSymbol(SimpleName("std_ulogic_vector"), resolution=resolution)
		)

		self.assertIsNone(subtype.ResolutionFunction)


class EnumeratedTypes(Testcase):
	def test_Construction(self) -> None:
		literal0 = CharacterEnumerationLiteral("0")
		literal1 = CharacterEnumerationLiteral("1")
		enumType = EnumeratedType("my_bit", [literal0, literal1])

		self.assertEqual(2, len(enumType.Literals))
		self.assertIs(enumType, literal0.Parent)
		self.assertIs(enumType, literal1.Parent)
		self.assertEqual("my_bit is ('0', '1')", str(enumType))

	def test_BaseType(self) -> None:
		"""A type is its own base type."""
		enumType = EnumeratedType("my_bit", [CharacterEnumerationLiteral("0")])

		self.assertIs(enumType, enumType.BaseType)

	def test_NoLiterals(self) -> None:
		"""``literals`` has no default value in the signature, but the body still guards for ``None``
		explicitly - accepted here even though nothing currently calls it that way."""
		enumType = EnumeratedType("empty", None)

		self.assertEqual(0, len(enumType.Literals))


class IntegerTypes(Testcase):
	"""
	Integer types with a literal or an attribute range.

	Also covers ``RangedScalarType.Range`` (shared, unmodified, by ``IntegerType``/``RealType``/
	``PhysicalType``): it accepts any ``Range``, so either a ``SimpleRange`` or a ``RangeFromName`` for an
	attribute-based range like ``type t is range r'range;`` - checked once here since this behaviour
	genuinely is a single, shared implementation, unlike the constructor-forwarding concern above.
	"""

	def test_WithLiteralRange(self) -> None:
		rng = _range(0, 15)
		integerType = IntegerType("nibble", rng)

		self.assertIs(rng, integerType.Range)
		self.assertEqual("nibble is range 0 to 15", str(integerType))

	def test_WithAttributeRange(self) -> None:
		rng = RangeFromName(RangeAttributeSymbol(AttributeName("range", SimpleName("r"))))
		integerType = IntegerType("t", rng)

		self.assertIs(rng, integerType.Range)


class RealTypes(Testcase):
	def test_Construction(self) -> None:
		rng = _range(0, 1)
		realType = RealType("fraction", rng)

		self.assertIs(rng, realType.Range)
		self.assertEqual("fraction is range 0 to 1", str(realType))

	def test_FloatingPointRange(self) -> None:
		"""``type fraction is range 0.0 to 1.0;``"""
		rng =      SimpleRange(FloatingPointLiteral(0.0), FloatingPointLiteral(1.0), Direction.To)
		realType = RealType("fraction", rng)

		self.assertIs(rng, realType.Range)
		self.assertEqual("fraction is range 0.0 to 1.0", str(realType))


class PhysicalUnits(Testcase):
	def test_Documentation_Default(self) -> None:
		self.assertIsNone(PhysicalUnit("ps").Documentation)

	def test_Documentation(self) -> None:
		self.assertEqual("doc", PhysicalUnit("ps", documentation="doc").Documentation)

	def test_NormalizedDesignator(self) -> None:
		"""The key a namespace indexes the unit by: its normalized identifier."""
		self.assertEqual("ps", PhysicalUnit("PS").NormalizedDesignator)


class PhysicalTypes(Testcase):
	def test_Construction(self) -> None:
		rng =          _range(0, 1000)
		primaryUnit =  PhysicalUnit("fs")
		picoSeconds =  PhysicalUnit("ps", PhysicalIntegerLiteral(1000, "fs"))
		physicalType = PhysicalType("my_time", rng, primaryUnit, [picoSeconds])

		self.assertIs(rng, physicalType.Range)
		self.assertIs(primaryUnit, physicalType.PrimaryUnit)
		self.assertListEqual([picoSeconds], physicalType.SecondaryUnits)
		self.assertEqual("my_time is range 0 to 1000 units fs; ps = 1000 fs;", str(physicalType))

	def test_NoSecondaryUnits(self) -> None:
		physicalType = PhysicalType("my_time", _range(0, 1000), PhysicalUnit("ps"), [])

		self.assertListEqual([], physicalType.SecondaryUnits)

	def test_Parents(self) -> None:
		"""The physical type is the parent of its units; a secondary unit is the parent of its value."""
		femtoSeconds = PhysicalIntegerLiteral(1000, "fs")
		primaryUnit =  PhysicalUnit("fs")
		picoSeconds =  PhysicalUnit("ps", femtoSeconds)
		physicalType = PhysicalType("my_time", _range(0, 1000), primaryUnit, [picoSeconds])

		self.assertIs(physicalType, primaryUnit.Parent)
		self.assertIs(physicalType, picoSeconds.Parent)
		self.assertIs(picoSeconds, femtoSeconds.Parent)

	def test_Documentation(self) -> None:
		"""The units keep their documentation comment."""
		primaryUnit =  PhysicalUnit("fs", documentation="--! Femtoseconds.")
		picoSeconds =  PhysicalUnit("ps", PhysicalIntegerLiteral(1000, "fs"), documentation="--! Picoseconds.")
		physicalType = PhysicalType("my_time", _range(0, 1000), primaryUnit, [picoSeconds])

		self.assertEqual("--! Femtoseconds.", physicalType.PrimaryUnit.Documentation)
		self.assertEqual("--! Picoseconds.", physicalType.SecondaryUnits[0].Documentation)

	def test_PrimaryUnit_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			PhysicalType("my_time", _range(0, 1000), None, [])

		self.assertEqual("Parameter 'primaryUnit' is None.", str(context.exception))

	def test_PrimaryUnit_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			PhysicalType("my_time", _range(0, 1000), "fs", [])

		self.assertEqual("Parameter 'primaryUnit' is not of type 'PhysicalUnit'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_PrimaryUnit_WithValue(self) -> None:
		with self.assertRaises(ValueError) as context:
			PhysicalType("my_time", _range(0, 1000), PhysicalUnit("ps", PhysicalIntegerLiteral(1000, "fs")), [])

		self.assertEqual("Parameter 'primaryUnit' has a value.", str(context.exception))
		self.assertListEqual(["Got value '1000 fs'."], context.exception.__notes__)

	def test_SecondaryUnits_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			PhysicalType("my_time", _range(0, 1000), PhysicalUnit("fs"), None)

		self.assertEqual("Parameter 'secondaryUnits' is None.", str(context.exception))

	def test_SecondaryUnits_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			PhysicalType("my_time", _range(0, 1000), PhysicalUnit("fs"), 1)

		self.assertEqual("Parameter 'secondaryUnits' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_SecondaryUnits_ElementType(self) -> None:
		with self.assertRaises(TypeError) as context:
			PhysicalType("my_time", _range(0, 1000), PhysicalUnit("fs"), [("ps", PhysicalIntegerLiteral(1000, "fs"))])

		self.assertEqual("Element of parameter 'secondaryUnits' is not of type 'PhysicalUnit'.", str(context.exception))
		self.assertListEqual(["Got type 'tuple'."], context.exception.__notes__)

	def test_SecondaryUnits_ElementWithoutValue(self) -> None:
		with self.assertRaises(ValueError) as context:
			PhysicalType("my_time", _range(0, 1000), PhysicalUnit("fs"), [PhysicalUnit("ps")])

		self.assertEqual("Element 'ps' of parameter 'secondaryUnits' has no value.", str(context.exception))
		self.assertListEqual(["Only the primary unit has no value."], context.exception.__notes__)


class ArrayTypes(Testcase):
	"""
	Array types; the parent of indices and element subtype isn't wired yet.

	Regression-tracking test, not a regression fix: still-open gap, already confirmed and
	documented in the gap analysis - ``ArrayType.__init__`` deliberately (if unfortunately) never
	wires up ``Parent`` for its indices or element subtype (both ``.Parent = self`` lines are
	commented out with a FIXME). This locks in the *current* behaviour so a future fix shows up as an
	intentional test change, not a silent regression.
	"""

	def test_Construction(self) -> None:
		index = _range(0, 7)
		elementSubtype = _subtypeSymbol("std_logic")
		arrayType = ArrayType("my_vector", [index], elementSubtype)

		self.assertEqual(1, len(arrayType.Dimensions))
		self.assertIs(index, arrayType.Dimensions[0])
		self.assertIs(elementSubtype, arrayType.ElementType)
		self.assertEqual("my_vector is array(0 to 7) of std_logic?", str(arrayType))

	def test_Parent(self) -> None:
		"""An array type is the parent of its index ranges and its element subtype."""
		index =          _range(0, 7)
		elementSubtype = _subtypeSymbol("std_logic")
		arrayType =      ArrayType("my_vector", [index], elementSubtype)

		self.assertIs(arrayType, index.Parent)
		self.assertIs(arrayType, elementSubtype.Parent)


class RecordTypeElements(Testcase):
	def test_Construction(self) -> None:
		subtype = _subtypeSymbol("natural")
		element = RecordTypeElement(["a", "b"], subtype)

		self.assertEqual(("a", "b"), element.Identifiers)
		self.assertIs(subtype, element.Subtype)
		self.assertIs(element, subtype.Parent)
		self.assertEqual("a, b : natural?", str(element))
		self.assertIsNone(element.Documentation)

	def test_WithDocumentation(self) -> None:
		"""A record element may carry a doc comment, like every other declaration."""
		element = RecordTypeElement(["a"], _subtypeSymbol("natural"), "--! The first field.")

		self.assertEqual("--! The first field.", element.Documentation)


class RecordTypes(Testcase):
	def test_WithElements(self) -> None:
		element = RecordTypeElement(["a"], _subtypeSymbol("natural"))
		recordType = RecordType("my_record", [element])

		self.assertEqual(1, len(recordType.Elements))
		self.assertIs(element, recordType.Elements[0])
		self.assertIs(recordType, element.Parent)
		self.assertEqual("my_record is record a : natural?;", str(recordType))

	def test_NoElements(self) -> None:
		recordType = RecordType("my_record")

		self.assertEqual(0, len(recordType.Elements))
		self.assertDictEqual({}, recordType.ElementsByIdentifier)

	def test_ElementsByIdentifier(self) -> None:
		"""An element with an identifier list is indexed by each identifier, normalized."""
		first =      RecordTypeElement(["Re", "Im"], _subtypeSymbol("real"))
		second =     RecordTypeElement(["valid"], _subtypeSymbol("bit"))
		recordType = RecordType("complex", [first, second])

		self.assertDictEqual({"re": first, "im": first, "valid": second}, recordType.ElementsByIdentifier)


class ProtectedTypes(Testcase):
	"""
	Protected type declarations and their methods.

	A protected type declaration admits subprogram declarations only, so ``DeclaredItems`` and
	``Methods`` hold the same items. Real ``Procedure`` instances are needed because ``Methods`` is
	defined by type, not by position.
	"""

	def test_WithMethods(self) -> None:
		method =        ProcedureDeclaration("increment")
		protectedType = ProtectedType("my_protected", [method])

		self.assertEqual(1, len(protectedType.DeclaredItems))
		self.assertEqual(1, len(protectedType.Methods))
		self.assertIs(method, protectedType.Methods[0])
		self.assertIs(protectedType, method.Parent)

	def test_NoMethods(self) -> None:
		protectedType = ProtectedType("my_protected")

		self.assertEqual(0, len(protectedType.DeclaredItems))
		self.assertEqual(0, len(protectedType.Methods))

	def test_IndexDeclaredItems(self) -> None:
		method =        ProcedureDeclaration("increment")
		protectedType = ProtectedType("my_protected", [method])
		protectedType.IndexDeclaredItems()

		self.assertIn("increment", protectedType.Procedures)
		self.assertIn("increment", protectedType._namespace._elements)


class ProtectedTypeBodies(Testcase):
	"""A protected type body's declarative part matches a subprogram's, so it may declare more than
	methods. ``Methods`` is the subprogram subset of ``DeclaredItems``, not all of them."""

	def test_WithDeclaredItems(self) -> None:
		variable = Variable(["count"], _subtypeSymbol("natural"))
		method =   ProcedureDeclaration("increment")
		body =     ProtectedTypeBody("my_protected", [variable, method])

		self.assertEqual(2, len(body.DeclaredItems))
		self.assertEqual(1, len(body.Methods))
		self.assertIs(method, body.Methods[0])
		self.assertIs(body, variable.Parent)
		self.assertIs(body, method.Parent)

	def test_NoDeclaredItems(self) -> None:
		body = ProtectedTypeBody("my_protected")

		self.assertEqual(0, len(body.DeclaredItems))
		self.assertEqual(0, len(body.Methods))

	def test_IndexDeclaredItems(self) -> None:
		variable = Variable(["count"], _subtypeSymbol("natural"))
		method =   ProcedureDeclaration("increment")
		body =     ProtectedTypeBody("my_protected", [variable, method])
		body.IndexDeclaredItems()

		self.assertIn("count", body.Variables)
		self.assertIn("increment", body.Procedures)
		self.assertIn("count", body._namespace._elements)
		self.assertIn("increment", body._namespace._elements)


class AccessTypes(Testcase):
	def test_Construction(self) -> None:
		designated = _subtypeSymbol("natural")
		accessType = AccessType("my_pointer", designated)

		self.assertIs(designated, accessType.DesignatedSubtype)
		self.assertIs(accessType, designated.Parent)
		self.assertEqual("my_pointer is access natural?", str(accessType))


class FileTypes(Testcase):
	"""Regression test: ``__str__`` previously read ``"...is access ..."`` - copy-pasted from
	``AccessType`` - instead of the correct ``"...is file of ..."``."""

	def test_Construction(self) -> None:
		designated = _subtypeSymbol("character")
		fileType = FileType("text", designated)

		self.assertIs(designated, fileType.DesignatedSubtype)
		self.assertIs(fileType, designated.Parent)
		self.assertEqual("text is file of character?", str(fileType))


class ImplicitOperations(Testcase):
	"""The operations a type declares implicitly (IEEE Std 1076-2008, 5): their designators and type marks."""

	def test_EnumeratedType(self) -> None:
		enumType = EnumeratedType("state", [EnumerationLiteral("idle"), EnumerationLiteral("run")])

		self.assertListEqual(_scalarSignatures("state"), _signatures(enumType))

	def test_IntegerType(self) -> None:
		integerType = IntegerType("nibble", _range())

		self.assertListEqual(
			[
				*_scalarSignatures("nibble"),
				("+",   ("nibble", "nibble"),  "nibble"),
				("-",   ("nibble", "nibble"),  "nibble"),
				("*",   ("nibble", "nibble"),  "nibble"),
				("/",   ("nibble", "nibble"),  "nibble"),
				("mod", ("nibble", "nibble"),  "nibble"),
				("rem", ("nibble", "nibble"),  "nibble"),
				("+",   ("nibble",),           "nibble"),
				("-",   ("nibble",),           "nibble"),
				("abs", ("nibble",),           "nibble"),
				("**",  ("nibble", "integer"), "nibble")
			],
			_signatures(integerType)
		)

	def test_RealType(self) -> None:
		realType = RealType("fraction", _range())

		self.assertListEqual(
			[
				*_scalarSignatures("fraction"),
				("+",   ("fraction", "fraction"), "fraction"),
				("-",   ("fraction", "fraction"), "fraction"),
				("*",   ("fraction", "fraction"), "fraction"),
				("/",   ("fraction", "fraction"), "fraction"),
				("+",   ("fraction",),            "fraction"),
				("-",   ("fraction",),            "fraction"),
				("abs", ("fraction",),            "fraction"),
				("**",  ("fraction", "integer"),  "fraction")
			],
			_signatures(realType)
		)

	def test_PhysicalType(self) -> None:
		physicalType = PhysicalType("my_time", _range(0, 1000), PhysicalUnit("ps"), [])

		self.assertListEqual(
			[
				*_scalarSignatures("my_time"),
				("+",   ("my_time", "my_time"), "my_time"),
				("-",   ("my_time", "my_time"), "my_time"),
				("mod", ("my_time", "my_time"), "my_time"),
				("rem", ("my_time", "my_time"), "my_time"),
				("+",   ("my_time",),           "my_time"),
				("-",   ("my_time",),           "my_time"),
				("abs", ("my_time",),           "my_time"),
				("*",   ("my_time", "integer"), "my_time"),
				("*",   ("integer", "my_time"), "my_time"),
				("/",   ("my_time", "integer"), "my_time"),
				("*",   ("my_time", "real"),    "my_time"),
				("*",   ("real", "my_time"),    "my_time"),
				("/",   ("my_time", "real"),    "my_time"),
				("/",   ("my_time", "my_time"), "universal_integer")
			],
			_signatures(physicalType)
		)

	def test_ArrayType_Unresolved(self) -> None:
		"""An unresolved element type mark: the equality operators and the concatenation of two arrays."""
		arrayType = _array("v", None)

		self.assertListEqual(
			[("=", ("v", "v"), "boolean"), ("/=", ("v", "v"), "boolean"), ("&", ("v", "v"), "v")],
			_signatures(arrayType)
		)

	def test_ArrayType_UnresolvedSubtype(self) -> None:
		"""An element subtype without base type: the element is typed by the subtype, but its kind is unknown."""
		arrayType = _array("v", Subtype("s", _subtypeSymbol("unknown")), "s")

		self.assertListEqual(
			[("=", ("v", "v"), "boolean"), ("/=", ("v", "v"), "boolean"), *_concatenationSignatures("v", "s")],
			_signatures(arrayType)
		)

	def test_ArrayType_MultiDimensional(self) -> None:
		"""A two-dimensional array type has the equality operators only."""
		arrayType = _array("m", Bit(), "bit", dimensions=2)

		self.assertListEqual([("=", ("m", "m"), "boolean"), ("/=", ("m", "m"), "boolean")], _signatures(arrayType))

	def test_ArrayType_Enumerated(self) -> None:
		"""A discrete element type of identifiers: ordering, concatenation, ``MINIMUM``/``MAXIMUM`` of the elements."""
		arrayType = _array("v", EnumeratedType("state", [EnumerationLiteral("idle"), EnumerationLiteral("run")]), "state")

		self.assertListEqual(
			[
				("=",  ("v", "v"), "boolean"),
				("/=", ("v", "v"), "boolean"),
				*_orderingSignatures("v"),
				*_concatenationSignatures("v", "state"),
				("minimum", ("v",), "state"),
				("maximum", ("v",), "state")
			],
			_signatures(arrayType)
		)

	def test_ArrayType_Integer(self) -> None:
		arrayType = _array("v", IntegerType("nibble", _range()), "nibble")

		self.assertListEqual(
			[
				("=",  ("v", "v"), "boolean"),
				("/=", ("v", "v"), "boolean"),
				*_orderingSignatures("v"),
				*_concatenationSignatures("v", "nibble"),
				("minimum", ("v",), "nibble"),
				("maximum", ("v",), "nibble")
			],
			_signatures(arrayType)
		)

	def test_ArrayType_Real(self) -> None:
		"""A scalar, not discrete element type: no ordering."""
		arrayType = _array("v", RealType("fraction", _range()), "fraction")

		self.assertListEqual(
			[
				("=",  ("v", "v"), "boolean"),
				("/=", ("v", "v"), "boolean"),
				*_concatenationSignatures("v", "fraction"),
				("minimum", ("v",), "fraction"),
				("maximum", ("v",), "fraction")
			],
			_signatures(arrayType)
		)

	def test_ArrayType_Record(self) -> None:
		"""A composite element type: equality and concatenation only."""
		arrayType = _array("v", RecordType("rec", None), "rec")

		self.assertListEqual(
			[("=", ("v", "v"), "boolean"), ("/=", ("v", "v"), "boolean"), *_concatenationSignatures("v", "rec")],
			_signatures(arrayType)
		)

	def test_ArrayType_Bit(self) -> None:
		"""Element type ``bit``: also logical, shift, reduction and matching operators and ``TO_STRING``."""
		arrayType = _array("bv", Bit(), "bit")

		self.assertListEqual(
			[
				("=",  ("bv", "bv"), "boolean"),
				("/=", ("bv", "bv"), "boolean"),
				*_orderingSignatures("bv"),
				*_concatenationSignatures("bv", "bit"),
				("minimum", ("bv",), "bit"),
				("maximum", ("bv",), "bit"),
				*_logicalSignatures("bv", "bit"),
				("?=",  ("bv", "bv"), "bit"),
				("?/=", ("bv", "bv"), "bit"),
				("to_string", ("bv",), "string")
			],
			_signatures(arrayType)
		)

	def test_ArrayType_Boolean(self) -> None:
		"""Element type ``boolean``: logical, shift and reduction operators, no matching operators, no ``TO_STRING``."""
		arrayType = _array("bv", Boolean(), "boolean")

		self.assertListEqual(
			[
				("=",  ("bv", "bv"), "boolean"),
				("/=", ("bv", "bv"), "boolean"),
				*_orderingSignatures("bv"),
				*_concatenationSignatures("bv", "boolean"),
				("minimum", ("bv",), "boolean"),
				("maximum", ("bv",), "boolean"),
				*_logicalSignatures("bv", "boolean")
			],
			_signatures(arrayType)
		)

	def test_ArrayType_Character(self) -> None:
		"""``character`` has identifier literals too (``nul``, ...), so ``string`` declares no ``TO_STRING``."""
		arrayType = _array("str", Standard().Types["character"], "character")

		self.assertListEqual(
			[
				("=",  ("str", "str"), "boolean"),
				("/=", ("str", "str"), "boolean"),
				*_orderingSignatures("str"),
				*_concatenationSignatures("str", "character"),
				("minimum", ("str",), "character"),
				("maximum", ("str",), "character")
			],
			_signatures(arrayType)
		)

	def test_ArrayType_CharacterLiterals(self) -> None:
		"""A character type containing only character literals: ``TO_STRING``."""
		element =   EnumeratedType("digit", [CharacterEnumerationLiteral("0"), CharacterEnumerationLiteral("1")])
		arrayType = _array("v", element, "digit")

		self.assertEqual(("to_string", ("v",), "string"), _signatures(arrayType)[-1])

	def test_ArrayType_Subtype(self) -> None:
		"""The element subtype counts by its base type; its type mark names the subtype."""
		subtype =           Subtype("my_bit", _subtypeSymbol("bit"))
		subtype._baseType = Bit()
		arrayType =         _array("bv", subtype, "my_bit")

		self.assertIn(("?=", ("bv", "bv"), "my_bit"), _signatures(arrayType))

	def test_ArrayType_ElementTypeMark(self) -> None:
		"""A parameter of the element type references the element type mark's reference."""
		element =     Bit()
		arrayType =   _array("bv", element, "bit")
		concatenate = [operation for operation in arrayType.ImplicitOperations if operation.Identifier == "&"][1]
		left, right = concatenate.ParameterItems

		self.assertIs(arrayType, left.Subtype.Reference)
		self.assertIs(element, right.Subtype.Reference)

	def test_RecordType(self) -> None:
		recordType = RecordType("rec", None)

		self.assertListEqual(
			[("=", ("rec", "rec"), "boolean"), ("/=", ("rec", "rec"), "boolean")],
			_signatures(recordType)
		)

	def test_AccessType(self) -> None:
		"""The equality operators and ``DEALLOCATE`` (IEEE Std 1076-2008, 5.4.3)."""
		accessType = AccessType("ptr", _subtypeSymbol("natural"))

		self.assertListEqual(
			[("=", ("ptr", "ptr"), "boolean"), ("/=", ("ptr", "ptr"), "boolean"), ("deallocate", ("ptr",), None)],
			_signatures(accessType)
		)

	def test_Deallocate(self) -> None:
		"""``procedure DEALLOCATE (P: inout AT)``: a predefined procedure with a variable parameter."""
		accessType = AccessType("ptr", _subtypeSymbol("natural"))
		deallocate = accessType.ImplicitOperations[2]
		parameter =  deallocate.ParameterItems[0]

		self.assertIsInstance(deallocate, PredefinedProcedure)
		self.assertIs(accessType, deallocate.Parent)
		self.assertIsInstance(parameter, ParameterVariableInterfaceItem)
		self.assertTupleEqual(("P",), parameter.Identifiers)
		self.assertIs(Mode.InOut, parameter.Mode)
		self.assertIs(accessType, parameter.Subtype.Reference)
		self.assertIsNone(parameter.DefaultExpression)
		self.assertIsInstance(deallocate, SubprogramDeclarationMixin)

	def test_FileType(self) -> None:
		"""A file type of a scalar type: the file operations, no equality."""
		fileType = _file("ft", IntegerType("nibble", _range()), "nibble")

		self.assertListEqual(
			_fileSignatures("ft", [("read", ("ft", "nibble"), None), ("write", ("ft", "nibble"), None)]),
			_signatures(fileType)
		)

	def test_FileType_Unresolved(self) -> None:
		"""An unresolved type mark of the values: no ``READ`` and ``WRITE``."""
		self.assertListEqual(_fileSignatures("ft", []), _signatures(_file("ft", None, "e")))

	def test_ProtectedType(self) -> None:
		"""A protected type has no equality."""
		self.assertTupleEqual((), ProtectedType("pt", None).ImplicitOperations)

	def test_ProtectedTypeBody(self) -> None:
		"""A protected type body declares nothing implicitly; its protected type does."""
		self.assertTupleEqual((), ProtectedTypeBody("pt", None).ImplicitOperations)

	def test_Operator(self) -> None:
		"""An operator is a predefined operator of its type: a type mark naming the type references it."""
		integerType = IntegerType("nibble", _range())
		equal =       integerType.ImplicitOperations[0]
		left, right = equal.ParameterItems

		self.assertIsInstance(equal, PredefinedOperator)
		self.assertIsInstance(equal, Operator)
		self.assertIs(integerType, equal.Parent)
		self.assertTupleEqual(("L",), left.Identifiers)
		self.assertTupleEqual(("R",), right.Identifiers)
		self.assertIs(integerType, left.Subtype.Reference)
		self.assertIs(integerType, right.Subtype.Reference)
		self.assertFalse(equal.ReturnType.IsResolved)
		self.assertIsInstance(equal, SubprogramDeclarationMixin)

	def test_Function(self) -> None:
		"""``MINIMUM`` is a predefined function of its type, no operator."""
		integerType = IntegerType("nibble", _range())
		minimum =     integerType.ImplicitOperations[6]

		self.assertEqual("minimum", minimum.Identifier)
		self.assertIsInstance(minimum, PredefinedFunction)
		self.assertNotIsInstance(minimum, Operator)
		self.assertIs(integerType, minimum.Parent)

	def test_Kept(self) -> None:
		"""The operations are created on the first access and kept."""
		integerType = IntegerType("nibble", _range())

		self.assertIs(integerType.ImplicitOperations, integerType.ImplicitOperations)


class FileOperations(Testcase):
	"""The file operations of a file type (IEEE Std 1076-2008, 5.5.2): parameters and the ``READ`` of arrays."""

	def test_FileOpen(self) -> None:
		"""``FILE_OPEN`` with ``Status``: its parameters' classes, modes, type marks and default value."""
		fileType = _file("ft", IntegerType("nibble", _range()), "nibble")
		fileOpen = fileType.ImplicitOperations[1]
		status, file, externalName, openKind = fileOpen.ParameterItems

		self.assertIsInstance(fileOpen, PredefinedProcedure)
		self.assertIs(fileType, fileOpen.Parent)
		self.assertIsInstance(status, ParameterVariableInterfaceItem)
		self.assertTupleEqual(("Status",), status.Identifiers)
		self.assertIs(Mode.Out, status.Mode)
		self.assertEqual("file_open_status", status.Subtype.Name.Identifier)
		self.assertIsInstance(file, ParameterFileInterfaceItem)
		self.assertTupleEqual(("F",), file.Identifiers)
		self.assertIs(fileType, file.Subtype.Reference)
		self.assertIsInstance(externalName, ParameterConstantInterfaceItem)
		self.assertTupleEqual(("External_Name",), externalName.Identifiers)
		self.assertIs(Mode.In, externalName.Mode)
		self.assertIsNone(externalName.DefaultExpression)
		self.assertIsInstance(openKind, ParameterConstantInterfaceItem)
		self.assertTupleEqual(("Open_Kind",), openKind.Identifiers)
		self.assertIs(Mode.In, openKind.Mode)
		self.assertIsInstance(openKind.DefaultExpression, SimpleObjectOrFunctionCallSymbol)
		self.assertEqual("read_mode", openKind.DefaultExpression.Name.Identifier)

	def test_ReadWrite(self) -> None:
		"""``READ`` has a variable ``VALUE`` of mode ``out``, ``WRITE`` a constant of mode ``in``; both reference it."""
		nibble =   IntegerType("nibble", _range())
		fileType = _file("ft", nibble, "nibble")
		read =     fileType.ImplicitOperations[3]
		write =    fileType.ImplicitOperations[4]

		self.assertIsInstance(read, PredefinedProcedure)
		self.assertIsInstance(read.ParameterItems[1], ParameterVariableInterfaceItem)
		self.assertTupleEqual(("VALUE",), read.ParameterItems[1].Identifiers)
		self.assertIs(Mode.Out, read.ParameterItems[1].Mode)
		self.assertIs(nibble, read.ParameterItems[1].Subtype.Reference)
		self.assertIsInstance(write, PredefinedProcedure)
		self.assertIsInstance(write.ParameterItems[1], ParameterConstantInterfaceItem)
		self.assertTupleEqual(("VALUE",), write.ParameterItems[1].Identifiers)
		self.assertIs(Mode.In, write.ParameterItems[1].Mode)
		self.assertIs(nibble, write.ParameterItems[1].Subtype.Reference)

	def test_EndFile(self) -> None:
		"""``ENDFILE`` is a pure predefined function returning ``BOOLEAN``."""
		fileType = _file("ft", IntegerType("nibble", _range()), "nibble")
		endFile =  fileType.ImplicitOperations[-1]

		self.assertIsInstance(endFile, PredefinedFunction)
		self.assertIs(fileType, endFile.Parent)
		self.assertTrue(endFile.IsPure)
		self.assertEqual("boolean", endFile.ReturnType.Name.Identifier)
		self.assertIsInstance(endFile.ParameterItems[0], ParameterFileInterfaceItem)

	def test_UnconstrainedArray(self) -> None:
		"""An unconstrained array type: ``READ`` returns the length in ``LENGTH : out NATURAL``."""
		fileType = _file("ft", _array("bv", Bit(), "bit"), "bv")
		read =     fileType.ImplicitOperations[3]

		self.assertListEqual(
			_fileSignatures("ft", [("read", ("ft", "bv", "natural"), None), ("write", ("ft", "bv"), None)]),
			_signatures(fileType)
		)
		self.assertIsInstance(read.ParameterItems[2], ParameterVariableInterfaceItem)
		self.assertTupleEqual(("LENGTH",), read.ParameterItems[2].Identifiers)
		self.assertIs(Mode.Out, read.ParameterItems[2].Mode)

	def test_ConstrainedArray(self) -> None:
		"""A constrained array type: ``READ`` without ``LENGTH``."""
		elementSymbol =            _subtypeSymbol("bit")
		elementSymbol._reference = Bit()
		fileType =                 _file("ft", ArrayType("byte", [_range(0, 7)], elementSymbol), "byte")

		self.assertListEqual(
			_fileSignatures("ft", [("read", ("ft", "byte"), None), ("write", ("ft", "byte"), None)]),
			_signatures(fileType)
		)

	def test_ConstrainedSubtype(self) -> None:
		"""A subtype constraining an unconstrained array type: ``READ`` without ``LENGTH``."""
		symbol =            ConstrainedArraySubtypeSymbol(SimpleName("bv"), [_range(0, 7)])
		symbol._reference = _array("bv", Bit(), "bit")
		fileType =          _file("ft", Subtype("byte", symbol), "byte")

		self.assertListEqual(
			_fileSignatures("ft", [("read", ("ft", "byte"), None), ("write", ("ft", "byte"), None)]),
			_signatures(fileType)
		)

	def test_UnconstrainedSubtype(self) -> None:
		"""A subtype of an unconstrained array type without constraint: ``READ`` with ``LENGTH``."""
		symbol =            _subtypeSymbol("bv")
		symbol._reference = _array("bv", Bit(), "bit")
		fileType =          _file("ft", Subtype("bits", symbol), "bits")

		self.assertEqual(("read", ("ft", "bits", "natural"), None), _signatures(fileType)[3])

	def test_Document_VHDL2008(self) -> None:
		"""A file type in a VHDL-2008 document declares the file operations of IEEE Std 1076-2008."""
		fileType = _file("ft", IntegerType("nibble", _range()), "nibble")
		_declare(VHDLVersion.VHDL2008, fileType)

		self.assertListEqual(
			_fileSignatures("ft", [("read", ("ft", "nibble"), None), ("write", ("ft", "nibble"), None)]),
			_signatures(fileType)
		)

	def test_VHDL2019(self) -> None:
		"""VHDL-2019 adds the function ``FILE_OPEN`` and the operations of the file position, size and state."""
		fileType = _file("ft", _array("bv", Bit(), "bit"), "bv")
		_declare(VHDLVersion.VHDL2019, fileType)

		self.assertListEqual(
			_fileSignatures2019("ft", [("read", ("ft", "bv", "natural"), None), ("write", ("ft", "bv"), None)]),
			_signatures(fileType)
		)

	def test_FileOpen_VHDL2019(self) -> None:
		"""The function ``FILE_OPEN`` is impure and returns ``FILE_OPEN_STATUS``."""
		fileType = _file("ft", IntegerType("nibble", _range()), "nibble")
		_declare(VHDLVersion.VHDL2019, fileType)
		fileOpen = fileType.ImplicitOperations[2]

		self.assertIsInstance(fileOpen, PredefinedFunction)
		self.assertIs(fileType, fileOpen.Parent)
		self.assertFalse(fileOpen.IsPure)
		self.assertEqual("file_open_status", fileOpen.ReturnType.Name.Identifier)
		self.assertIsInstance(fileOpen.ParameterItems[0], ParameterFileInterfaceItem)
		self.assertEqual("read_mode", fileOpen.ParameterItems[2].DefaultExpression.Name.Identifier)

	def test_FileSeek_VHDL2019(self) -> None:
		"""``FILE_SEEK (file F: FT; Offset: INTEGER; Origin: FILE_ORIGIN_KIND := FILE_ORIGIN_BEGIN)``."""
		fileType = _file("ft", IntegerType("nibble", _range()), "nibble")
		_declare(VHDLVersion.VHDL2019, fileType)
		fileSeek = fileType.ImplicitOperations[4]
		offset =   fileSeek.ParameterItems[1]
		origin =   fileSeek.ParameterItems[2]

		self.assertIsInstance(fileSeek, PredefinedProcedure)
		self.assertEqual("file_seek", fileSeek.Identifier)
		self.assertIsInstance(offset, ParameterConstantInterfaceItem)
		self.assertTupleEqual(("Offset",), offset.Identifiers)
		self.assertIs(Mode.In, offset.Mode)
		self.assertIsNone(offset.DefaultExpression)
		self.assertIsInstance(origin, ParameterConstantInterfaceItem)
		self.assertTupleEqual(("Origin",), origin.Identifiers)
		self.assertIs(Mode.In, origin.Mode)
		self.assertIsInstance(origin.DefaultExpression, SimpleObjectOrFunctionCallSymbol)
		self.assertEqual("file_origin_begin", origin.DefaultExpression.Name.Identifier)

	def test_AccessType_VHDL2019(self) -> None:
		"""An access type declares ``DEALLOCATE`` in VHDL-2019 too (IEEE Std 1076-2019, 5.4.3)."""
		accessType = AccessType("ptr", _subtypeSymbol("natural"))
		_declare(VHDLVersion.VHDL2019, accessType)

		self.assertListEqual(
			[("=", ("ptr", "ptr"), "boolean"), ("/=", ("ptr", "ptr"), "boolean"), ("deallocate", ("ptr",), None)],
			_signatures(accessType)
		)


class StringRepresentations(Testcase):
	"""
	``TO_STRING`` of composite types by VHDL version: one-dimensional arrays of character literals (IEEE Std 1076-2008,
	5.3.2.4), representable arrays and records (IEEE Std 1076-2019, 5.3.2.4, 5.3.3.3).
	"""

	def test_Document_VHDL2008(self) -> None:
		"""A record type in a VHDL-2008 document declares no ``TO_STRING``."""
		recordType = RecordType("rec", [_element("a", IntegerType("nibble", _range()))])
		_declare(VHDLVersion.VHDL2008, recordType)

		self.assertListEqual(
			[("=", ("rec", "rec"), "boolean"), ("/=", ("rec", "rec"), "boolean")],
			_signatures(recordType)
		)

	def test_ArrayType_Character_VHDL2019(self) -> None:
		"""An array of ``character`` declares ``TO_STRING``, like ``string``."""
		arrayType = _array("str", Standard().Types["character"], "character")
		_declare(VHDLVersion.VHDL2019, arrayType)

		self.assertEqual(("to_string", ("str",), "string"), _signatures(arrayType)[-1])

	def test_ArrayType_Integer_VHDL2019(self) -> None:
		"""An array of an integer type declares ``TO_STRING``, like ``integer_vector``."""
		arrayType = _array("v", IntegerType("nibble", _range()), "nibble")
		_declare(VHDLVersion.VHDL2019, arrayType)

		self.assertListEqual(
			[
				("=",  ("v", "v"), "boolean"),
				("/=", ("v", "v"), "boolean"),
				*_orderingSignatures("v"),
				*_concatenationSignatures("v", "nibble"),
				("minimum",   ("v",), "nibble"),
				("maximum",   ("v",), "nibble"),
				("to_string", ("v",), "string")
			],
			_signatures(arrayType)
		)

	def test_ArrayType_MultiDimensional_VHDL2019(self) -> None:
		"""A two-dimensional array of ``bit``: the equality operators and ``TO_STRING``."""
		arrayType = _array("m", Bit(), "bit", dimensions=2)
		_declare(VHDLVersion.VHDL2019, arrayType)

		self.assertListEqual(
			[("=", ("m", "m"), "boolean"), ("/=", ("m", "m"), "boolean"), ("to_string", ("m",), "string")],
			_signatures(arrayType)
		)

	def test_ArrayType_Record_VHDL2019(self) -> None:
		"""An array of a representable record type declares ``TO_STRING``."""
		recordType = RecordType("rec", [_element("a", IntegerType("nibble", _range()))])
		arrayType =  _array("v", recordType, "rec")
		_declare(VHDLVersion.VHDL2019, recordType, arrayType)

		self.assertEqual(("to_string", ("v",), "string"), _signatures(arrayType)[-1])

	def test_ArrayType_Access_VHDL2019(self) -> None:
		"""An array of an access type has no string representation."""
		arrayType = _array("v", AccessType("ptr", _subtypeSymbol("natural")), "ptr")
		_declare(VHDLVersion.VHDL2019, arrayType)

		self.assertNotIn("to_string", [operation.Identifier for operation in arrayType.ImplicitOperations])

	def test_ArrayType_Unresolved_VHDL2019(self) -> None:
		"""An unresolved element type mark: no ``TO_STRING``."""
		arrayType = _array("v", None)
		_declare(VHDLVersion.VHDL2019, arrayType)

		self.assertListEqual(
			[("=", ("v", "v"), "boolean"), ("/=", ("v", "v"), "boolean"), ("&", ("v", "v"), "v")],
			_signatures(arrayType)
		)

	def test_RecordType_VHDL2019(self) -> None:
		"""A record of an integer type and an array of ``character``: the equality operators and ``TO_STRING``."""
		recordType = RecordType("rec", [
			_element("a", IntegerType("nibble", _range())),
			_element("b", _array("str", Standard().Types["character"], "character"))
		])
		_declare(VHDLVersion.VHDL2019, recordType)

		self.assertListEqual(
			[("=", ("rec", "rec"), "boolean"), ("/=", ("rec", "rec"), "boolean"), ("to_string", ("rec",), "string")],
			_signatures(recordType)
		)

	def test_RecordType_Access_VHDL2019(self) -> None:
		"""A record with an element of an access type has no string representation."""
		recordType = RecordType("rec", [
			_element("a", IntegerType("nibble", _range())),
			_element("p", AccessType("ptr", _subtypeSymbol("natural")))
		])
		_declare(VHDLVersion.VHDL2019, recordType)

		self.assertListEqual(
			[("=", ("rec", "rec"), "boolean"), ("/=", ("rec", "rec"), "boolean")],
			_signatures(recordType)
		)


class CloselyRelatedTypes(Testcase):
	"""Closely related types, between which a type conversion converts (IEEE Std 1076-2008, 9.3.6)."""

	def setUp(self) -> None:
		self._nibble =   IntegerType("nibble", _range())
		self._byte =     IntegerType("byte", _range(0, 255))
		self._fraction = RealType("fraction", _range(0, 1))
		self._gain =     RealType("gain", _range(0, 10))
		self._state =    EnumeratedType("state", [EnumerationLiteral("idle"), EnumerationLiteral("run")])
		self._distance = PhysicalType("distance", _range(0, 1000), PhysicalUnit("mm"), [])

	def test_Itself(self) -> None:
		"""A type is closely related to itself, also an enumerated, physical, access, file or protected type."""
		accessType =    AccessType("ptr", _subtypeSymbol("natural"))
		fileType =      FileType("ft", _subtypeSymbol("natural"))
		protectedType = ProtectedType("pt")

		self.assertTrue(self._state.IsCloselyRelatedTo(self._state, VHDLVersion.VHDL2008))
		self.assertTrue(self._distance.IsCloselyRelatedTo(self._distance, VHDLVersion.VHDL2008))
		self.assertTrue(accessType.IsCloselyRelatedTo(accessType, VHDLVersion.VHDL2008))
		self.assertTrue(fileType.IsCloselyRelatedTo(fileType, VHDLVersion.VHDL2008))
		self.assertTrue(protectedType.IsCloselyRelatedTo(protectedType, VHDLVersion.VHDL2008))

	def test_AbstractNumeric(self) -> None:
		"""Any two integer or floating-point types are closely related, in both directions."""
		self.assertTrue(self._nibble.IsCloselyRelatedTo(self._nibble, VHDLVersion.VHDL2008))
		self.assertTrue(self._nibble.IsCloselyRelatedTo(self._byte, VHDLVersion.VHDL2008))
		self.assertTrue(self._nibble.IsCloselyRelatedTo(self._fraction, VHDLVersion.VHDL2008))
		self.assertTrue(self._fraction.IsCloselyRelatedTo(self._nibble, VHDLVersion.VHDL2008))
		self.assertTrue(self._fraction.IsCloselyRelatedTo(self._gain, VHDLVersion.VHDL2008))

	def test_AbstractNumeric_Universal(self) -> None:
		"""The universal types are abstract numeric types too."""
		anonymousTypes =   Standard().AnonymousTypes
		universalInteger = anonymousTypes["universal_integer"]
		universalReal =    anonymousTypes["universal_real"]

		self.assertTrue(universalInteger.IsCloselyRelatedTo(universalReal, VHDLVersion.VHDL2008))
		self.assertTrue(universalReal.IsCloselyRelatedTo(self._nibble, VHDLVersion.VHDL2008))
		self.assertTrue(self._fraction.IsCloselyRelatedTo(universalInteger, VHDLVersion.VHDL2008))

	def test_OtherTypeClasses(self) -> None:
		"""A physical or enumerated type is closely related to no other type, not to an integer type either."""
		otherDistance = PhysicalType("length", _range(0, 1000), PhysicalUnit("um"), [])
		otherState =    EnumeratedType("mode", [EnumerationLiteral("idle"), EnumerationLiteral("run")])

		self.assertFalse(self._distance.IsCloselyRelatedTo(otherDistance, VHDLVersion.VHDL2008))
		self.assertFalse(self._distance.IsCloselyRelatedTo(self._nibble, VHDLVersion.VHDL2008))
		self.assertFalse(self._nibble.IsCloselyRelatedTo(self._distance, VHDLVersion.VHDL2008))
		self.assertFalse(self._state.IsCloselyRelatedTo(otherState, VHDLVersion.VHDL2008))
		self.assertFalse(self._fraction.IsCloselyRelatedTo(self._state, VHDLVersion.VHDL2008))

	def test_Subtype(self) -> None:
		"""A subtype stands for its base type; a subtype, whose type mark isn't resolved, relates to no type."""
		resolved =           Subtype("small", _subtypeSymbol("nibble"))
		resolved._baseType = self._nibble
		unresolved =         Subtype("s", _subtypeSymbol("unknown"))

		self.assertTrue(self._fraction.IsCloselyRelatedTo(resolved, VHDLVersion.VHDL2008))
		self.assertFalse(self._distance.IsCloselyRelatedTo(resolved, VHDLVersion.VHDL2008))
		self.assertFalse(self._nibble.IsCloselyRelatedTo(unresolved, VHDLVersion.VHDL2008))

	def test_ArrayType(self) -> None:
		"""Two array types of the same dimensionality with closely related element types are closely related."""
		nibbles =   _array("nibbles", self._nibble, "nibble")
		fractions = _array("fractions", self._fraction, "fraction")
		matrix =    _array("matrix", self._fraction, "fraction", dimensions=2)
		states =    _array("states", self._state, "state")

		self.assertTrue(nibbles.IsCloselyRelatedTo(nibbles, VHDLVersion.VHDL2008))
		self.assertTrue(nibbles.IsCloselyRelatedTo(fractions, VHDLVersion.VHDL2008))
		self.assertTrue(fractions.IsCloselyRelatedTo(nibbles, VHDLVersion.VHDL2008))
		self.assertFalse(nibbles.IsCloselyRelatedTo(matrix, VHDLVersion.VHDL2008))
		self.assertFalse(nibbles.IsCloselyRelatedTo(states, VHDLVersion.VHDL2008))
		self.assertFalse(nibbles.IsCloselyRelatedTo(self._nibble, VHDLVersion.VHDL2008))

	def test_ArrayType_Nested(self) -> None:
		"""Arrays of arrays are closely related, if the innermost element types are."""
		rows =         _array("rows", _array("nibbles", self._nibble, "nibble"), "nibbles")
		fractionRows = _array("fraction_rows", _array("fractions", self._fraction, "fraction"), "fractions")

		self.assertTrue(rows.IsCloselyRelatedTo(fractionRows, VHDLVersion.VHDL2008))

	def test_ArrayType_Unresolved(self) -> None:
		"""An element type mark, which isn't resolved, relates to no type; the array type itself stays related."""
		unresolved = _array("v", None)
		nibbles =    _array("nibbles", self._nibble, "nibble")
		subtype =    _array("w", Subtype("s", _subtypeSymbol("unknown")), "s")

		self.assertTrue(unresolved.IsCloselyRelatedTo(unresolved, VHDLVersion.VHDL2008))
		self.assertFalse(unresolved.IsCloselyRelatedTo(nibbles, VHDLVersion.VHDL2008))
		self.assertFalse(nibbles.IsCloselyRelatedTo(unresolved, VHDLVersion.VHDL2008))
		self.assertFalse(nibbles.IsCloselyRelatedTo(subtype, VHDLVersion.VHDL2008))

	def test_RecordType_VHDL2008(self) -> None:
		"""Up to VHDL-2008, a record type is closely related only to itself."""
		record =      RecordType("rec", [_element("a", self._nibble)])
		otherRecord = RecordType("other", [_element("a", self._nibble)])

		self.assertTrue(record.IsCloselyRelatedTo(record, VHDLVersion.VHDL2008))
		self.assertFalse(record.IsCloselyRelatedTo(otherRecord, VHDLVersion.VHDL2008))

	def test_RecordType_VHDL2019(self) -> None:
		"""Since VHDL-2019, the elements match by identifier, in any order, and have closely related types."""
		record =      RecordType("rec", [_element("a", self._nibble), _element("b", self._fraction)])
		otherRecord = RecordType("other", [_element("b", self._byte), _element("a", self._gain)])

		self.assertTrue(record.IsCloselyRelatedTo(otherRecord, VHDLVersion.VHDL2019))
		self.assertTrue(otherRecord.IsCloselyRelatedTo(record, VHDLVersion.VHDL2019))

	def test_RecordType_VHDL2019_NotMatching(self) -> None:
		"""A missing or additional element, an element type not closely related or not resolved: not closely related."""
		record =     RecordType("rec", [_element("a", self._nibble), _element("b", self._fraction)])
		missing =    RecordType("missing", [_element("a", self._nibble)])
		additional = RecordType("additional", [_element(identifier, self._nibble) for identifier in ("a", "b", "c")])
		state =      RecordType("state", [_element("a", self._nibble), _element("b", self._state)])
		unresolved = RecordType("unresolved", [
			_element("a", self._nibble),
			RecordTypeElement(("b", ), _subtypeSymbol("unknown"))
		])

		self.assertFalse(record.IsCloselyRelatedTo(missing, VHDLVersion.VHDL2019))
		self.assertFalse(record.IsCloselyRelatedTo(additional, VHDLVersion.VHDL2019))
		self.assertFalse(record.IsCloselyRelatedTo(state, VHDLVersion.VHDL2019))
		self.assertFalse(record.IsCloselyRelatedTo(unresolved, VHDLVersion.VHDL2019))
		self.assertFalse(unresolved.IsCloselyRelatedTo(record, VHDLVersion.VHDL2019))

	def test_Parameters(self) -> None:
		"""Both parameters are checked: ``None`` and a value of another type are rejected."""
		with self.assertRaises(ValueError) as context:
			self._nibble.IsCloselyRelatedTo(None, VHDLVersion.VHDL2008)

		self.assertEqual("Parameter 'otherType' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			self._nibble.IsCloselyRelatedTo(1, VHDLVersion.VHDL2008)

		self.assertEqual("Parameter 'otherType' is not of type 'BaseType'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			self._nibble.IsCloselyRelatedTo(self._byte, None)

		self.assertEqual("Parameter 'vhdlVersion' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			self._nibble.IsCloselyRelatedTo(self._byte, 2008)

		self.assertEqual("Parameter 'vhdlVersion' is not of type 'VHDLVersion'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
