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
"""Tests for pyVHDLModel.STD."""
from unittest.mock           import patch

from pyTooling.Platform      import CurrentPlatform
from pyTooling.Testing       import Testcase
from pyTooling.Warning       import WarningCollector

from pyVHDLModel             import Design, VHDLVersion
from pyVHDLModel.Base        import Direction, Mode, SimpleRange
from pyVHDLModel.Expression  import IntegerLiteral, FloatingPointLiteral, StringLiteral, ConcatenationExpression
from pyVHDLModel.Symbol      import ConstrainedScalarSubtypeSymbol, SimpleObjectOrFunctionCallSymbol
from pyVHDLModel.Object      import File, Constant, DeferredConstant
from pyVHDLModel.Interface   import ParameterConstantInterfaceItem, ParameterVariableInterfaceItem, \
                                    ParameterFileInterfaceItem, ParameterSimpleSignalInterfaceItem
from pyVHDLModel.Declaration import Alias, Attribute
from pyVHDLModel.Subprogram  import Procedure, Function, Operator, PredefinedFunction
from pyVHDLModel.Type        import EnumeratedType, IntegerType, RealType, PhysicalType, ArrayType, AccessType, \
                                    FileType, Subtype, RecordType, ScalarType
from pyVHDLModel.STD         import Standard, TextIO, Env, Env_Body, Boolean, Bit, Real, Time, BitVector, \
                                    UniversalTypeMixin, UniversalInteger, UniversalReal

from tests.unit              import _subtypeSymbol


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _signatures(fullType, first: int) -> list[tuple[str, tuple[str, ...], str]]:
	"""The implicit operations of a type from index ``first``, as (designator, parameter types, return type) tuples."""
	return [
		(
			operation.Identifier,
			tuple(item.Subtype.Name.Identifier for item in operation.ParameterItems),
			operation.ReturnType.Name.Identifier
		)
		for operation in fullType.ImplicitOperations[first:]
	]


class Standards(Testcase):
	"""Package ``std.standard`` (IEEE Std 1076-2008, 16.3)."""

	def test_Declarations(self) -> None:
		"""The declarations in the order of the standard, each with the package as parent."""
		standard = Standard()

		self.assertListEqual(
			[
				"boolean", "bit", "character", "severity_level", "integer", "real", "time", "delay_length", "now", "natural",
				"positive", "string", "boolean_vector", "bit_vector", "to_bstring", "to_binary_string", "to_octal_string",
				"to_hex_string", "integer_vector", "real_vector", "time_vector", "file_open_kind", "file_open_status", "foreign"
			],
			[declaration.Identifier for declaration in standard.DeclaredItems]
		)
		for declaration in standard.DeclaredItems:
			self.assertIs(standard, declaration.Parent)

	def test_Ranges(self) -> None:
		"""The implementation-defined ranges are GHDL's; the subtypes' ranges follow from them."""
		standard = Standard()
		for identifier, left, right in (
			("integer", -2**31, 2**31 - 1),
			("real",    -1.7976931348623157e308, 1.7976931348623157e308)
		):
			rng = standard.Types[identifier].Range
			self.assertEqual(left, rng.LeftBound.Value)
			self.assertEqual(right, rng.RightBound.Value)
			self.assertIs(Direction.To, rng.Direction)

		for identifier, left in (
			("natural",  0),
			("positive", 1)
		):
			subtype = standard.Subtypes[identifier]
			self.assertIs(standard.Types["integer"], subtype.BaseType)
			self.assertIsInstance(subtype.Type, ConstrainedScalarSubtypeSymbol)
			self.assertEqual("integer", subtype.Type.Name.Identifier)
			self.assertEqual(left, subtype.Range.LeftBound.Value)
			self.assertEqual(2**31 - 1, subtype.Range.RightBound.Value)

	def test_Ranges_VHDL2019(self) -> None:
		"""VHDL-2019: ``integer`` has 64 bits (IEEE Std 1076-2019, 5.2.3.2); ``natural`` and ``positive`` follow."""
		standard = Standard(VHDLVersion.VHDL2019)
		integer =  standard.Types["integer"]

		self.assertEqual(-2**63, integer.Range.LeftBound.Value)
		self.assertEqual(2**63 - 1, integer.Range.RightBound.Value)
		self.assertIs(Direction.To, integer.Range.Direction)
		for identifier, left in (
			("natural",  0),
			("positive", 1)
		):
			subtype = standard.Subtypes[identifier]
			self.assertIs(integer, subtype.BaseType)
			self.assertEqual(left, subtype.Range.LeftBound.Value)
			self.assertEqual(2**63 - 1, subtype.Range.RightBound.Value)
			self.assertIs(Direction.To, subtype.Range.Direction)

	def test_DelayLength(self) -> None:
		"""``subtype DELAY_LENGTH is TIME range 0 fs to TIME'HIGH;``"""
		delayLength = Standard().Subtypes["delay_length"]

		self.assertEqual("time", delayLength.BaseType.Identifier)
		self.assertIsInstance(delayLength.Type, ConstrainedScalarSubtypeSymbol)
		self.assertEqual("time", delayLength.Type.Name.Identifier)
		self.assertEqual(0, delayLength.Range.LeftBound.Value)
		self.assertEqual(2**63 - 1, delayLength.Range.RightBound.Value)

	def test_Now(self) -> None:
		"""``impure function NOW return DELAY_LENGTH;``"""
		now = Standard().Functions["now"][0]

		self.assertIsInstance(now, Function)
		self.assertFalse(now.IsPure)
		self.assertEqual("delay_length", now.ReturnType.Name.Identifier)
		self.assertListEqual([], now.ParameterItems)

	def test_Vectors(self) -> None:
		"""``STRING`` is indexed by ``POSITIVE``, the vectors by ``NATURAL``."""
		standard = Standard()
		for identifier, index, element in (
			("string",         "positive", "character"),
			("boolean_vector", "natural",  "boolean"),
			("bit_vector",     "natural",  "bit"),
			("integer_vector", "natural",  "integer"),
			("real_vector",    "natural",  "real"),
			("time_vector",    "natural",  "time")
		):
			arrayType = standard.Types[identifier]
			self.assertIsInstance(arrayType, ArrayType)
			self.assertEqual(index, arrayType.Dimensions[0].Name.Identifier)
			self.assertEqual(element, arrayType.ElementType.Name.Identifier)

	def test_Enumerations(self) -> None:
		standard = Standard()
		for identifier, literals in (
			("severity_level",   ["note", "warning", "error", "failure"]),
			("file_open_kind",   ["read_mode", "write_mode", "append_mode"]),
			("file_open_status", ["open_ok", "status_error", "name_error", "mode_error"])
		):
			enumeration = standard.Types[identifier]
			self.assertIsInstance(enumeration, EnumeratedType)
			self.assertListEqual(literals, [literal.NormalizedDesignator for literal in enumeration.Literals])

	def test_Declarations_VHDL2019(self) -> None:
		"""VHDL-2019 adds ``direction`` before ``boolean``, ``file_open_state`` and ``file_origin_kind``."""
		standard = Standard(VHDLVersion.VHDL2019)

		self.assertListEqual(
			[
				"direction", "boolean", "bit", "character", "severity_level", "integer", "real", "time", "delay_length",
				"now", "natural", "positive", "string", "boolean_vector", "bit_vector", "to_bstring", "to_binary_string",
				"to_octal_string", "to_hex_string", "integer_vector", "real_vector", "time_vector", "file_open_kind",
				"file_open_status", "file_open_state", "file_origin_kind", "foreign"
			],
			[declaration.Identifier for declaration in standard.DeclaredItems]
		)
		for declaration in standard.DeclaredItems:
			self.assertIs(standard, declaration.Parent)

	def test_Enumerations_VHDL2019(self) -> None:
		"""The new enumerations of VHDL-2019 and the literal ``read_write_mode`` of ``file_open_kind``."""
		standard = Standard(VHDLVersion.VHDL2019)
		for identifier, literals in (
			("direction",        ["ascending", "descending"]),
			("file_open_kind",   ["read_mode", "write_mode", "append_mode", "read_write_mode"]),
			("file_open_state",  ["state_open", "state_closed"]),
			("file_origin_kind", ["file_origin_begin", "file_origin_current", "file_origin_end"])
		):
			enumeration = standard.Types[identifier]
			self.assertIsInstance(enumeration, EnumeratedType)
			self.assertListEqual(literals, [literal.NormalizedDesignator for literal in enumeration.Literals])

	def test_FileOpenKind(self) -> None:
		"""``'POS`` of the literals of ``file_open_kind``: ``read_mode`` 0, ``write_mode`` 1, ``append_mode`` 2."""
		literals = Standard().Types["file_open_kind"].Literals

		self.assertEqual(3, len(literals))
		for position, designator in enumerate(("read_mode", "write_mode", "append_mode")):
			self.assertEqual(designator, literals[position].NormalizedDesignator)

	def test_FileOpenKind_VHDL2019(self) -> None:
		"""VHDL-2019 appends ``read_write_mode`` (IEEE Std 1076-2019, 16.3); the positions of the others are kept."""
		literals = Standard(VHDLVersion.VHDL2019).Types["file_open_kind"].Literals

		self.assertEqual(4, len(literals))
		for position, designator in enumerate(("read_mode", "write_mode", "append_mode", "read_write_mode")):
			self.assertEqual(designator, literals[position].NormalizedDesignator)

	def test_Direction_VHDL2019(self) -> None:
		"""The type is named ``direction`` as in the IEEE package source, not ``range_direction`` as in the LRM."""
		types = Standard(VHDLVersion.VHDL2019).Types

		self.assertIsInstance(types["direction"], EnumeratedType)
		self.assertNotIn("range_direction", types)
		self.assertNotIn("direction", Standard().Types)

	def test_Foreign(self) -> None:
		"""``attribute FOREIGN : STRING;``"""
		foreign = Standard().DeclaredItems[-1]

		self.assertIsInstance(foreign, Attribute)
		self.assertEqual("string", foreign.Subtype.Name.Identifier)

	def test_TypeClasses(self) -> None:
		"""Package ``std.standard`` declares ``real``, ``time`` and ``bit_vector`` by these classes."""
		standard = Standard()

		self.assertIsInstance(standard.Types["real"], Real)
		self.assertIsInstance(standard.Types["time"], Time)
		self.assertIsInstance(standard.Types["bit_vector"], BitVector)
		self.assertIs(standard.Types["time"], standard.Subtypes["delay_length"].BaseType)

	def test_Aliases(self) -> None:
		"""``alias TO_BSTRING is TO_STRING [BIT_VECTOR return STRING];``: 4 aliases of functions, each with a signature."""
		aliases = [declaration for declaration in Standard().DeclaredItems if isinstance(declaration, Alias)]

		self.assertListEqual(
			["to_bstring", "to_binary_string", "to_octal_string", "to_hex_string"],
			[alias.Identifier for alias in aliases]
		)
		self.assertListEqual(
			["to_string", "to_string", "to_ostring", "to_hstring"],
			[alias.Name.Name.Identifier for alias in aliases]
		)
		for alias in aliases:
			self.assertEqual("[bit_vector return string]", str(alias.Signature))
			self.assertIsNone(alias.Subtype)
			self.assertIs(alias, alias.Signature.Parent)
			self.assertTrue(alias.IsOverloadable)

	def test_AnalyzeAliases(self) -> None:
		"""The analysis resolves the name of each alias to the implicit operation of ``bit_vector``."""
		design = Design("design")
		design.LoadStdLibrary()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		standard =  design.Libraries["std"].Packages["standard"]
		bitVector = standard.Types["bit_vector"]
		aliases =   [declaration for declaration in standard.DeclaredItems if isinstance(declaration, Alias)]
		self.assertEqual(4, len(aliases))
		for alias in aliases:
			self.assertIn(alias.Name.Reference, bitVector.ImplicitOperations)
			self.assertEqual(alias.Name.Name.Identifier, alias.Name.Reference.NormalizedDesignator)
			self.assertTrue(alias.Name.Reference.Signature.HasSameTypeProfile(alias.Signature))


	def test_ToString(self) -> None:
		"""VHDL-2008: of the array types, only ``bit_vector`` declares ``TO_STRING`` (5.3.2.4)."""
		design = Design("design")
		design.LoadStdLibrary()
		design.Analyze()

		types = design.Libraries["std"].Packages["standard"].Types
		self.assertIn("to_string", [operation.Identifier for operation in types["bit_vector"].ImplicitOperations])
		for identifier in ("string", "boolean_vector", "integer_vector", "real_vector", "time_vector"):
			self.assertNotIn("to_string", [operation.Identifier for operation in types[identifier].ImplicitOperations])

	def test_ToString_VHDL2019(self) -> None:
		"""VHDL-2019: every array type declares ``TO_STRING`` last (IEEE Std 1076-2019, 5.3.2.4, 16.3)."""
		design = Design("design")
		design.LoadStdLibrary(VHDLVersion.VHDL2019)
		design.Analyze()

		types = design.Libraries["std"].Packages["standard"].Types
		for identifier in ("string", "boolean_vector", "integer_vector", "real_vector", "time_vector"):
			self.assertListEqual([("to_string", (identifier, ), "string")], _signatures(types[identifier], -1))

		self.assertListEqual(
			["to_string", "to_ostring", "to_hstring"],
			[operation.Identifier for operation in types["bit_vector"].ImplicitOperations[-3:]]
		)


class UniversalTypes(Testcase):
	"""The anonymous types *universal_integer* and *universal_real* of ``std.standard`` (IEEE Std 1076-2008, 16.3)."""

	def test_AnonymousTypes(self) -> None:
		"""Both are held by the package as its children, but neither is a declared item nor a type of the package."""
		standard =         Standard()
		universalInteger = standard.AnonymousTypes["universal_integer"]
		universalReal =    standard.AnonymousTypes["universal_real"]

		self.assertListEqual(["universal_integer", "universal_real"], list(standard.AnonymousTypes))
		self.assertIsInstance(universalInteger, UniversalInteger)
		self.assertIsInstance(universalInteger, IntegerType)
		self.assertIsInstance(universalReal, UniversalReal)
		self.assertIsInstance(universalReal, RealType)
		for anonymousType in standard.AnonymousTypes.values():
			self.assertIsInstance(anonymousType, UniversalTypeMixin)
			self.assertIs(standard, anonymousType.Parent)
			self.assertNotIn(anonymousType, standard.DeclaredItems)
			self.assertNotIn(anonymousType.NormalizedIdentifier, standard.Types)

	def test_Ranges(self) -> None:
		"""*universal_integer* has 64 bits, *universal_real* is an IEEE 754 double."""
		anonymousTypes = Standard().AnonymousTypes
		for identifier, left, right in (
			("universal_integer", -2**63,                  2**63 - 1),
			("universal_real",    -1.7976931348623157e308, 1.7976931348623157e308)
		):
			rng = anonymousTypes[identifier].Range
			self.assertEqual(left, rng.LeftBound.Value)
			self.assertEqual(right, rng.RightBound.Value)
			self.assertIs(Direction.To, rng.Direction)

	def test_UniversalInteger(self) -> None:
		"""The operations of an integer type, ``"**"`` with an ``INTEGER`` exponent."""
		universalInteger = Standard().AnonymousTypes["universal_integer"]
		name =             "universal_integer"

		self.assertListEqual(
			[
				("=",         (name, name),      "boolean"),
				("/=",        (name, name),      "boolean"),
				("<",         (name, name),      "boolean"),
				("<=",        (name, name),      "boolean"),
				(">",         (name, name),      "boolean"),
				(">=",        (name, name),      "boolean"),
				("minimum",   (name, name),      name),
				("maximum",   (name, name),      name),
				("to_string", (name, ),          "string"),
				("+",         (name, name),      name),
				("-",         (name, name),      name),
				("*",         (name, name),      name),
				("/",         (name, name),      name),
				("mod",       (name, name),      name),
				("rem",       (name, name),      name),
				("+",         (name, ),          name),
				("-",         (name, ),          name),
				("abs",       (name, ),          name),
				("**",        (name, "integer"), name)
			],
			_signatures(universalInteger, 0)
		)

	def test_UniversalReal(self) -> None:
		"""After the operations of a floating-point type: ``"*"`` and ``"/"`` with a *universal_integer* operand."""
		universalReal = Standard().AnonymousTypes["universal_real"]

		self.assertEqual(20, len(universalReal.ImplicitOperations))
		self.assertListEqual(
			[
				("**", ("universal_real",    "integer"),           "universal_real"),
				("*",  ("universal_real",    "universal_integer"), "universal_real"),
				("*",  ("universal_integer", "universal_real"),    "universal_real"),
				("/",  ("universal_real",    "universal_integer"), "universal_real")
			],
			_signatures(universalReal, -4)
		)
		for operator in universalReal.ImplicitOperations[-3:]:
			self.assertIsInstance(operator, Operator)
			self.assertIs(universalReal, operator.Parent)
			self.assertIs(universalReal, operator.ReturnType.Reference)

	def test_IterateDeclarations(self) -> None:
		"""A use clause imports the declared items, then the operations of the anonymous types."""
		standard =       Standard()
		anonymousTypes = standard.AnonymousTypes

		self.assertListEqual(
			[
				*standard.DeclaredItems,
				*anonymousTypes["universal_integer"].ImplicitOperations,
				*anonymousTypes["universal_real"].ImplicitOperations
			],
			list(standard.IterateDeclarations())
		)

	def test_AnalyzeTypeMarks(self) -> None:
		"""The analysis resolves the type marks naming *universal_integer*, ``BOOLEAN``, ``INTEGER`` and ``STRING``."""
		design = Design("design")
		design.LoadStdLibrary()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		standard =         design.Libraries["std"].Packages["standard"]
		universalInteger = standard.AnonymousTypes["universal_integer"]
		universalReal =    standard.AnonymousTypes["universal_real"]
		for operator in universalReal.ImplicitOperations[-3:]:
			self.assertIn(universalInteger, [item.Subtype.Reference for item in operator.ParameterItems])

		for anonymousType in standard.AnonymousTypes.values():
			for operation in anonymousType.ImplicitOperations:
				for item in operation.ParameterItems:
					self.assertIsNotNone(item.Subtype.Reference, str(operation))

				self.assertIsNotNone(operation.ReturnType.Reference, str(operation))

		division = standard.Types["time"].ImplicitOperations[-2]
		self.assertIs(universalInteger, division.ReturnType.Reference)

	def test_UniversalTypeMixin(self) -> None:
		"""The declared numeric types of ``std.standard`` aren't universal types."""
		types = Standard().Types

		self.assertNotIsInstance(types["integer"], UniversalTypeMixin)
		self.assertNotIsInstance(types["real"], UniversalTypeMixin)

	def test_UniversalInteger_ImplicitConversion(self) -> None:
		"""*universal_integer* converts to every integer type and subtype, except itself (5.2.3.1, 9.3.6)."""
		standard =         Standard()
		universalInteger = standard.AnonymousTypes["universal_integer"]
		nibble =           IntegerType("nibble", SimpleRange(IntegerLiteral(0), IntegerLiteral(15), Direction.To))

		self.assertTrue(universalInteger.IsImplicitlyConvertibleTo(standard.Types["integer"]))
		self.assertTrue(universalInteger.IsImplicitlyConvertibleTo(standard.Subtypes["natural"]))
		self.assertTrue(universalInteger.IsImplicitlyConvertibleTo(nibble))
		self.assertFalse(universalInteger.IsImplicitlyConvertibleTo(universalInteger))
		self.assertFalse(universalInteger.IsImplicitlyConvertibleTo(Standard().AnonymousTypes["universal_integer"]))

	def test_UniversalInteger_ImplicitConversion_OtherTypeClass(self) -> None:
		"""*universal_integer* converts neither to a floating-point type nor to a physical or enumerated type."""
		standard =         Standard()
		universalInteger = standard.AnonymousTypes["universal_integer"]

		self.assertFalse(universalInteger.IsImplicitlyConvertibleTo(standard.AnonymousTypes["universal_real"]))
		self.assertFalse(universalInteger.IsImplicitlyConvertibleTo(standard.Types["real"]))
		self.assertFalse(universalInteger.IsImplicitlyConvertibleTo(standard.Types["time"]))
		self.assertFalse(universalInteger.IsImplicitlyConvertibleTo(standard.Types["bit"]))
		self.assertFalse(universalInteger.IsImplicitlyConvertibleTo(standard.Types["integer_vector"]))

	def test_UniversalReal_ImplicitConversion(self) -> None:
		"""*universal_real* converts to every floating-point type, except itself (5.2.5.1, 9.3.6)."""
		standard =      Standard()
		universalReal = standard.AnonymousTypes["universal_real"]
		rng =           SimpleRange(FloatingPointLiteral(0.0), FloatingPointLiteral(1.0), Direction.To)
		fraction =      RealType("fraction", rng)

		self.assertTrue(universalReal.IsImplicitlyConvertibleTo(standard.Types["real"]))
		self.assertTrue(universalReal.IsImplicitlyConvertibleTo(fraction))
		self.assertFalse(universalReal.IsImplicitlyConvertibleTo(universalReal))
		self.assertFalse(universalReal.IsImplicitlyConvertibleTo(Standard().AnonymousTypes["universal_real"]))

	def test_UniversalReal_ImplicitConversion_OtherTypeClass(self) -> None:
		"""*universal_real* converts neither to an integer type nor to a physical type."""
		standard =      Standard()
		universalReal = standard.AnonymousTypes["universal_real"]

		self.assertFalse(universalReal.IsImplicitlyConvertibleTo(standard.AnonymousTypes["universal_integer"]))
		self.assertFalse(universalReal.IsImplicitlyConvertibleTo(standard.Types["integer"]))
		self.assertFalse(universalReal.IsImplicitlyConvertibleTo(standard.Subtypes["natural"]))
		self.assertFalse(universalReal.IsImplicitlyConvertibleTo(standard.Types["time"]))

	def test_ImplicitConversion_UnresolvedSubtype(self) -> None:
		"""A subtype, whose type mark isn't resolved, has no base type: no conversion."""
		subtype = Subtype("s", _subtypeSymbol("unknown"))

		for anonymousType in Standard().AnonymousTypes.values():
			self.assertFalse(anonymousType.IsImplicitlyConvertibleTo(subtype))

	def test_ImplicitConversion_Parameters(self) -> None:
		"""The target type is checked: ``None`` and a value, which isn't a type, are rejected."""
		for anonymousType in Standard().AnonymousTypes.values():
			with self.assertRaises(ValueError) as context:
				anonymousType.IsImplicitlyConvertibleTo(None)

			self.assertEqual("Parameter 'targetType' is None.", str(context.exception))

			with self.assertRaises(TypeError) as context:
				anonymousType.IsImplicitlyConvertibleTo(1)

			self.assertEqual("Parameter 'targetType' is not of type 'BaseType'.", str(context.exception))
			self.assertListEqual(["Got type 'int'."], context.exception.__notes__)


class RangeRecords(Testcase):
	"""The range records of the scalar types of ``std.standard`` (IEEE Std 1076-2019, 5.3.3.2, 16.3)."""

	def test_VHDL2008(self) -> None:
		"""VHDL-2008 has no range records."""
		standard = Standard()
		for fullType in standard.Types.values():
			if isinstance(fullType, ScalarType):
				self.assertIsNone(fullType.RangeRecord, fullType.Identifier)

		for anonymousType in standard.AnonymousTypes.values():
			self.assertIsNone(anonymousType.RangeRecord, anonymousType.Identifier)

	def test_VHDL2019(self) -> None:
		"""Each scalar type defines a record type ``<type>_range_record`` with ``Left``, ``Right`` and ``Direction``."""
		standard =    Standard(VHDLVersion.VHDL2019)
		scalarTypes = [fullType for fullType in standard.Types.values() if isinstance(fullType, ScalarType)]

		self.assertListEqual(
			[
				"direction", "boolean", "bit", "character", "severity_level", "integer", "real", "time", "file_open_kind",
				"file_open_status", "file_open_state", "file_origin_kind"
			],
			[scalarType.Identifier for scalarType in scalarTypes]
		)
		for scalarType in scalarTypes:
			rangeRecord = scalarType.RangeRecord

			self.assertIsInstance(rangeRecord, RecordType)
			self.assertEqual(f"{scalarType.Identifier}_range_record", rangeRecord.Identifier)
			self.assertIs(scalarType, rangeRecord.Parent)
			self.assertIs(rangeRecord, scalarType.RangeRecord)
			self.assertNotIn(rangeRecord, standard.DeclaredItems)
			self.assertNotIn(rangeRecord.NormalizedIdentifier, standard.Types)
			self.assertListEqual(
				[("Left", ), ("Right", ), ("Direction", )],
				[element.Identifiers for element in rangeRecord.Elements]
			)
			for element in rangeRecord.Elements:
				self.assertIs(rangeRecord, element.Parent)

			for element in rangeRecord.Elements[:2]:
				self.assertEqual(scalarType.Identifier, element.Subtype.Name.Identifier)
				self.assertIs(scalarType, element.Subtype.Reference)

			self.assertEqual("direction", rangeRecord.Elements[2].Subtype.Name.Identifier)

	def test_AnonymousTypes_VHDL2019(self) -> None:
		"""*universal_integer* and *universal_real* define their range records too."""
		standard = Standard(VHDLVersion.VHDL2019)
		for identifier, anonymousType in standard.AnonymousTypes.items():
			rangeRecord = anonymousType.RangeRecord

			self.assertEqual(f"{identifier}_range_record", rangeRecord.Identifier)
			self.assertIs(anonymousType, rangeRecord.Parent)
			self.assertIs(anonymousType, rangeRecord.Elements[0].Subtype.Reference)

	def test_Analyze_VHDL2019(self) -> None:
		"""The analysis resolves ``Direction`` to ``direction`` and the type marks of the records' operations."""
		design = Design("design")
		design.LoadStdLibrary(VHDLVersion.VHDL2019)
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		standard =       design.Libraries["std"].Packages["standard"]
		rangeDirection = standard.Types["direction"]
		scalarTypes =    [fullType for fullType in standard.Types.values() if isinstance(fullType, ScalarType)]
		for scalarType in (*scalarTypes, *standard.AnonymousTypes.values()):
			rangeRecord = scalarType.RangeRecord
			name =        rangeRecord.Identifier

			self.assertIs(rangeDirection, rangeRecord.Elements[2].Subtype.Reference)
			self.assertListEqual(
				[("=", (name, name), "boolean"), ("/=", (name, name), "boolean"), ("to_string", (name, ), "string")],
				_signatures(rangeRecord, 0)
			)
			for operation in rangeRecord.ImplicitOperations:
				for item in operation.ParameterItems:
					self.assertIs(rangeRecord, item.Subtype.Reference)

				self.assertIsNotNone(operation.ReturnType.Reference, str(operation))


class Booleans(Testcase):
	def test_LogicalOperators(self) -> None:
		"""After the operations of an enumerated type: the logical operators, ``rising_edge`` and ``falling_edge``."""
		boolean = Boolean()

		self.assertIsInstance(boolean, EnumeratedType)
		self.assertListEqual(
			[
				("and",          ("boolean", "boolean"), "boolean"),
				("or",           ("boolean", "boolean"), "boolean"),
				("nand",         ("boolean", "boolean"), "boolean"),
				("nor",          ("boolean", "boolean"), "boolean"),
				("xor",          ("boolean", "boolean"), "boolean"),
				("xnor",         ("boolean", "boolean"), "boolean"),
				("not",          ("boolean",),           "boolean"),
				("rising_edge",  ("boolean",),           "boolean"),
				("falling_edge", ("boolean",),           "boolean")
			],
			_signatures(boolean, 9)
		)


class Bits(Testcase):
	def test_Operators(self) -> None:
		"""
		After the operations of an enumerated type: the logical, condition and matching relational operators,
		``rising_edge`` and ``falling_edge``.
		"""
		bit = Bit()

		self.assertIsInstance(bit, EnumeratedType)
		self.assertListEqual(
			[
				("and",          ("bit", "bit"), "bit"),
				("or",           ("bit", "bit"), "bit"),
				("nand",         ("bit", "bit"), "bit"),
				("nor",          ("bit", "bit"), "bit"),
				("xor",          ("bit", "bit"), "bit"),
				("xnor",         ("bit", "bit"), "bit"),
				("not",          ("bit",),       "bit"),
				("??",           ("bit",),       "boolean"),
				("?=",           ("bit", "bit"), "bit"),
				("?/=",          ("bit", "bit"), "bit"),
				("?<",           ("bit", "bit"), "bit"),
				("?<=",          ("bit", "bit"), "bit"),
				("?>",           ("bit", "bit"), "bit"),
				("?>=",          ("bit", "bit"), "bit"),
				("rising_edge",  ("bit",),       "boolean"),
				("falling_edge", ("bit",),       "boolean")
			],
			_signatures(bit, 9)
		)

	def test_EdgeFunctions(self) -> None:
		"""``function RISING_EDGE (signal S : BIT) return BOOLEAN;`` - also ``FALLING_EDGE``, also of ``BOOLEAN``."""
		for enumeration in (Bit(), Boolean()):
			for function in enumeration.ImplicitOperations[-2:]:
				self.assertIs(enumeration, function.Parent)
				s, = function.ParameterItems
				self.assertIsInstance(s, ParameterSimpleSignalInterfaceItem)
				self.assertIs(Mode.In, s.Mode)
				self.assertIs(enumeration, s.Subtype.Reference)


class Reals(Testcase):
	def test_ToString(self) -> None:
		"""After the operations of a floating-point type: ``TO_STRING`` with ``DIGITS`` and with ``FORMAT``."""
		real = Real()

		self.assertIsInstance(real, RealType)
		self.assertListEqual(
			[
				("to_string", ("real", "natural"), "string"),
				("to_string", ("real", "string"),  "string")
			],
			_signatures(real, -2)
		)
		self.assertListEqual(
			[("value", "digits"), ("value", "format")],
			[
				tuple(item.NormalizedIdentifiers[0] for item in function.ParameterItems)
				for function in real.ImplicitOperations[-2:]
			]
		)
		for function in real.ImplicitOperations[-2:]:
			self.assertIsInstance(function, PredefinedFunction)
			self.assertIs(real, function.Parent)
			self.assertIs(real, function.ParameterItems[0].Subtype.Reference)


class Times(Testcase):
	def test_ToString(self) -> None:
		"""After the operations of a physical type: ``TO_STRING`` with ``UNIT``."""
		time = Time()

		self.assertIsInstance(time, PhysicalType)
		self.assertListEqual([("to_string", ("time", "time"), "string")], _signatures(time, -1))

		function = time.ImplicitOperations[-1]
		self.assertIsInstance(function, PredefinedFunction)
		self.assertIs(time, function.Parent)
		self.assertListEqual(["value", "unit"], [item.NormalizedIdentifiers[0] for item in function.ParameterItems])
		for item in function.ParameterItems:
			self.assertIs(time, item.Subtype.Reference)

	def test_Division(self) -> None:
		"""Before ``TO_STRING``: ``"/"`` of two ``TIME`` values returns *universal_integer* (9.2.7)."""
		time = Time()

		self.assertListEqual([("/", ("time", "time"), "universal_integer")], _signatures(time, -2)[:1])
		self.assertIsInstance(time.ImplicitOperations[-2], Operator)

	def test_Units(self) -> None:
		"""The primary unit ``fs`` and the secondary units ``ps`` to ``hr``."""
		time = Time()

		self.assertEqual("fs", time.PrimaryUnit.NormalizedIdentifier)
		self.assertListEqual(
			["ps", "ns", "us", "ms", "sec", "min", "hr"],
			[unit.NormalizedIdentifier for unit in time.SecondaryUnits]
		)


class BitVectors(Testcase):
	def test_StringConversions(self) -> None:
		"""After the operations of an array type of ``bit``: ``TO_OSTRING`` and ``TO_HSTRING``."""
		bitVector = BitVector()

		self.assertIsInstance(bitVector, ArrayType)
		self.assertEqual("natural", bitVector.Dimensions[0].Name.Identifier)
		self.assertEqual("bit", bitVector.ElementType.Name.Identifier)
		self.assertListEqual(
			[
				("to_ostring", ("bit_vector", ), "string"),
				("to_hstring", ("bit_vector", ), "string")
			],
			_signatures(bitVector, -2)
		)
		for function in bitVector.ImplicitOperations[-2:]:
			self.assertIsInstance(function, PredefinedFunction)
			self.assertIs(bitVector, function.Parent)
			self.assertIs(bitVector, function.ParameterItems[0].Subtype.Reference)


class TextIOs(Testcase):
	"""Package ``std.textio`` (IEEE Std 1076-2008, 16.4)."""

	def test_Declarations(self) -> None:
		"""The declarations in the order of the standard, each with the package as parent."""
		textio = TextIO()

		self.assertListEqual(
			[
				"line", "text", "side", "width", "justify", "input", "output", "readline", *(["read"] * 16), "sread",
				"string_read", "bread", "bread", "binary_read", "binary_read", "oread", "oread", "octal_read", "octal_read",
				"hread", "hread", "hex_read", "hex_read", "writeline", "tee", *(["write"] * 9), "swrite", "string_write",
				"bwrite", "binary_write", "owrite", "octal_write", "hwrite", "hex_write"
			],
			[
				declaration.Identifiers[0] if isinstance(declaration, File) else declaration.Identifier
				for declaration in textio.DeclaredItems
			]
		)
		for declaration in textio.DeclaredItems:
			self.assertIs(textio, declaration.Parent)

	def test_Overloads(self) -> None:
		"""The number of overloads per designator; ``justify`` is the only function."""
		textio = TextIO()

		self.assertDictEqual(
			{
				"readline": 1, "read": 16, "sread": 1, "oread": 2, "hread": 2, "writeline": 1, "tee": 1, "write": 9,
				"owrite": 1, "hwrite": 1
			},
			{identifier: len(overloads) for identifier, overloads in textio.Procedures.items()}
		)
		self.assertListEqual(["justify"], list(textio.Functions))

	def test_Line(self) -> None:
		"""``type LINE is access STRING;``"""
		textio = TextIO()
		line =   textio.Types["line"]

		self.assertIsInstance(line, AccessType)
		self.assertEqual("string", line.DesignatedSubtype.Name.Identifier)
		self.assertIs(textio, line.Parent)
		self.assertNotIn("line_vector", textio.Types)

	def test_LineVector_VHDL2019(self) -> None:
		"""VHDL-2019: ``type LINE_VECTOR is array (NATURAL range <>) of LINE;`` after ``LINE``."""
		textio =     TextIO(VHDLVersion.VHDL2019)
		lineVector = textio.Types["line_vector"]

		self.assertIsInstance(lineVector, ArrayType)
		self.assertEqual("natural", lineVector.Dimensions[0].Name.Identifier)
		self.assertEqual("line", lineVector.ElementType.Name.Identifier)
		self.assertIs(textio, lineVector.Parent)
		self.assertListEqual(
			["line", "line_vector", "text", "side", "width", "justify"],
			[declaration.Identifier for declaration in textio.DeclaredItems[:6]]
		)

	def test_Text(self) -> None:
		"""``type TEXT is file of STRING;``"""
		text = TextIO().Types["text"]

		self.assertIsInstance(text, FileType)
		self.assertEqual("string", text.DesignatedSubtype.Name.Identifier)

	def test_Side(self) -> None:
		"""``type SIDE is (RIGHT, LEFT);``"""
		side = TextIO().Types["side"]

		self.assertIsInstance(side, EnumeratedType)
		self.assertListEqual(["right", "left"], [literal.NormalizedDesignator for literal in side.Literals])

	def test_Width(self) -> None:
		"""``subtype WIDTH is NATURAL;``"""
		width = TextIO().Subtypes["width"]

		self.assertIsInstance(width, Subtype)
		self.assertEqual("natural", width.Type.Name.Identifier)

	def test_Files(self) -> None:
		"""``file INPUT : TEXT ...;``, ``file OUTPUT : TEXT ...;``"""
		textio = TextIO()
		for identifier, openKind, logicalName in (
			("input",  "read_mode",  "STD_INPUT"),
			("output", "write_mode", "STD_OUTPUT")
		):
			file = textio.Files[identifier]
			self.assertIsInstance(file, File)
			self.assertEqual("text", file.Subtype.Name.Identifier)
			self.assertEqual(openKind, file.OpenKind.Name.Identifier)
			self.assertEqual(logicalName, file.LogicalName.Value)

	def test_Justify(self) -> None:
		"""``function JUSTIFY (VALUE: STRING; JUSTIFIED: SIDE := RIGHT; FIELD: WIDTH := 0) return STRING;``"""
		justify = TextIO().Functions["justify"][0]

		self.assertEqual("string", justify.ReturnType.Name.Identifier)
		self.assertListEqual(["VALUE", "JUSTIFIED", "FIELD"], [item.Identifiers[0] for item in justify.ParameterItems])
		for item in justify.ParameterItems:
			self.assertIsInstance(item, ParameterConstantInterfaceItem)
			self.assertIs(Mode.In, item.Mode)

		self.assertIsNone(justify.ParameterItems[0].DefaultExpression)
		self.assertIsInstance(justify.ParameterItems[1].DefaultExpression, SimpleObjectOrFunctionCallSymbol)
		self.assertEqual("right", justify.ParameterItems[1].DefaultExpression.Name.Identifier)
		self.assertIsInstance(justify.ParameterItems[2].DefaultExpression, IntegerLiteral)
		self.assertEqual(0, justify.ParameterItems[2].DefaultExpression.Value)

	def test_ReadLine(self) -> None:
		"""``procedure READLINE (file F: TEXT; L: inout LINE);`` - also ``WRITELINE`` and ``TEE``."""
		textio = TextIO()
		for identifier in ("readline", "writeline", "tee"):
			file, line = textio.Procedures[identifier][0].ParameterItems
			self.assertIsInstance(file, ParameterFileInterfaceItem)
			self.assertEqual("text", file.Subtype.Name.Identifier)
			self.assertIsInstance(line, ParameterVariableInterfaceItem)
			self.assertIs(Mode.InOut, line.Mode)
			self.assertEqual("line", line.Subtype.Name.Identifier)

	def test_Read(self) -> None:
		"""``READ`` with and without ``GOOD``, for each of the eight types; ``L`` is ``inout``, the others ``out``."""
		reads = TextIO().Procedures["read"]

		self.assertListEqual(
			[
				subtype
				for subtype in ("bit", "bit_vector", "boolean", "character", "integer", "real", "string", "time")
				for _ in range(2)
			],
			[read.ParameterItems[1].Subtype.Name.Identifier for read in reads]
		)
		self.assertListEqual([3, 2] * 8, [len(read.ParameterItems) for read in reads])
		for read in reads:
			self.assertIsInstance(read, Procedure)
			self.assertIs(Mode.InOut, read.ParameterItems[0].Mode)
			for item in read.ParameterItems:
				self.assertIsInstance(item, ParameterVariableInterfaceItem)

			for item in read.ParameterItems[1:]:
				self.assertIs(Mode.Out, item.Mode)

	def test_SRead(self) -> None:
		"""``procedure SREAD (L: inout LINE; VALUE: out STRING; STRLEN: out NATURAL);``"""
		sread = TextIO().Procedures["sread"][0]

		self.assertListEqual(["L", "VALUE", "STRLEN"], [item.Identifiers[0] for item in sread.ParameterItems])
		self.assertListEqual(["line", "string", "natural"], [item.Subtype.Name.Identifier for item in sread.ParameterItems])

	def test_OctalHexRead(self) -> None:
		"""``OREAD`` and ``HREAD`` read a ``BIT_VECTOR``, with and without ``GOOD``."""
		textio = TextIO()
		for identifier in ("oread", "hread"):
			withGood, withoutGood = textio.Procedures[identifier]
			self.assertListEqual(
				["line", "bit_vector", "boolean"],
				[item.Subtype.Name.Identifier for item in withGood.ParameterItems]
			)
			self.assertListEqual(
				["line", "bit_vector"],
				[item.Subtype.Name.Identifier for item in withoutGood.ParameterItems]
			)

	def test_Write(self) -> None:
		"""``WRITE``: ``L`` is a variable of mode ``inout``, the others are constants of mode ``in``."""
		writes = TextIO().Procedures["write"]

		self.assertListEqual(
			[
				["L", "VALUE", "JUSTIFIED", "FIELD"],
				["L", "VALUE", "JUSTIFIED", "FIELD"],
				["L", "VALUE", "JUSTIFIED", "FIELD"],
				["L", "VALUE", "JUSTIFIED", "FIELD"],
				["L", "VALUE", "JUSTIFIED", "FIELD"],
				["L", "VALUE", "JUSTIFIED", "FIELD", "DIGITS"],
				["L", "VALUE", "FORMAT"],
				["L", "VALUE", "JUSTIFIED", "FIELD"],
				["L", "VALUE", "JUSTIFIED", "FIELD", "UNIT"]
			],
			[[item.Identifiers[0] for item in write.ParameterItems] for write in writes]
		)
		self.assertListEqual(
			["bit", "bit_vector", "boolean", "character", "integer", "real", "real", "string", "time"],
			[write.ParameterItems[1].Subtype.Name.Identifier for write in writes]
		)
		for write in writes:
			self.assertIsInstance(write.ParameterItems[0], ParameterVariableInterfaceItem)
			self.assertIs(Mode.InOut, write.ParameterItems[0].Mode)
			for item in write.ParameterItems[1:]:
				self.assertIsInstance(item, ParameterConstantInterfaceItem)
				self.assertIs(Mode.In, item.Mode)

	def test_WriteDefaults(self) -> None:
		"""``DIGITS: NATURAL := 0`` of ``REAL``, ``UNIT: TIME := NS`` of ``TIME``."""
		writes = TextIO().Procedures["write"]
		digits = writes[5].ParameterItems[4]
		unit =   writes[8].ParameterItems[4]

		self.assertEqual("natural", digits.Subtype.Name.Identifier)
		self.assertEqual(0, digits.DefaultExpression.Value)
		self.assertEqual("time", unit.Subtype.Name.Identifier)
		self.assertEqual("ns", unit.DefaultExpression.Name.Identifier)
		self.assertIsNone(writes[6].ParameterItems[2].DefaultExpression)

	def test_OctalHexWrite(self) -> None:
		"""``OWRITE`` and ``HWRITE`` write a ``BIT_VECTOR``."""
		textio = TextIO()
		for identifier in ("owrite", "hwrite"):
			write = textio.Procedures[identifier][0]
			self.assertListEqual(
				["line", "bit_vector", "side", "width"],
				[item.Subtype.Name.Identifier for item in write.ParameterItems]
			)

	def test_Aliases(self) -> None:
		"""``alias STRING_READ is SREAD [LINE, STRING, NATURAL];``: 15 aliases of procedures, each with a signature."""
		aliases = [declaration for declaration in TextIO().DeclaredItems if isinstance(declaration, Alias)]

		self.assertListEqual(
			[
				"string_read", "bread", "bread", "binary_read", "binary_read", "octal_read", "octal_read", "hex_read",
				"hex_read", "swrite", "string_write", "bwrite", "binary_write", "octal_write", "hex_write"
			],
			[alias.Identifier for alias in aliases]
		)
		self.assertListEqual(
			[
				"sread", "read", "read", "read", "read", "oread", "oread", "hread", "hread", "write", "write", "write",
				"write", "owrite", "hwrite"
			],
			[alias.Name.Name.Identifier for alias in aliases]
		)
		self.assertListEqual(
			[
				"[line, string, natural]",
				*(["[line, bit_vector, boolean]", "[line, bit_vector]"] * 4),
				"[line, string, side, width]",
				"[line, string, side, width]",
				*(["[line, bit_vector, side, width]"] * 4)
			],
			[str(alias.Signature) for alias in aliases]
		)
		for alias in aliases:
			self.assertIsNone(alias.Subtype)
			self.assertIsNone(alias.Signature.ReturnType)
			self.assertIs(alias, alias.Signature.Parent)
			self.assertTrue(alias.IsOverloadable)

	def test_AnalyzeAliases(self) -> None:
		"""
		The analysis resolves the name of each alias to the procedure of the signature's type profile, e.g.
		``BINARY_READ [LINE, BIT_VECTOR]`` to ``READ`` of ``BIT_VECTOR`` without ``GOOD``.
		"""
		design = Design("design")
		design.LoadStdLibrary()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		textio =  design.Libraries["std"].Packages["textio"]
		aliases = [declaration for declaration in textio.DeclaredItems if isinstance(declaration, Alias)]
		self.assertEqual(15, len(aliases))
		for alias in aliases:
			self.assertIsNotNone(alias.Name.Reference)
			self.assertEqual(alias.Name.Name.Identifier, alias.Name.Reference.NormalizedDesignator)
			self.assertTrue(alias.Name.Reference.Signature.HasSameTypeProfile(alias.Signature))

		self.assertIs(textio.Procedures["read"][3], aliases[4].Name.Reference)


class Envs(Testcase):
	"""Package ``std.env`` (IEEE Std 1076-2008, 16.5)."""

	def test_Declarations(self) -> None:
		"""The declarations in the order of the standard, each with the package as parent."""
		env = Env()

		self.assertListEqual(
			["stop", "stop", "finish", "finish", "resolution_limit"],
			[declaration.Identifier for declaration in env.DeclaredItems]
		)
		for declaration in env.DeclaredItems:
			self.assertIs(env, declaration.Parent)

	def test_StopFinish(self) -> None:
		"""``procedure STOP (STATUS: INTEGER);`` and ``procedure STOP;`` - also ``FINISH``."""
		env = Env()
		for identifier in ("stop", "finish"):
			withStatus, withoutStatus = env.Procedures[identifier]
			status, = withStatus.ParameterItems
			self.assertIsInstance(status, ParameterConstantInterfaceItem)
			self.assertIs(Mode.In, status.Mode)
			self.assertTupleEqual(("STATUS",), status.Identifiers)
			self.assertEqual("integer", status.Subtype.Name.Identifier)
			self.assertListEqual([], withoutStatus.ParameterItems)

	def test_ResolutionLimit(self) -> None:
		"""``function RESOLUTION_LIMIT return DELAY_LENGTH;``"""
		resolutionLimit, = Env().Functions["resolution_limit"]

		self.assertIsInstance(resolutionLimit, Function)
		self.assertTrue(resolutionLimit.IsPure)
		self.assertEqual("delay_length", resolutionLimit.ReturnType.Name.Identifier)
		self.assertListEqual([], resolutionLimit.ParameterItems)

	def test_Declarations_VHDL2019(self) -> None:
		"""VHDL-2019 adds 81 declarations after ``resolution_limit``, each with the package as parent."""
		env = Env(VHDLVersion.VHDL2019)

		self.assertListEqual(
			[
				"stop", "stop", "finish", "finish", "resolution_limit",
				"dayofweek", "time_record", "localtime", "gmtime", "epoch", "localtime", "gmtime", "epoch", "localtime",
				"gmtime", "+", "+", "-", "-", "time_to_seconds", "seconds_to_time", "to_string",
				"getenv", "getenv", "vhdl_version", "tool_type", "tool_vendor", "tool_name", "tool_edition", "tool_version",
				"directory_items", "directory", "dir_open_status", "dir_create_status", "dir_delete_status",
				"file_delete_status", "dir_open", "dir_open", "dir_close", "dir_itemexists", "dir_itemisdir", "dir_itemisfile",
				"dir_workingdir", "dir_workingdir", "dir_workingdir", "dir_createdir", "dir_createdir", "dir_createdir",
				"dir_deletedir", "dir_deletedir", "dir_deletedir", "dir_deletefile", "dir_deletefile", "dir_separator",
				"call_path_element", "to_string", "call_path_vector", "to_string", "call_path_vector_ptr", "to_string",
				"get_call_path", "file_name", "file_name", "file_path", "file_path", "file_line", "file_line",
				"IsVhdlAssertFailed", "IsVhdlAssertFailed", "GetVhdlAssertCount", "GetVhdlAssertCount", "ClearVhdlAssert",
				"SetVhdlAssertEnable", "SetVhdlAssertEnable", "GetVhdlAssertEnable", "SetVhdlAssertFormat",
				"SetVhdlAssertFormat", "GetVhdlAssertFormat", "SetVhdlReadSeverity", "GetVhdlReadSeverity",
				"PslAssertFailed", "PslIsCovered", "SetPslCoverAssert", "GetPslCoverAssert", "PslIsAssertCovered",
				"ClearPslState"
			],
			[
				declaration.Identifiers[0] if isinstance(declaration, DeferredConstant) else declaration.Identifier
				for declaration in env.DeclaredItems
			]
		)
		for declaration in env.DeclaredItems:
			self.assertIs(env, declaration.Parent)

	def test_TimeRecord_VHDL2019(self) -> None:
		"""``type TIME_RECORD is record ... end record;`` with ranges of ``INTEGER`` and ``WEEKDAY : DAYOFWEEK``."""
		env =        Env(VHDLVersion.VHDL2019)
		timeRecord = env.Types["time_record"]

		self.assertIsInstance(timeRecord, RecordType)
		self.assertListEqual(
			["microsecond", "second", "minute", "hour", "day", "month", "year", "weekday", "dayofyear"],
			[element.Identifiers[0] for element in timeRecord.Elements]
		)
		integerElements = [element for element in timeRecord.Elements if element.Identifiers[0] != "weekday"]
		self.assertListEqual(
			[(0, 999_999), (0, 61), (0, 59), (0, 23), (1, 31), (0, 11), (1, 4095), (0, 365)],
			[
				(element.Subtype.Constraint.LeftBound.Value, element.Subtype.Constraint.RightBound.Value)
				for element in integerElements
			]
		)
		for element in integerElements:
			self.assertIsInstance(element.Subtype, ConstrainedScalarSubtypeSymbol)
			self.assertEqual("integer", element.Subtype.Name.Identifier)

		self.assertEqual("dayofweek", timeRecord.Elements[7].Subtype.Name.Identifier)

		self.assertListEqual(
			["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"],
			[literal.NormalizedDesignator for literal in env.Types["dayofweek"].Literals]
		)

	def test_TimeFunctions_VHDL2019(self) -> None:
		"""``LOCALTIME``, ``GMTIME`` and ``EPOCH`` without parameters are impure; the operators of ``TIME_RECORD``."""
		env = Env(VHDLVersion.VHDL2019)
		for identifier in ("localtime", "gmtime", "epoch"):
			overloads = env.Functions[identifier]
			self.assertListEqual([False] + [True] * (len(overloads) - 1), [function.IsPure for function in overloads])
			self.assertListEqual([], overloads[0].ParameterItems)

		self.assertListEqual(
			[("TREC", "DELTA"), ("DELTA", "TREC")],
			[tuple(item.Identifiers[0] for item in plus.ParameterItems) for plus in env.Functions["+"]]
		)
		for operator in (*env.Functions["+"], *env.Functions["-"]):
			self.assertIsInstance(operator, Operator)

		difference = env.Functions["-"][1]
		self.assertTupleEqual(("TR1", "TR2"), difference.ParameterItems[0].Identifiers)
		self.assertEqual("real", difference.ReturnType.Name.Identifier)

	def test_Subtraction_VHDL2019(self) -> None:
		"""``"-"(TREC, DELTA)`` and ``"-"(TR1, TR2)``; the meaningless ``"-"(DELTA, TREC)`` isn't declared."""
		subtractions = Env(VHDLVersion.VHDL2019).Functions["-"]

		self.assertListEqual(
			[(("TREC", ), ("DELTA", )), (("TR1", "TR2"), )],
			[tuple(item.Identifiers for item in subtraction.ParameterItems) for subtraction in subtractions]
		)
		self.assertListEqual(
			[("time_record", "real"), ("time_record", )],
			[tuple(item.Subtype.Name.Identifier for item in subtraction.ParameterItems) for subtraction in subtractions]
		)
		self.assertListEqual(
			["time_record", "real"],
			[subtraction.ReturnType.Name.Identifier for subtraction in subtractions]
		)

	def test_ToString_VHDL2019(self) -> None:
		"""``FRAC_DIGITS: INTEGER range 0 to 6 := 0``; ``Separator : STRING := "" & LF`` of the call path functions."""
		toStrings = Env(VHDLVersion.VHDL2019).Functions["to_string"]

		self.assertListEqual(
			["time_record", "call_path_element", "call_path_vector", "call_path_vector_ptr"],
			[function.ParameterItems[0].Subtype.Name.Identifier for function in toStrings]
		)
		self.assertListEqual([True, False, False, False], [function.IsPure for function in toStrings])

		fracDigits = toStrings[0].ParameterItems[1]
		self.assertIsInstance(fracDigits.Subtype, ConstrainedScalarSubtypeSymbol)
		self.assertEqual(6, fracDigits.Subtype.Constraint.RightBound.Value)
		self.assertEqual(0, fracDigits.DefaultExpression.Value)

		for function in toStrings[2:]:
			separator = function.ParameterItems[1].DefaultExpression
			self.assertIsInstance(separator, ConcatenationExpression)
			self.assertIsInstance(separator.LeftOperand, StringLiteral)
			self.assertEqual("", separator.LeftOperand.Value)
			self.assertEqual("lf", separator.RightOperand.Name.Identifier)

	def test_Directories_VHDL2019(self) -> None:
		"""``DIRECTORY_ITEMS`` is an access to ``LINE_VECTOR``; ``DIR_OPEN`` returns ``Dir`` as ``out`` parameter."""
		env = Env(VHDLVersion.VHDL2019)

		directoryItems = env.Types["directory_items"]
		self.assertIsInstance(directoryItems, AccessType)
		self.assertEqual("line_vector", directoryItems.DesignatedSubtype.Name.Identifier)
		self.assertListEqual(
			[("Name", "line"), ("Items", "directory_items")],
			[(element.Identifiers[0], element.Subtype.Name.Identifier) for element in env.Types["directory"].Elements]
		)

		for dirOpen in (env.Procedures["dir_open"][0], env.Functions["dir_open"][0]):
			directory = dirOpen.ParameterItems[0]
			self.assertIsInstance(directory, ParameterVariableInterfaceItem)
			self.assertIs(Mode.Out, directory.Mode)
			self.assertEqual("directory", directory.Subtype.Name.Identifier)

		self.assertFalse(env.Functions["dir_open"][0].IsPure)
		self.assertEqual("false", env.Functions["dir_createdir"][0].ParameterItems[1].DefaultExpression.Name.Identifier)
		self.assertIsInstance(env.DeferredConstants["dir_separator"], DeferredConstant)

	def test_DirClose_VHDL2019(self) -> None:
		"""``procedure DIR_CLOSE(variable Dir : inout DIRECTORY);`` - it deallocates the directory (16.5.5)."""
		directory, = Env(VHDLVersion.VHDL2019).Procedures["dir_close"][0].ParameterItems

		self.assertIsInstance(directory, ParameterVariableInterfaceItem)
		self.assertIs(Mode.InOut, directory.Mode)
		self.assertTupleEqual(("Dir", ), directory.Identifiers)
		self.assertEqual("directory", directory.Subtype.Name.Identifier)

	def test_CallPathToString_VHDL2019(self) -> None:
		"""``impure function TO_STRING (variable call_path : in CALL_PATH_ELEMENT) return STRING;`` and its overloads."""
		toStrings = Env(VHDLVersion.VHDL2019).Functions["to_string"][1:]

		for function in toStrings:
			callPath = function.ParameterItems[0]
			self.assertIsInstance(callPath, ParameterVariableInterfaceItem)
			self.assertIs(Mode.In, callPath.Mode)
			self.assertTupleEqual(("call_path", ), callPath.Identifiers)
			self.assertIsNone(callPath.DefaultExpression)

		for function in toStrings[1:]:
			separator = function.ParameterItems[1]
			self.assertIsInstance(separator, ParameterConstantInterfaceItem)
			self.assertIs(Mode.In, separator.Mode)

	def test_AccessParameters_VHDL2019(self) -> None:
		"""No constant parameter has a type with a subelement of an access type (IEEE Std 1076-2019, 6.5.2)."""
		env = Env(VHDLVersion.VHDL2019)
		accessTypes = (
			"line", "directory", "directory_items", "call_path_element", "call_path_vector", "call_path_vector_ptr"
		)

		for declaration in env.DeclaredItems:
			if isinstance(declaration, (Procedure, Function)):
				for item in declaration.ParameterItems:
					if item.Subtype.Name.Identifier in accessTypes:
						self.assertIsInstance(item, ParameterVariableInterfaceItem, declaration.Identifier)

	def test_Analyze_VHDL2019(self) -> None:
		"""With ``ieee`` and VITAL, ``std`` analyzes without a warning; each parameter's type mark is resolved."""
		design = Design("design")
		design.LoadStdLibrary(VHDLVersion.VHDL2019)
		design.LoadIEEELibrary(VHDLVersion.VHDL2019)
		design.LoadVITALPackages()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))

		env = design.Libraries["std"].Packages["env"]
		self.assertIs(env.Types["directory"], env.Procedures["dir_close"][0].ParameterItems[0].Subtype.Reference)
		for declaration in env.DeclaredItems:
			if isinstance(declaration, (Procedure, Function)):
				for item in declaration.ParameterItems:
					self.assertIsNotNone(item.Subtype.Reference, declaration.Identifier)

		for function in env.Functions["to_string"][1:]:
			callPath = function.ParameterItems[0].Subtype
			self.assertIs(env.Types[callPath.Name.Identifier], callPath.Reference)

	def test_StatusTypes_VHDL2019(self) -> None:
		"""The four status types share literals like ``STATUS_OK``."""
		env = Env(VHDLVersion.VHDL2019)
		for identifier, literals in (
			("dir_open_status",    [
				"status_ok", "status_not_found", "status_no_directory", "status_access_denied", "status_error"
			]),
			("dir_create_status",  ["status_ok", "status_item_exists", "status_access_denied", "status_error"]),
			("dir_delete_status",  [
				"status_ok", "status_no_directory", "status_not_empty", "status_access_denied", "status_error"
			]),
			("file_delete_status", ["status_ok", "status_no_file", "status_access_denied", "status_error"])
		):
			enumeration = env.Types[identifier]
			self.assertIsInstance(enumeration, EnumeratedType)
			self.assertListEqual(literals, [literal.NormalizedDesignator for literal in enumeration.Literals])

	def test_Overloads_VHDL2019(self) -> None:
		"""The number of overloads per designator."""
		env = Env(VHDLVersion.VHDL2019)

		self.assertDictEqual(
			{
				"stop": 2, "finish": 2, "dir_open": 1, "dir_close": 1, "dir_workingdir": 1, "dir_createdir": 2,
				"dir_deletedir": 2, "dir_deletefile": 1, "clearvhdlassert": 1, "setvhdlassertenable": 2,
				"setvhdlassertformat": 2, "setvhdlreadseverity": 1, "setpslcoverassert": 1, "clearpslstate": 1
			},
			{identifier: len(overloads) for identifier, overloads in env.Procedures.items()}
		)
		self.assertDictEqual(
			{
				"resolution_limit": 1, "localtime": 3, "gmtime": 3, "epoch": 2, "+": 2, "-": 2, "time_to_seconds": 1,
				"seconds_to_time": 1, "to_string": 4, "getenv": 2, "vhdl_version": 1, "tool_type": 1, "tool_vendor": 1,
				"tool_name": 1, "tool_edition": 1, "tool_version": 1, "dir_open": 1, "dir_itemexists": 1, "dir_itemisdir": 1,
				"dir_itemisfile": 1, "dir_workingdir": 2, "dir_createdir": 1, "dir_deletedir": 1, "dir_deletefile": 1,
				"get_call_path": 1, "file_name": 2, "file_path": 2, "file_line": 2, "isvhdlassertfailed": 2,
				"getvhdlassertcount": 2, "getvhdlassertenable": 1, "getvhdlassertformat": 1, "getvhdlreadseverity": 1,
				"pslassertfailed": 1, "psliscovered": 1, "getpslcoverassert": 1, "pslisassertcovered": 1
			},
			{identifier: len(overloads) for identifier, overloads in env.Functions.items()}
		)

	def test_Identifiers_VHDL2019(self) -> None:
		"""The assert and PSL subprograms are spelled as in IEEE Std 1076-2019, 16.5.2, e.g. ``IsVhdlAssertFailed``."""
		env = Env(VHDLVersion.VHDL2019)

		for identifier in (
			"ClearVhdlAssert", "SetVhdlAssertEnable", "SetVhdlAssertFormat", "SetVhdlReadSeverity", "SetPslCoverAssert",
			"ClearPslState"
		):
			for procedure in env.Procedures[identifier.lower()]:
				self.assertEqual(identifier, procedure.Identifier)
				self.assertEqual(identifier.lower(), procedure.NormalizedIdentifier)

		for identifier in (
			"IsVhdlAssertFailed", "GetVhdlAssertCount", "GetVhdlAssertEnable", "GetVhdlAssertFormat", "GetVhdlReadSeverity",
			"PslAssertFailed", "PslIsCovered", "GetPslCoverAssert", "PslIsAssertCovered"
		):
			for function in env.Functions[identifier.lower()]:
				self.assertEqual(identifier, function.Identifier)
				self.assertEqual(identifier.lower(), function.NormalizedIdentifier)

	def test_AssertDefaults_VHDL2019(self) -> None:
		"""``Enable : boolean := TRUE``, ``Level : SEVERITY_LEVEL := NOTE`` and ``:= FAILURE`` of the read severity."""
		env = Env(VHDLVersion.VHDL2019)
		enable, levelEnable = env.Procedures["setvhdlassertenable"]

		self.assertEqual("true", enable.ParameterItems[0].DefaultExpression.Name.Identifier)
		self.assertListEqual(
			["note", "true"],
			[item.DefaultExpression.Name.Identifier for item in levelEnable.ParameterItems]
		)
		self.assertEqual(
			"failure",
			env.Procedures["setvhdlreadseverity"][0].ParameterItems[0].DefaultExpression.Name.Identifier
		)
		valid = env.Procedures["setvhdlassertformat"][1].ParameterItems[2]
		self.assertIsInstance(valid, ParameterVariableInterfaceItem)
		self.assertIs(Mode.Out, valid.Mode)


class EnvBodies(Testcase):
	"""Package body of ``std.env``."""

	def test_Declarations(self) -> None:
		"""VHDL-2008 declares no deferred constant, so the package body declares nothing."""
		self.assertListEqual([], Env_Body().DeclaredItems)

	def test_DirSeparator_VHDL2019(self) -> None:
		"""``constant DIR_SEPARATOR : STRING := "/";`` (host dependent), completing the deferred constant."""
		envBody =  Env_Body(VHDLVersion.VHDL2019)
		constant = envBody.Constants["dir_separator"]

		self.assertListEqual([constant], envBody.DeclaredItems)
		self.assertIsInstance(constant, Constant)
		self.assertIs(envBody, constant.Parent)
		self.assertEqual("string", constant.Subtype.Name.Identifier)
		self.assertIsInstance(constant.DefaultExpression, StringLiteral)
		self.assertEqual(CurrentPlatform.PathSeperator, constant.DefaultExpression.Value)

	def test_DirSeparator_Windows(self) -> None:
		"""On Windows, the separator is a backslash."""
		with patch("pyVHDLModel.STD.EnvPkg.CurrentPlatform") as platform:
			platform.PathSeperator = "\\"
			envBody =                Env_Body(VHDLVersion.VHDL2019)

		self.assertEqual("\\", envBody.Constants["dir_separator"].DefaultExpression.Value)

	def test_DirSeparator_POSIX(self) -> None:
		"""On a POSIX-like platform, the separator is a slash."""
		with patch("pyVHDLModel.STD.EnvPkg.CurrentPlatform") as platform:
			platform.PathSeperator = "/"
			envBody =                Env_Body(VHDLVersion.VHDL2019)

		self.assertEqual("/", envBody.Constants["dir_separator"].DefaultExpression.Value)

	def test_Analyze_VHDL2019(self) -> None:
		"""The full constant completes the deferred constant without a warning; its type mark resolves."""
		design = Design("design")
		std =    design.LoadStdLibrary(VHDLVersion.VHDL2019)
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		self.assertIsInstance(std.Packages["env"].DeferredConstants["dir_separator"], DeferredConstant)
		self.assertIs(
			std.Packages["standard"].Types["string"],
			std.PackageBodies["env"].Constants["dir_separator"].Subtype.Reference
		)
