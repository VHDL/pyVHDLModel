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
Range records in namespaces (VHDL-2019): no name denotes the range record of a scalar type, the attribute ``'RECORD``
does; its implicit operations are visible with the type.

The expected results follow nvc's verdicts (``nvc --std=2019 -a``) for the same VHDL code, except where noted.
"""
from pyTooling.Testing      import Testcase
from pyTooling.Warning      import WarningCollector

from pyVHDLModel            import VHDLVersion
from pyVHDLModel.Base       import Mode
from pyVHDLModel.DesignUnit import Entity, Package
from pyVHDLModel.Exception  import UnresolvedNameWarning, UnresolvedTypeMarkWarning
from pyVHDLModel.Expression import IntegerLiteral
from pyVHDLModel.Interface  import ParameterConstantInterfaceItem
from pyVHDLModel.Name       import AttributeName, SelectedName, SimpleName
from pyVHDLModel.Object     import Constant
from pyVHDLModel.Subprogram import OperatorDeclaration, PredefinedOperation
from pyVHDLModel.Symbol     import SimpleSubtypeSymbol
from pyVHDLModel.Type       import RecordType, RecordTypeElement, ScalarType, Subtype

from tests.unit             import _subtypeSymbol, _warningsOfType
from tests.unit.Visibility  import _constant, _design, _enumeration, _use


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _operationOf(fullType: ScalarType, designator: str) -> PredefinedOperation:
	"""The implicit operation of the range record of a type with one designator."""
	for operation in fullType.RangeRecord.ImplicitOperations:
		if operation.NormalizedDesignator == designator:
			return operation


def _rangeRecordMark(typeName: str, attribute: str = "range") -> SimpleSubtypeSymbol:
	"""The type mark ``T'range'record`` (or ``T'reverse_range'record``)."""
	return SimpleSubtypeSymbol(AttributeName("record", AttributeName(attribute, SimpleName(typeName))))


class Unnamed(Testcase):
	"""``type T is (a, b);`` defines a range record, which no name denotes (IEEE Std 1076-2019, 5.3.3.2)."""

	def setUp(self) -> None:
		self._type = _enumeration("T", "a", "b")

	def test_Namespace(self) -> None:
		"""The range record is neither a declared item nor an implicit declaration of the package."""
		package = Package("p", declaredItems=[self._type])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)

		self.assertIsNotNone(self._type.RangeRecord)
		self.assertListEqual(self._type.Literals, list(self._type.IterateImplicitDeclarations()))
		self.assertNotIn("t_range_record", package._namespace.ImplicitDeclarations)
		self.assertFalse(package._namespace.Lookup("t_range_record").IsVisible)
		self.assertTupleEqual((), package._namespace.FindDeclarations("t_range_record"))
		self.assertNotIn(self._type.RangeRecord, package.DeclaredItems)
		self.assertNotIn("t_range_record", package.Types)

	def test_TypeMark(self) -> None:
		"""``constant C : T_range_record;`` doesn't resolve, which is reported (GHDL and nvc reject it too)."""
		constant = _constant("C", "T_range_record")
		design =   _design(
			Package("p", declaredItems=[self._type, constant]), analyze=False, vhdlVersion=VHDLVersion.VHDL2019
		)
		with WarningCollector() as collector:
			design.Analyze()

		warnings = _warningsOfType(collector, UnresolvedTypeMarkWarning)
		self.assertEqual(1, len(warnings))
		self.assertEqual("Type mark 'T_range_record' not found in: p.", str(warnings[0]))
		self.assertIs(constant.Subtype, warnings[0].Symbol)
		self.assertIsNone(constant.Subtype.Reference)

	def test_Attribute(self) -> None:
		"""``T'range'record`` and ``T'reverse_range'record`` denote the range record."""
		subtypes = [
			Subtype(f"R{index}", _rangeRecordMark("T", attribute))
			for index, attribute in enumerate(("range", "reverse_range"))
		]
		_design(Package("p", declaredItems=[self._type, *subtypes]), vhdlVersion=VHDLVersion.VHDL2019)

		for subtype in subtypes:
			self.assertIs(self._type.RangeRecord, subtype.Type.Reference)

	def test_UserRecord(self) -> None:
		"""
		``type T_range_record is record ...`` beside ``type T`` is accepted (GHDL, nvc): ``T_range_record`` denotes it,
		``T'range'record`` the range record.
		"""
		record =   RecordType("T_range_record", [RecordTypeElement(("l", ), _subtypeSymbol("integer"))])
		constant = _constant("C", "T_range_record")
		subtype =  Subtype("R", _rangeRecordMark("T"))
		package =  Package("p", declaredItems=[self._type, record, constant, subtype])
		entity =   Entity("e", [_use("work.p.all")])
		design =   _design(package, entity, analyze=False, vhdlVersion=VHDLVersion.VHDL2019)
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		self.assertIs(record, constant.Subtype.Reference)
		self.assertIs(self._type.RangeRecord, subtype.Type.Reference)
		self.assertTupleEqual((record, ), entity._namespace.Lookup("t_range_record").Declarations)

	def test_RemoveType(self) -> None:
		"""Removing the type removes the implicit operations of its range record from the namespace."""
		package = Package("p", declaredItems=[self._type])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)
		equality = _operationOf(self._type, "=")

		self.assertIn(equality, package._namespace.ImplicitOperations["="])

		package.RemoveDeclaredItem(self._type)

		for operations in package._namespace.ImplicitOperations.values():
			for operation in operations:
				self.assertIsNot(self._type.RangeRecord, operation.Parent)


class UseClauses(Testcase):
	"""A use clause and the range record of ``T`` (IEEE Std 1076-2019, 12.4)."""

	def _entity(self, *selectedNames: str) -> Entity:
		"""An entity with a use clause; the package ``p`` declares ``T`` and ``subtype S is T;``."""
		self._type = _enumeration("T", "a", "b")
		package =    Package("p", declaredItems=[self._type, Subtype("S", _subtypeSymbol("T"))])
		entity =     Entity("e", [_use(*selectedNames)])
		_design(package, entity, vhdlVersion=VHDLVersion.VHDL2019)

		return entity

	def _assertOperationsImported(self, entity: Entity) -> None:
		"""The implicit operations of the range record are visible in the entity."""
		for designator in ("=", "/=", "to_string"):
			self.assertIn(_operationOf(self._type, designator), entity._namespace.Lookup(designator).Declarations)

	def test_All(self) -> None:
		"""``use work.p.all;`` makes the implicit operations of the range record visible, but no name of it."""
		entity = self._entity("work.p.all")

		self.assertFalse(entity._namespace.Lookup("t_range_record").IsVisible)
		self._assertOperationsImported(entity)

	def test_Type(self) -> None:
		"""
		``use work.p.T;`` imports the implicit operations of the range record.

		nvc 1.23.1 doesn't import them.
		"""
		entity = self._entity("work.p.T")

		self._assertOperationsImported(entity)

	def test_Subtype(self) -> None:
		"""``use work.p.S;`` imports the implicit operations of the range record of the base type ``T``."""
		entity = self._entity("work.p.S")

		self._assertOperationsImported(entity)

	def test_RangeRecord(self) -> None:
		"""``use work.p.T_range_record;`` names no declaration of the package, which is reported."""
		self._type = _enumeration("T", "a", "b")
		entity =     Entity("e", [_use("work.p.T_range_record")])
		design =     _design(
			Package("p", declaredItems=[self._type]), entity, analyze=False, vhdlVersion=VHDLVersion.VHDL2019
		)
		with WarningCollector() as collector:
			design.Analyze()

		warnings = _warningsOfType(collector, UnresolvedNameWarning)
		self.assertEqual(1, len(warnings))
		self.assertEqual("Package 'p' has no declaration 'T_range_record'.", str(warnings[0]))
		self.assertFalse(entity._namespace.Lookup("t_range_record").IsVisible)
		self.assertNotIn(_operationOf(self._type, "to_string"), entity._namespace.Lookup("to_string").Declarations)

	def test_ExpandedName(self) -> None:
		"""``constant C : work.p.T_range_record;`` doesn't resolve, which is reported."""
		self._type = _enumeration("T", "a", "b")
		typeMark =   SimpleSubtypeSymbol(SelectedName("T_range_record", SelectedName("p", SimpleName("work"))))
		entity =     Entity("e", declaredItems=[Constant(("C", ), typeMark, IntegerLiteral(1))])
		design =     _design(
			Package("p", declaredItems=[self._type]), entity, analyze=False, vhdlVersion=VHDLVersion.VHDL2019
		)
		with WarningCollector() as collector:
			design.Analyze()

		warnings = _warningsOfType(collector, UnresolvedTypeMarkWarning)
		self.assertEqual(1, len(warnings))
		self.assertIs(typeMark, warnings[0].Symbol)
		self.assertIsNone(typeMark.Reference)


class Operations(Testcase):
	"""The implicit operations of a range record are indexed in the region of its scalar type."""

	def setUp(self) -> None:
		self._type = _enumeration("T", "a", "b")

	def test_Indexed(self) -> None:
		"""The namespace of the package holds the operations of ``T`` and of its range record."""
		package = Package("p", declaredItems=[self._type])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)

		for designator in ("=", "/=", "to_string"):
			self.assertIn(_operationOf(self._type, designator), package._namespace.ImplicitOperations[designator])
			self.assertIn(_operationOf(self._type, designator), package._namespace.Lookup(designator).Declarations)

	def test_Position(self) -> None:
		"""The operations of the range record are visible after ``T``."""
		before =  _constant("C0", "integer")
		after =   _constant("C1", "integer")
		package = Package("p", declaredItems=[before, self._type, after])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)
		equality = _operationOf(self._type, "=")

		self.assertNotIn(equality, package._namespace.Lookup("=", before).Declarations)
		self.assertIn(equality, package._namespace.Lookup("=", after).Declarations)

	def test_Hidden(self) -> None:
		"""An explicit ``"="`` of ``T'range'record`` hides the implicit one, also from a use clause."""
		parameters = [
			ParameterConstantInterfaceItem((identifier, ), Mode.In, _rangeRecordMark("T"))
			for identifier in ("L", "R")
		]
		equality = OperatorDeclaration("=", _subtypeSymbol("boolean"), parameterItems=parameters)
		package =  Package("p", declaredItems=[self._type, equality])
		entity =   Entity("e", [_use("work.p.all")])
		_design(package, entity, vhdlVersion=VHDLVersion.VHDL2019)
		implicit = _operationOf(self._type, "=")

		self.assertIn(implicit, package._namespace.HiddenOperations)
		self.assertNotIn(implicit, package._namespace.Lookup("=").Declarations)
		self.assertIn(equality, entity._namespace.Lookup("=").Declarations)
		self.assertNotIn(implicit, entity._namespace.Lookup("=").Declarations)


class Standard(Testcase):
	"""The range records of ``std.standard`` (IEEE Std 1076-2019, 16.3)."""

	def test_ImplicitUse(self) -> None:
		"""The implicit ``use std.standard.all;`` makes the operations of the range record of ``integer`` visible."""
		entity =   Entity("e")
		design =   _design(entity, vhdlVersion=VHDLVersion.VHDL2019)
		integer =  design.Libraries["std"].Packages["standard"].Types["integer"]

		self.assertFalse(entity._namespace.Lookup("integer_range_record").IsVisible)
		for designator in ("=", "/=", "to_string"):
			self.assertIn(_operationOf(integer, designator), entity._namespace.Lookup(designator).Declarations)

	def test_AnonymousTypes(self) -> None:
		"""
		The range records of *universal_integer* and *universal_real* have no name; ``std.standard`` holds their
		operations.
		"""
		entity =   Entity("e")
		design =   _design(entity, vhdlVersion=VHDLVersion.VHDL2019)
		standard = design.Libraries["std"].Packages["standard"]
		for identifier, anonymousType in standard.AnonymousTypes.items():
			self.assertFalse(entity._namespace.Lookup(f"{identifier}_range_record").IsVisible)
			self.assertTupleEqual((), standard._namespace.FindDeclarations(f"{identifier}_range_record"))
			self.assertIn(_operationOf(anonymousType, "="), standard._namespace.ImplicitOperations["="])
