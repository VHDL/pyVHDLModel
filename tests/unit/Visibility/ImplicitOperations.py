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
Implicit operations in namespaces: indexed by the analysis after the type marks are resolved, imported by use clauses.
"""
from pathlib                   import Path

from pyTooling.Testing         import Testcase
from pyTooling.Warning         import WarningCollector

from pyVHDLModel               import Design, Document, VHDLVersion
from pyVHDLModel.Base          import Direction, Mode, ModelEntity, SimpleRange
from pyVHDLModel.Association   import GenericAssociationItem
from pyVHDLModel.DesignUnit    import DesignUnit, Entity, LibraryClause, Package
from pyVHDLModel.Exception     import DuplicateDeclarationWarning, LibraryNotFoundError, UnresolvedNameWarning, \
                                      UnresolvedTypeMarkWarning
from pyVHDLModel.Expression    import IntegerLiteral
from pyVHDLModel.Instantiation import PackageInstantiation
from pyVHDLModel.Interface     import GenericTypeInterfaceItem, ParameterConstantInterfaceItem, \
                                      ParameterVariableInterfaceItem
from pyVHDLModel.Name          import SelectedName, SimpleName
from pyVHDLModel.Namespace     import LookupResult
from pyVHDLModel.Subprogram    import Function, FunctionDeclaration, Operator, OperatorDeclaration, \
                                      ProcedureDeclaration, PredefinedProcedure
from pyVHDLModel.Symbol        import LibraryReferenceSymbol, PackageReferenceSymbol, \
                                      SimpleObjectOrFunctionCallSymbol, SimpleSubtypeSymbol
from pyVHDLModel.Type          import IntegerType, ArrayType, ScalarType, Subtype, AccessType, FileType

from tests.unit                import _subtypeSymbol, _warningsOfType
from tests.unit.Visibility     import _constant, _design, _distance, _enumeration, _use


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _integerType(identifier: str) -> IntegerType:
	"""An integer type ``range 0 to 9``."""
	return IntegerType(identifier, SimpleRange(IntegerLiteral(0), IntegerLiteral(9), Direction.To))


def _operationsOf(fullType: IntegerType, designator: str) -> list:
	"""The implicit operations of a type with one designator."""
	return [operation for operation in fullType.ImplicitOperations if operation.NormalizedDesignator == designator]


class Declared(Testcase):
	"""The implicit operations of a type declared in a package."""

	def setUp(self) -> None:
		self._type =    _integerType("I")
		self._package = Package("p", declaredItems=[self._type])
		self._design =  _design(self._package)

	def test_Namespace(self) -> None:
		"""The analysis indexes the operations in the namespace of the type's region."""
		self.assertListEqual(_operationsOf(self._type, "+"), self._package._namespace.ImplicitOperations["+"])

	def test_Lookup(self) -> None:
		"""A lookup in the package finds the type's operations."""
		declarations = self._package._namespace.Lookup("+").Declarations

		for operation in _operationsOf(self._type, "+"):
			self.assertIn(operation, declarations)

	def test_Reset(self) -> None:
		"""Resetting the analysis removes the operations; the next analysis creates them again."""
		operations = self._type.ImplicitOperations

		self._design.ResetAnalysis()

		self.assertDictEqual({}, self._package._namespace.ImplicitOperations)
		self.assertIsNone(self._type._implicitOperations)

		self._design.Analyze()

		self.assertIsNot(operations, self._type.ImplicitOperations)
		self.assertListEqual(_operationsOf(self._type, "+"), self._package._namespace.ImplicitOperations["+"])

	def test_RemoveType(self) -> None:
		"""Removing the type removes its operations from the namespace."""
		self._package.RemoveDeclaredItem(self._type)

		for operations in self._package._namespace.ImplicitOperations.values():
			for operation in operations:
				self.assertIsNot(self._type, operation.Parent)


class NotAnalyzed(Testcase):
	def test_Indexed(self) -> None:
		"""Indexing the declared items adds no operations: they wait for the type marks to be resolved."""
		package = Package("p", declaredItems=[_integerType("I")])
		package.IndexDeclaredItems()

		self.assertDictEqual({}, package._namespace.ImplicitOperations)


class Imported(Testcase):
	"""The implicit operations a use clause imports with a type (IEEE Std 1076-2008, 12.4)."""

	def _lookup(self, *useClause: str) -> tuple:
		self._type = _integerType("I")
		package =    Package("p", declaredItems=[self._type, Subtype("S", _subtypeSymbol("I")), _constant("K", "I")])
		entity =     Entity("e", [_use(*useClause)])
		_design(package, entity)

		return entity._namespace.Lookup("+").Declarations

	def test_UseAll(self) -> None:
		declarations = self._lookup("work.p.all")

		for operation in _operationsOf(self._type, "+"):
			self.assertIn(operation, declarations)

	def test_UseType(self) -> None:
		declarations = self._lookup("work.p.I")

		for operation in _operationsOf(self._type, "+"):
			self.assertIn(operation, declarations)

	def test_UseSubtype(self) -> None:
		"""A use clause naming a subtype imports the operations of its base type."""
		declarations = self._lookup("work.p.S")

		for operation in _operationsOf(self._type, "+"):
			self.assertIn(operation, declarations)

	def test_UseConstant(self) -> None:
		"""A use clause naming another member imports no operations of the type."""
		declarations = self._lookup("work.p.K")

		for declaration in declarations:
			self.assertIsNot(self._type, declaration.Parent)


class ImportedHomographs(Testcase):
	"""
	An imported explicit homograph keeps an imported implicit operation from being directly visible (IEEE Std 1076-2008,
	12.4 b)).

	``package pa is type I is range 0 to 9; end package;``, ``package pb`` declares the homograph after
	``use work.pa.all;``, the entity uses both packages.
	"""

	def _lookup(self, designator: str, explicit: ModelEntity, *useClauses: str) -> LookupResult:
		"""Look up a designator in the entity, with the explicit declaration of ``pb``."""
		self._type = _integerType("I")
		entity =     Entity("e", [_use(*useClauses)])
		packageB =   Package("pb", [_use("work.pa.all")], declaredItems=[explicit])
		_design(Package("pa", declaredItems=[self._type]), packageB, entity)

		return entity._namespace.Lookup(designator)

	@staticmethod
	def _equality(rightType: str) -> Operator:
		"""``function "=" (L : I; R : <rightType>) return boolean;``."""
		parameters = [
			ParameterConstantInterfaceItem(("L", ), Mode.In, _subtypeSymbol("I")),
			ParameterConstantInterfaceItem(("R", ), Mode.In, _subtypeSymbol(rightType))
		]
		return OperatorDeclaration("=", _subtypeSymbol("boolean"), parameterItems=parameters)

	def test_Operator(self) -> None:
		"""``function "=" (L, R : I) return boolean;`` in ``pb`` (GHDL and nvc use it)."""
		equality = self._equality("I")
		result =   self._lookup("=", equality, "work.pa.all", "work.pb.all")

		self.assertIn(equality, result.Declarations)
		self.assertNotIn(_operationsOf(self._type, "=")[0], result.Declarations)
		self.assertFalse(result.HasConflicts)

	def test_Operator_OtherProfile(self) -> None:
		"""``function "=" (L : I; R : integer) return boolean;`` is no homograph: both are visible."""
		equality = self._equality("integer")
		result =   self._lookup("=", equality, "work.pa.all", "work.pb.all")

		self.assertIn(equality, result.Declarations)
		self.assertIn(_operationsOf(self._type, "=")[0], result.Declarations)

	def test_Operator_OneUseClause(self) -> None:
		"""Only ``use work.pa.all;``: the implicit operation is visible."""
		result = self._lookup("=", self._equality("I"), "work.pa.all")

		self.assertIn(_operationsOf(self._type, "=")[0], result.Declarations)

	def test_Constant(self) -> None:
		"""
		``constant minimum : integer := 1;`` in ``pb``: the implicit ``minimum`` of ``I`` and of ``std.standard``'s types
		aren't visible, the constant is (nvc uses it; GHDL reports a conflict).
		"""
		constant = _constant("minimum", "integer")
		result =   self._lookup("minimum", constant, "work.pa.all", "work.pb.all")

		self.assertTupleEqual((constant, ), result.Declarations)
		self.assertFalse(result.HasConflicts)


class Standard(Testcase):
	def test_ImplicitUse(self) -> None:
		"""The implicit ``use std.standard.all;`` imports the operations of its types, e.g. ``"and"`` of ``bit``."""
		entity = Entity("e")
		design = _design(entity)
		bit =    design.Libraries["std"].Packages["standard"].Types["bit"]

		declarations = entity._namespace.Lookup("and").Declarations

		for operation in _operationsOf(bit, "and"):
			self.assertIn(operation, declarations)

	def test_BitVector(self) -> None:
		"""``bit_vector`` declares ``"and"`` (4 forms) once ``bit`` is resolved; a user entity finds them."""
		entity =     Entity("e")
		design =     _design(entity)
		bitVector =  design.Libraries["std"].Packages["standard"].Types["bit_vector"]
		operations = _operationsOf(bitVector, "and")

		self.assertEqual(4, len(operations))

		declarations = entity._namespace.Lookup("and").Declarations

		for operation in operations:
			self.assertIn(operation, declarations)

	def test_ToString(self) -> None:
		"""A user entity finds ``TO_STRING`` of ``real`` with ``DIGITS`` and ``TO_HSTRING`` of ``bit_vector``."""
		entity =   Entity("e")
		design =   _design(entity)
		standard = design.Libraries["std"].Packages["standard"]

		self.assertIn(
			_operationsOf(standard.Types["real"], "to_string")[1],
			entity._namespace.Lookup("to_string").Declarations
		)
		self.assertIn(
			_operationsOf(standard.Types["bit_vector"], "to_hstring")[0],
			entity._namespace.Lookup("to_hstring").Declarations
		)


class Universal(Testcase):
	"""
	The operations of the anonymous types *universal_integer* and *universal_real* of ``std.standard`` (16.3).

	A use clause imports them; no name denotes the types (IEEE Std 1076-2008, 5.2.3.1, 5.2.5.1).
	"""

	def setUp(self) -> None:
		self._entity =         Entity("e")
		self._design =         _design(self._entity)
		self._standard =       self._design.Libraries["std"].Packages["standard"]
		self._anonymousTypes = self._standard.AnonymousTypes

	def test_Namespace(self) -> None:
		"""The analysis indexes the operations in the namespace of ``std.standard``; none is hidden."""
		namespace = self._standard._namespace

		for anonymousType in self._anonymousTypes.values():
			for operation in anonymousType.ImplicitOperations:
				self.assertIn(operation, namespace.ImplicitOperations[operation.NormalizedDesignator])

		self.assertSetEqual(set(), namespace.HiddenOperations)

	def test_ImplicitUse(self) -> None:
		"""A user entity finds ``"*"`` of *universal_real* and *universal_integer*, and ``TO_STRING`` of both."""
		multiplications = self._entity._namespace.Lookup("*").Declarations
		toStrings =       self._entity._namespace.Lookup("to_string").Declarations

		for operation in _operationsOf(self._anonymousTypes["universal_real"], "*"):
			self.assertIn(operation, multiplications)

		for anonymousType in self._anonymousTypes.values():
			self.assertIn(_operationsOf(anonymousType, "to_string")[0], toStrings)

	def test_UseAll(self) -> None:
		"""An explicit ``use std.standard.all;`` imports them too."""
		library = LibraryClause([LibraryReferenceSymbol(SimpleName("std"))])
		entity =  Entity("e2", [library, _use("std.standard.all")])
		design =  _design(entity)
		real =    design.Libraries["std"].Packages["standard"].AnonymousTypes["universal_real"]

		self.assertIn(_operationsOf(real, "/")[-1], entity._namespace.Lookup("/").Declarations)

	def test_NotVisibleByName(self) -> None:
		"""Neither a user entity nor ``std.standard`` finds a declaration of the pseudo-names."""
		for identifier in self._anonymousTypes:
			self.assertTupleEqual((), self._entity._namespace.Lookup(identifier).Declarations)
			self.assertTupleEqual((), self._standard._namespace.Lookup(identifier).Declarations)

	def test_UnresolvedTypeMark(self) -> None:
		"""A type mark ``universal_integer`` in a user package is reported."""
		constant = _constant("c", "universal_integer")
		design =   _design(Package("p", declaredItems=[constant]), analyze=False)
		with WarningCollector() as collector:
			design.Analyze()

		warnings = _warningsOfType(collector, UnresolvedTypeMarkWarning)
		self.assertEqual(1, len(warnings))
		self.assertIs(constant.Subtype, warnings[0].Symbol)

	def test_PhysicalType(self) -> None:
		"""``"/"`` of two values of a user-defined physical type returns *universal_integer* (9.2.7)."""
		distance =         _distance()
		design =           _design(Package("p", declaredItems=[distance]))
		universalInteger = design.Libraries["std"].Packages["standard"].AnonymousTypes["universal_integer"]
		division =         _operationsOf(distance, "/")[-1]

		self.assertIs(universalInteger, division.ReturnType.Reference)
		for item in division.ParameterItems:
			self.assertIs(distance, item.Subtype.Reference)

	def test_Reset(self) -> None:
		"""Resetting the analysis removes the operations from the namespace; the next analysis adds the same again."""
		universalInteger = self._anonymousTypes["universal_integer"]
		operations =       universalInteger.ImplicitOperations

		self._design.ResetAnalysis()

		self.assertNotIn("+", self._standard._namespace.ImplicitOperations)

		self._design.Analyze()

		self.assertIs(operations, universalInteger.ImplicitOperations)
		self.assertIn(operations[9], self._standard._namespace.ImplicitOperations["+"])

	def test_ImplicitConversion(self) -> None:
		"""After the analysis, *universal_integer* converts to a subtype of a user-defined integer type (9.3.6)."""
		integerType =    _integerType("nibble")
		subtype =        Subtype("small", _subtypeSymbol("nibble"))
		design =         _design(Package("p", declaredItems=[integerType, subtype]))
		anonymousTypes = design.Libraries["std"].Packages["standard"].AnonymousTypes

		self.assertIs(integerType, subtype.BaseType)
		self.assertTrue(anonymousTypes["universal_integer"].IsImplicitlyConvertibleTo(subtype))
		self.assertFalse(anonymousTypes["universal_real"].IsImplicitlyConvertibleTo(subtype))

	def test_CloselyRelated(self) -> None:
		"""After the analysis, an array of a user-defined integer type is closely related to ``integer_vector`` (9.3.6)."""
		integerType = _integerType("nibble")
		arrayType =   ArrayType("nibbles", [_subtypeSymbol("natural")], _subtypeSymbol("nibble"))
		design =      _design(Package("p", declaredItems=[integerType, arrayType]))
		types =       design.Libraries["std"].Packages["standard"].Types

		self.assertTrue(arrayType.IsCloselyRelatedTo(types["integer_vector"], VHDLVersion.VHDL2008))
		self.assertTrue(types["real_vector"].IsCloselyRelatedTo(arrayType, VHDLVersion.VHDL2008))
		self.assertFalse(arrayType.IsCloselyRelatedTo(types["time_vector"], VHDLVersion.VHDL2008))
		self.assertFalse(types["bit_vector"].IsCloselyRelatedTo(types["boolean_vector"], VHDLVersion.VHDL2008))


class PredefinedTypeMarks(Testcase):
	"""
	The type marks naming ``BOOLEAN``, ``INTEGER`` or ``STRING`` reference the types of ``std.standard`` (9.2), the one
	naming ``NATURAL`` its subtype (16.3).
	"""

	def test_Boolean(self) -> None:
		"""``"="`` of a user-defined integer type returns ``std.standard.BOOLEAN``."""
		integerType = _integerType("I")
		design =      _design(Package("p", declaredItems=[integerType]))
		boolean =     design.Libraries["std"].Packages["standard"].Types["boolean"]

		for operation in _operationsOf(integerType, "="):
			self.assertIs(boolean, operation.ReturnType.Reference)

	def test_IntegerAndString(self) -> None:
		"""``"**"`` takes ``INTEGER``, ``TO_STRING`` returns ``STRING``; the marks of the type itself stay."""
		integerType = _integerType("I")
		design =      _design(Package("p", declaredItems=[integerType]))
		standard =    design.Libraries["std"].Packages["standard"]
		power =       _operationsOf(integerType, "**")[0]

		self.assertIs(integerType, power.ParameterItems[0].Subtype.Reference)
		self.assertIs(standard.Types["integer"], power.ParameterItems[1].Subtype.Reference)
		self.assertIs(standard.Types["string"], _operationsOf(integerType, "to_string")[0].ReturnType.Reference)

	def test_LocalBoolean(self) -> None:
		"""A type ``boolean`` declared beside the type doesn't capture the type marks of its implicit operations."""
		localBoolean = _integerType("boolean")
		integerType =  _integerType("I")
		design =       _design(Package("p", declaredItems=[localBoolean, integerType]))
		boolean =      design.Libraries["std"].Packages["standard"].Types["boolean"]

		for operation in _operationsOf(integerType, "/="):
			self.assertIs(boolean, operation.ReturnType.Reference)
			self.assertIsNot(localBoolean, operation.ReturnType.Reference)

	def test_Standard(self) -> None:
		"""Every type mark of the implicit operations of the types of ``std.standard`` and ``ieee`` is resolved."""
		design = _design(Package("p"), ieee=True)

		for library in (design.Libraries["std"], design.Libraries["ieee"]):
			for package in library.Packages.values():
				for fullType in package.Types.values():
					for operation in fullType.ImplicitOperations:
						for item in operation.ParameterItems:
							self.assertIsNotNone(item.Subtype.Reference, f"{package.Identifier}.{operation}")

						if isinstance(operation, Function):
							self.assertIsNotNone(operation.ReturnType.Reference, f"{package.Identifier}.{operation}")

	def test_Standard_VITAL(self) -> None:
		"""
		The analysis of ``std``, ``ieee`` and the VITAL packages resolves every type mark of the implicit operations.

		It raises no warning and resolves the type marks of the procedures too; no operation of ``std.standard`` and
		``std.textio`` is hidden.
		"""
		design = Design("design")
		design.LoadStdLibrary()
		design.LoadIEEELibrary()
		design.LoadVITALPackages()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		for library in design.Libraries.values():
			for package in library.Packages.values():
				for fullType in package.Types.values():
					for operation in fullType.ImplicitOperations:
						for item in operation.ParameterItems:
							self.assertIsNotNone(item.Subtype.Reference, f"{package.Identifier}.{operation}")

						if isinstance(operation, Function):
							self.assertIsNotNone(operation.ReturnType.Reference, f"{package.Identifier}.{operation}")

		for identifier in ("standard", "textio"):
			self.assertSetEqual(set(), design.Libraries["std"].Packages[identifier]._namespace.HiddenOperations)

	def test_Standard_VITAL_VHDL2019(self) -> None:
		"""
		The same with VHDL-2019: no warning, every type mark resolved; no operation of ``std.standard``, ``std.textio`` and
		``std.env`` is hidden, ``ieee.numeric_std`` hides 20 as with VHDL-2008.
		"""
		design = Design("design")
		design.LoadStdLibrary(VHDLVersion.VHDL2019)
		design.LoadIEEELibrary(VHDLVersion.VHDL2019)
		design.LoadVITALPackages()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		for library in design.Libraries.values():
			for package in library.Packages.values():
				for fullType in package.Types.values():
					for operation in fullType.ImplicitOperations:
						for item in operation.ParameterItems:
							self.assertIsNotNone(item.Subtype.Reference, f"{package.Identifier}.{operation}")

						if isinstance(operation, Function):
							self.assertIsNotNone(operation.ReturnType.Reference, f"{package.Identifier}.{operation}")

		for identifier in ("standard", "textio", "env"):
			self.assertSetEqual(set(), design.Libraries["std"].Packages[identifier]._namespace.HiddenOperations)

		self.assertEqual(20, len(design.Libraries["ieee"].Packages["numeric_std"]._namespace.HiddenOperations))

	def test_Natural(self) -> None:
		"""``TO_STRING`` of ``REAL`` takes ``DIGITS`` of subtype ``NATURAL``, ``FORMAT`` of type ``STRING``."""
		design =     _design(Package("p"))
		standard =   design.Libraries["std"].Packages["standard"]
		toStrings =  _operationsOf(standard.Types["real"], "to_string")
		withDigits = toStrings[1]
		withFormat = toStrings[2]

		self.assertIs(standard.Subtypes["natural"], withDigits.ParameterItems[1].Subtype.Reference)
		self.assertIs(standard.Types["string"], withFormat.ParameterItems[1].Subtype.Reference)

	def test_NoStdLibrary(self) -> None:
		"""Indexing the implicit operations needs library ``std``."""
		with self.assertRaises(LibraryNotFoundError) as context:
			Design("design").IndexImplicitOperations()

		self.assertEqual("Library 'std' not found in design.", str(context.exception))
		self.assertListEqual(["Call 'LoadStdLibrary()' before analyzing a design."], context.exception.__notes__)


class FileAndAccessTypes(Testcase):
	"""
	The implicit procedures of access types (``DEALLOCATE``, IEEE Std 1076-2008, 5.4.3) and the file operations of file
	types (5.5.2): ``LINE`` and ``TEXT`` of ``std.textio`` and user-defined types.
	"""

	def setUp(self) -> None:
		self._entity =   Entity("e", [_use("std.textio.all")])
		self._design =   _design(self._entity)
		self._standard = self._design.Libraries["std"].Packages["standard"]
		self._textio =   self._design.Libraries["std"].Packages["textio"]

	def test_Text(self) -> None:
		"""``TEXT`` declares the file operations; ``READ`` of ``STRING`` has ``LENGTH``; none is hidden (12.3)."""
		text =      self._textio.Types["text"]
		namespace = self._textio._namespace

		self.assertListEqual(
			["file_open", "file_open", "file_close", "read", "write", "flush", "endfile"],
			[operation.Identifier for operation in text.ImplicitOperations]
		)
		for operation in text.ImplicitOperations:
			self.assertIn(operation, namespace.ImplicitOperations[operation.NormalizedDesignator])

		self.assertEqual(3, len(_operationsOf(text, "read")[0].ParameterItems))
		self.assertSetEqual(set(), namespace.HiddenOperations)

	def test_Text_TypeMarks(self) -> None:
		"""The type marks of the file operations reference the types and the subtype ``NATURAL`` of ``std.standard``."""
		text =     self._textio.Types["text"]
		fileOpen = _operationsOf(text, "file_open")[1]
		read =     _operationsOf(text, "read")[0]

		self.assertIs(self._standard.Types["file_open_status"], fileOpen.ParameterItems[0].Subtype.Reference)
		self.assertIs(text, fileOpen.ParameterItems[1].Subtype.Reference)
		self.assertIs(self._standard.Types["string"], fileOpen.ParameterItems[2].Subtype.Reference)
		self.assertIs(self._standard.Types["file_open_kind"], fileOpen.ParameterItems[3].Subtype.Reference)
		self.assertIs(self._standard.Types["string"], read.ParameterItems[1].Subtype.Reference)
		self.assertIs(self._standard.Subtypes["natural"], read.ParameterItems[2].Subtype.Reference)
		self.assertIs(self._standard.Types["boolean"], _operationsOf(text, "endfile")[0].ReturnType.Reference)

	def test_Line(self) -> None:
		"""``LINE`` declares ``DEALLOCATE``."""
		line =       self._textio.Types["line"]
		deallocate = _operationsOf(line, "deallocate")[0]

		self.assertIsInstance(deallocate, PredefinedProcedure)
		self.assertIs(line, deallocate.ParameterItems[0].Subtype.Reference)
		self.assertIn(deallocate, self._textio._namespace.ImplicitOperations["deallocate"])

	def test_UseAll(self) -> None:
		"""``use std.textio.all;`` imports them; ``READ`` finds the implicit one of ``TEXT`` and the explicit ones."""
		text =         self._textio.Types["text"]
		readDeclared = self._entity._namespace.Lookup("read").Declarations

		for operation in (*text.ImplicitOperations, *self._textio.Types["line"].ImplicitOperations):
			self.assertIn(operation, self._entity._namespace.Lookup(operation.NormalizedDesignator).Declarations)

		for procedure in self._textio.Procedures["read"]:
			self.assertIn(procedure, readDeclared)

	def test_UserDefined(self) -> None:
		"""A user-defined access and file type: their operations are indexed and imported by a use clause."""
		accessType = AccessType("ptr", _subtypeSymbol("integer"))
		fileType =   FileType("ft", _subtypeSymbol("integer"))
		package =    Package("p", declaredItems=[accessType, fileType])
		entity =     Entity("e", [_use("work.p.all")])
		_design(package, entity)

		self.assertIn(_operationsOf(accessType, "deallocate")[0], entity._namespace.Lookup("deallocate").Declarations)
		for operation in fileType.ImplicitOperations:
			self.assertIn(operation, package._namespace.ImplicitOperations[operation.NormalizedDesignator])
			self.assertIn(operation, entity._namespace.Lookup(operation.NormalizedDesignator).Declarations)

		self.assertEqual(2, len(_operationsOf(fileType, "read")[0].ParameterItems))
		self.assertSetEqual(set(), package._namespace.HiddenOperations)

	def test_Text_VHDL2019(self) -> None:
		"""
		With VHDL-2019, ``TEXT`` declares 16 file operations; their type marks reference ``FILE_OPEN_STATE``,
		``FILE_ORIGIN_KIND`` and ``INTEGER`` of ``std.standard``; none is hidden.
		"""
		design =   Design("design")
		design.LoadStdLibrary(VHDLVersion.VHDL2019)
		design.Analyze()
		standard = design.Libraries["std"].Packages["standard"]
		textio =   design.Libraries["std"].Packages["textio"]
		text =     textio.Types["text"]
		fileSeek = _operationsOf(text, "file_seek")[0]

		self.assertEqual(16, len(text.ImplicitOperations))
		self.assertIs(standard.Types["integer"], fileSeek.ParameterItems[1].Subtype.Reference)
		self.assertIs(standard.Types["file_origin_kind"], fileSeek.ParameterItems[2].Subtype.Reference)
		self.assertIs(standard.Types["file_open_state"], _operationsOf(text, "file_state")[0].ReturnType.Reference)
		self.assertIs(standard.Types["file_open_status"], _operationsOf(text, "file_open")[2].ReturnType.Reference)
		self.assertSetEqual(set(), textio._namespace.HiddenOperations)

	def test_Env_VHDL2019(self) -> None:
		"""The access types ``DIRECTORY_ITEMS`` and ``CALL_PATH_VECTOR_PTR`` of ``std.env`` declare ``DEALLOCATE``."""
		design = Design("design")
		design.LoadStdLibrary(VHDLVersion.VHDL2019)
		design.Analyze()
		env =    design.Libraries["std"].Packages["env"]

		for identifier in ("directory_items", "call_path_vector_ptr"):
			accessType = env.Types[identifier]
			deallocate = _operationsOf(accessType, "deallocate")[0]

			self.assertIs(accessType, deallocate.ParameterItems[0].Subtype.Reference)
			self.assertIn(deallocate, env._namespace.ImplicitOperations["deallocate"])

	def test_VersionMismatch(self) -> None:
		"""
		Type marks of VHDL-2019 file operations, which the VHDL-2008 ``std.standard`` doesn't declare, are reported.

		A file type of a VHDL-2019 document analyzed with the VHDL-2008 library ``std``: the type marks of
		``FILE_SEEK``, ``FILE_TRUNCATE``, ``FILE_STATE`` and ``FILE_POSITION`` are reported.
		"""
		fileType = FileType("ft", _subtypeSymbol("integer"))
		design =   Design("design")
		design.LoadStdLibrary()
		document = Document(Path("lib.vhdl"), vhdlVersion=VHDLVersion.VHDL2019)
		document._AddDesignUnit(Package("p", declaredItems=[fileType]))
		design.AddDocument(document, design.GetLibrary("lib"))
		with WarningCollector() as collector:
			design.Analyze()

		warnings = _warningsOfType(collector, UnresolvedTypeMarkWarning)
		self.assertListEqual(
			["file_seek", "file_truncate", "file_state", "file_position"],
			[warning.Place.Identifier for warning in warnings]
		)
		self.assertEqual(
			"Type mark 'file_origin_kind' of implicit operation 'file_seek' of type 'ft' isn't declared in package "
			"'std.standard'.",
			str(warnings[0])
		)
		self.assertIsNone(_operationsOf(fileType, "file_seek")[0].ParameterItems[2].Subtype.Reference)


class Hidden(Testcase):
	"""An explicitly declared homograph hides the implicit operation in the type's region (IEEE Std 1076-2008, 12.3)."""

	def _analyze(self, left: str, right: str, *designUnits: DesignUnit) -> None:
		parameters = [
			ParameterConstantInterfaceItem(("L", ), Mode.In, _subtypeSymbol(left)),
			ParameterConstantInterfaceItem(("R", ), Mode.In, _subtypeSymbol(right))
		]
		self._type =     _integerType("I")
		self._equality = OperatorDeclaration("=", _subtypeSymbol("boolean"), parameterItems=parameters)
		self._package =  Package("p", declaredItems=[self._type, Subtype("S", _subtypeSymbol("I")), self._equality])
		_design(self._package, *designUnits)

	def test_Hidden(self) -> None:
		"""The implicit ``"="`` of ``I`` is hidden; a lookup finds the explicit one only."""
		self._analyze("I", "I")
		namespace = self._package._namespace
		implicit =  _operationsOf(self._type, "=")[0]

		self.assertSetEqual({implicit}, namespace.HiddenOperations)
		self.assertNotIn(implicit, namespace.ImplicitOperations.get("=", ()))
		self.assertIn(self._equality, namespace.Lookup("=").Declarations)
		self.assertNotIn(implicit, namespace.Lookup("=").Declarations)

	def test_Subtype(self) -> None:
		"""Parameters of a subtype of ``I`` have the base type ``I``: the same profile."""
		self._analyze("S", "I")

		self.assertSetEqual(set(_operationsOf(self._type, "=")), self._package._namespace.HiddenOperations)

	def test_OtherProfile(self) -> None:
		"""An explicit ``"="`` of another parameter type profile hides nothing."""
		self._analyze("I", "integer")
		declarations = self._package._namespace.Lookup("=").Declarations

		self.assertSetEqual(set(), self._package._namespace.HiddenOperations)
		self.assertIn(self._equality, declarations)
		self.assertIn(_operationsOf(self._type, "=")[0], declarations)

	def test_OtherDesignator(self) -> None:
		"""The implicit ``"/="`` stays visible."""
		self._analyze("I", "I")

		self.assertIn(_operationsOf(self._type, "/=")[0], self._package._namespace.Lookup("/=").Declarations)

	def test_Imported(self) -> None:
		"""A use clause imports the explicit ``"="``, but not the hidden implicit one."""
		entity = Entity("e", [_use("work.p.all")])
		self._analyze("I", "I", entity)
		declarations = entity._namespace.Lookup("=").Declarations

		self.assertIn(self._equality, declarations)
		self.assertNotIn(_operationsOf(self._type, "=")[0], declarations)

	def test_Reset(self) -> None:
		"""Resetting the analysis forgets the hidden operations; the next analysis finds them again."""
		self._analyze("I", "I")
		design = self._package.Library._parent

		design.ResetAnalysis()

		self.assertSetEqual(set(), self._package._namespace.HiddenOperations)

		design.Analyze()

		self.assertSetEqual(set(_operationsOf(self._type, "=")), self._package._namespace.HiddenOperations)

	def test_Procedure(self) -> None:
		"""An explicit ``procedure deallocate (P: inout ptr)`` hides the implicit ``DEALLOCATE`` of ``ptr``."""
		accessType = AccessType("ptr", _subtypeSymbol("integer"))
		parameter =  ParameterVariableInterfaceItem(("P", ), Mode.InOut, _subtypeSymbol("ptr"))
		deallocate = ProcedureDeclaration("deallocate", parameterItems=[parameter])
		package =    Package("p", declaredItems=[accessType, deallocate])
		_design(package)
		implicit =   _operationsOf(accessType, "deallocate")[0]

		self.assertSetEqual({implicit}, package._namespace.HiddenOperations)
		self.assertIn(deallocate, package._namespace.Lookup("deallocate").Declarations)
		self.assertNotIn(implicit, package._namespace.Lookup("deallocate").Declarations)

	def test_Procedure_Function(self) -> None:
		"""An explicit function ``deallocate`` of the same parameter type profile is no homograph of the procedure."""
		accessType = AccessType("ptr", _subtypeSymbol("integer"))
		parameter =  ParameterConstantInterfaceItem(("P", ), Mode.In, _subtypeSymbol("ptr"))
		deallocate = FunctionDeclaration("deallocate", _subtypeSymbol("boolean"), parameterItems=[parameter])
		package =    Package("p", declaredItems=[accessType, deallocate])
		_design(package)

		self.assertSetEqual(set(), package._namespace.HiddenOperations)
		self.assertIn(_operationsOf(accessType, "deallocate")[0], package._namespace.Lookup("deallocate").Declarations)

	def test_Constant(self) -> None:
		"""``type I is range 0 to 9; constant minimum : integer := 1;``: a homograph, which isn't overloadable, hides.

		It's reported once (GHDL and nvc reject it). A use clause imports the constant, but not the hidden operations.
		"""
		integerType = _integerType("I")
		constant =    _constant("minimum", "integer")
		package =     Package("p", declaredItems=[integerType, constant])
		entity =      Entity("e", [_use("work.p.all")])
		design =      _design(package, entity, analyze=False)

		with WarningCollector() as collector:
			design.Analyze()

		duplicates = _warningsOfType(collector, DuplicateDeclarationWarning)
		self.assertEqual(1, len(duplicates))
		self.assertEqual("Identifier 'minimum' is already used for a declaration in 'p'.", str(duplicates[0]))
		self.assertIs(constant, duplicates[0].Element)
		self.assertIn(duplicates[0].Existing, _operationsOf(integerType, "minimum"))
		self.assertEqual(1, len(collector.Warnings))
		self.assertSetEqual(set(_operationsOf(integerType, "minimum")), package._namespace.HiddenOperations)
		self.assertTupleEqual((constant, ), package._namespace.Lookup("minimum").Declarations)
		importedElements = [imported.Element for imported in entity._namespace.Imports["minimum"]]
		self.assertIn(constant, importedElements)
		for operation in _operationsOf(integerType, "minimum"):
			self.assertNotIn(operation, importedElements)

	def test_Constant_Preceded(self) -> None:
		"""``constant minimum : integer := 1; type I is range 0 to 9;``: hidden and reported regardless of the order."""
		integerType = _integerType("I")
		package =     Package("p", declaredItems=[_constant("minimum", "integer"), integerType])
		design =      _design(package, analyze=False)

		with WarningCollector() as collector:
			design.Analyze()

		self.assertEqual(1, len(_warningsOfType(collector, DuplicateDeclarationWarning)))
		self.assertSetEqual(set(_operationsOf(integerType, "minimum")), package._namespace.HiddenOperations)

	def test_NumericStd(self) -> None:
		"""``ieee.numeric_std`` declares ``"="`` of ``unresolved_unsigned``: the implicit one isn't imported."""
		library =    LibraryClause([LibraryReferenceSymbol(SimpleName("ieee"))])
		entity =     Entity("e", [library, _use("ieee.numeric_std.all")])
		design =     _design(entity, ieee=True)
		numericStd = design.Libraries["ieee"].Packages["numeric_std"]
		unsigned =   numericStd.Types["unresolved_unsigned"]
		implicit =   [operation for operation in unsigned.ImplicitOperations if operation.NormalizedDesignator == "="]

		self.assertEqual(1, len(implicit))
		self.assertIn(implicit[0], numericStd._namespace.HiddenOperations)
		self.assertNotIn(implicit[0], entity._namespace.Lookup("=").Declarations)


class Instantiated(Testcase):
	"""The implicit operations of the types declared in a package instantiation, found by an expanded name."""

	def _analyze(self, *hiding: str) -> None:
		"""
		A generic package with an integer type (shared) and an array type of the generic type (copied), instantiated for
		``integer``; ``hiding`` names the types, for which the package declares ``"="``.
		"""
		equalities = [OperatorDeclaration("=", _subtypeSymbol("boolean"), parameterItems=[
			ParameterConstantInterfaceItem(("L", ), Mode.In, _subtypeSymbol(typeName)),
			ParameterConstantInterfaceItem(("R", ), Mode.In, _subtypeSymbol(typeName))
		]) for typeName in hiding]

		self._type =    _integerType("I")
		self._array =   ArrayType("A", [_subtypeSymbol("natural")], _subtypeSymbol("GT"))
		self._package = Package(
			"gp",
			genericItems=[GenericTypeInterfaceItem("GT")],
			declaredItems=[self._type, self._array, *equalities]
		)
		self._instantiation = PackageInstantiation(
			"p",
			PackageReferenceSymbol(SelectedName("gp", SimpleName("work"))),
			genericAssociationItems=[
				GenericAssociationItem(SimpleName("GT"), SimpleObjectOrFunctionCallSymbol(SimpleName("integer")))
			]
		)
		self._constant = _constant("K", "integer")
		self._entity =   Entity("e", [_use("work.p.all")], declaredItems=[self._constant])
		self._design =   _design(self._package, self._instantiation, self._entity)
		self._copy =     self._instantiation.Copies[self._array]

	def test_SharedType(self) -> None:
		self._analyze()

		for designator in ("=", "+", "to_string"):
			with self.subTest(designator=designator):
				operations = _operationsOf(self._type, designator)
				members =    self._instantiation.FindMemberDeclarations(designator)

				self.assertGreater(len(operations), 0)
				for operation in operations:
					self.assertIn(operation, members)

	def test_CopiedType(self) -> None:
		"""A type depending on a generic: the operations of its copy, not those of the generic package's type."""
		self._analyze()

		members = self._instantiation.FindMemberDeclarations("=")

		self.assertIn(_operationsOf(self._copy, "=")[0], members)
		self.assertNotIn(_operationsOf(self._array, "=")[0], members)
		self.assertIn(_operationsOf(self._array, "=")[0], self._package.FindMemberDeclarations("="))

	def test_ExpandedName(self) -> None:
		"""The name ``work.p."="`` denotes the operators of both types."""
		self._analyze()
		name =   SelectedName('"="', SelectedName("p", SimpleName("work")))
		symbol = SimpleSubtypeSymbol(name)

		with WarningCollector() as warnings:
			declarations = self._entity.LookupName(self._constant, symbol, name, UnresolvedNameWarning)

		self.assertListEqual([], warnings.Warnings)
		self.assertSetEqual(
			{_operationsOf(self._type, "=")[0], _operationsOf(self._copy, "=")[0]},
			set(declarations)
		)

	def test_Hidden(self) -> None:
		"""An explicitly declared ``"="`` hides the implicit one, for a shared and a copied type, also from a use clause."""
		self._analyze("I", "A")

		for fullType in (self._type, self._copy):
			with self.subTest(type=fullType.Identifier):
				implicit = _operationsOf(fullType, "=")[0]

				self.assertNotIn(implicit, self._instantiation.FindMemberDeclarations("="))
				self.assertNotIn(implicit, self._entity._namespace.Lookup("=").Declarations)

		self.assertEqual(2, len(self._instantiation.FindMemberDeclarations("=")))

	def test_Reset(self) -> None:
		"""The next analysis indexes the operations of the types' new copies."""
		self._analyze()
		copy = self._copy

		self._design.ResetAnalysis()
		self._design.Analyze()

		members = self._instantiation.FindMemberDeclarations("=")
		self.assertIsNot(copy, self._instantiation.Copies[self._array])
		self.assertSetEqual(
			{_operationsOf(self._type, "=")[0], _operationsOf(self._instantiation.Copies[self._array], "=")[0]},
			set(members)
		)


class RangeRecords(Testcase):
	"""
	The range record a scalar type declaration defines since VHDL-2019 (IEEE Std 1076-2019, 5.3.3.2).

	Its element ``Direction`` references ``std.standard.DIRECTION``. Its visibility:
	:mod:`tests.unit.Visibility.RangeRecords`.
	"""

	def setUp(self) -> None:
		self._type =    _integerType("I")
		self._package = Package("p", declaredItems=[self._type])

	def test_VHDL2008(self) -> None:
		"""A type of a VHDL-2008 document has no range record."""
		_design(self._package)

		self.assertIsNone(self._type.RangeRecord)

	def test_Declared(self) -> None:
		"""``type I is range 0 to 9;`` defines ``I_range_record``: ``Left`` and ``Right`` of ``I``, ``Direction``."""
		design =      _design(self._package, vhdlVersion=VHDLVersion.VHDL2019)
		standard =    design.Libraries["std"].Packages["standard"]
		rangeRecord = self._type.RangeRecord

		self.assertEqual("I_range_record", rangeRecord.Identifier)
		self.assertIs(self._type, rangeRecord.Parent)
		for element in rangeRecord.Elements[:2]:
			self.assertIs(self._type, element.Subtype.Reference)

		self.assertIs(standard.Types["direction"], rangeRecord.Elements[2].Subtype.Reference)
		self.assertListEqual(
			["=", "/=", "to_string"],
			[operation.Identifier for operation in rangeRecord.ImplicitOperations]
		)
		for operation in rangeRecord.ImplicitOperations:
			self.assertIsNotNone(operation.ReturnType.Reference, str(operation))

	def test_TypeKinds(self) -> None:
		"""An enumerated and a physical type define their range records too, a subtype doesn't."""
		enumeration = _enumeration("E", "a", "b")
		distance =    _distance()
		subtype =     Subtype("S", _subtypeSymbol("integer"))
		_design(Package("p", declaredItems=[enumeration, distance, subtype]), vhdlVersion=VHDLVersion.VHDL2019)

		self.assertIs(enumeration, enumeration.RangeRecord.Elements[0].Subtype.Reference)
		self.assertIs(distance, distance.RangeRecord.Elements[0].Subtype.Reference)
		self.assertNotHasAttr(subtype, "RangeRecord")

	def test_Reset(self) -> None:
		"""
		Resetting the analysis forgets the range record of a user type and its operations; ``std.standard`` keeps its
		range records.
		"""
		design =      _design(self._package, vhdlVersion=VHDLVersion.VHDL2019)
		integer =     design.Libraries["std"].Packages["standard"].Types["integer"]
		rangeRecord = self._type.RangeRecord
		operations =  rangeRecord.ImplicitOperations
		standard =    integer.RangeRecord
		direction =   standard.Elements[2].Subtype.Reference

		design.ResetAnalysis()

		self.assertIsNone(self._type._rangeRecord)
		self.assertIs(direction, standard.Elements[2].Subtype.Reference)

		design.Analyze()

		self.assertIsNot(rangeRecord, self._type.RangeRecord)
		self.assertIs(direction, self._type.RangeRecord.Elements[2].Subtype.Reference)
		self.assertIn(self._type.RangeRecord.ImplicitOperations[0], self._package._namespace.ImplicitOperations["="])
		self.assertNotIn(operations[0], self._package._namespace.ImplicitOperations["="])
		self.assertIs(standard, integer.RangeRecord)

	def test_StandardVHDL2008(self) -> None:
		"""A VHDL-2019 document with ``std.standard`` of VHDL-2008: ``Direction`` isn't resolved, which is reported."""
		design =   Design("design")
		design.LoadStdLibrary()
		document = Document(Path("lib.vhdl"), vhdlVersion=VHDLVersion.VHDL2019)
		document._AddDesignUnit(self._package)
		design.AddDocument(document, design.GetLibrary("lib"))
		with WarningCollector() as collector:
			design.Analyze()

		warnings = _warningsOfType(collector, UnresolvedTypeMarkWarning)
		self.assertEqual(1, len(warnings))
		self.assertEqual(
			"Type mark 'direction' of range record 'I_range_record' isn't declared in 'std.standard'.",
			str(warnings[0])
		)
		self.assertIs(self._type.RangeRecord.Elements[2].Subtype, warnings[0].Symbol)
		self.assertIsNone(warnings[0].Symbol.Reference)

	def test_Standard_VITAL_VHDL2019(self) -> None:
		"""The 35 scalar types of ``std`` and ``ieee`` with VITAL have range records with resolved type marks."""
		design = Design("design")
		design.LoadStdLibrary(VHDLVersion.VHDL2019)
		design.LoadIEEELibrary(VHDLVersion.VHDL2019)
		design.LoadVITALPackages()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		count = 0
		for library in design.Libraries.values():
			for package in library.Packages.values():
				for fullType in package.Types.values():
					if isinstance(fullType, ScalarType):
						count += 1
						name =        f"{package.Identifier}.{fullType.Identifier}"
						rangeRecord = fullType.RangeRecord
						self.assertIn(rangeRecord.ImplicitOperations[0], package._namespace.ImplicitOperations["="], name)
						for element in rangeRecord.Elements:
							self.assertIsNotNone(element.Subtype.Reference, name)

		self.assertEqual(35, count)
