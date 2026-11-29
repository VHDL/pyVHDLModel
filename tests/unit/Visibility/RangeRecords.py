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
Range records in namespaces (VHDL-2019): the implicit declaration ``<type>_range_record`` of a scalar type, its
visibility by name and by use clauses, and its implicit operations.

The expected results follow nvc's verdicts (``nvc --std=2019 -a``) for the same VHDL code, except where noted.
"""
from pyTooling.Testing      import Testcase
from pyTooling.Warning      import WarningCollector

from pyVHDLModel            import VHDLVersion
from pyVHDLModel.Base       import Mode
from pyVHDLModel.DesignUnit import Entity, Package
from pyVHDLModel.Exception  import UnresolvedTypeMarkWarning
from pyVHDLModel.Expression import IntegerLiteral
from pyVHDLModel.Interface  import ParameterConstantInterfaceItem
from pyVHDLModel.Name       import AttributeName, SelectedName, SimpleName
from pyVHDLModel.Object     import Constant
from pyVHDLModel.Subprogram import Operator, PredefinedOperation
from pyVHDLModel.Symbol     import SimpleSubtypeSymbol
from pyVHDLModel.Type       import ScalarType, Subtype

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


class Declared(Testcase):
	"""``type T is (a, b);`` declares ``T_range_record`` right after ``T`` (IEEE Std 1076-2019, 5.3.3.2, 16.3)."""

	def setUp(self) -> None:
		self._type = _enumeration("T", "a", "b")

	def test_Namespace(self) -> None:
		"""The range record is an implicit declaration of the package, no declared item."""
		package = Package("p", declaredItems=[self._type])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)
		rangeRecord = self._type.RangeRecord

		self.assertListEqual([rangeRecord], package._namespace.ImplicitDeclarations["t_range_record"])
		self.assertTupleEqual((rangeRecord, ), package._namespace.Lookup("t_range_record").Declarations)
		self.assertTupleEqual((rangeRecord, ), package._namespace.FindDeclarations("t_range_record"))
		self.assertNotIn(rangeRecord, package.DeclaredItems)
		self.assertNotIn("t_range_record", package.Types)

	def test_ImplicitDeclarations(self) -> None:
		"""The range record follows the enumeration literals."""
		package = Package("p", declaredItems=[self._type])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)

		self.assertListEqual(
			[*self._type.Literals, self._type.RangeRecord],
			list(self._type.IterateImplicitDeclarations())
		)
		self.assertEqual("t_range_record", self._type.RangeRecord.NormalizedDesignator)

	def test_VHDL2008(self) -> None:
		"""VHDL-2008 has no range records: the name isn't declared."""
		package = Package("p", declaredItems=[self._type])
		_design(package)

		self.assertNotIn("t_range_record", package._namespace.ImplicitDeclarations)
		self.assertFalse(package._namespace.Lookup("t_range_record").IsVisible)
		self.assertListEqual(self._type.Literals, list(self._type.IterateImplicitDeclarations()))

	def test_TypeMark(self) -> None:
		"""``constant C : T_range_record;`` references the range record."""
		constant = _constant("C", "T_range_record")
		_design(Package("p", declaredItems=[self._type, constant]), vhdlVersion=VHDLVersion.VHDL2019)

		self.assertIs(self._type.RangeRecord, constant.Subtype.Reference)

	def test_Position(self) -> None:
		"""
		``constant C0 : T_range_record;`` before ``T`` doesn't see the range record; ``C1`` after ``T`` does.

		nvc 1.23.1 doesn't make the range record visible in the type's region at all, not even ``T'range'record``.
		"""
		before =  _constant("C0", "T_range_record")
		after =   _constant("C1", "T_range_record")
		package = Package("p", declaredItems=[before, self._type, after])
		design =  _design(package, analyze=False, vhdlVersion=VHDLVersion.VHDL2019)
		with WarningCollector() as collector:
			design.Analyze()

		warnings = _warningsOfType(collector, UnresolvedTypeMarkWarning)
		self.assertEqual(1, len(warnings))
		self.assertIs(before.Subtype, warnings[0].Symbol)
		self.assertIsNone(before.Subtype.Reference)
		self.assertIs(self._type.RangeRecord, after.Subtype.Reference)

	def test_Attribute(self) -> None:
		"""``T'range'record`` and ``T'reverse_range'record`` denote the range record ``T_range_record`` names."""
		constant = _constant("C", "T_range_record")
		subtypes = [
			Subtype(f"R{index}", SimpleSubtypeSymbol(AttributeName("record", AttributeName(attribute, SimpleName("T")))))
			for index, attribute in enumerate(("range", "reverse_range"))
		]
		_design(Package("p", declaredItems=[self._type, constant, *subtypes]), vhdlVersion=VHDLVersion.VHDL2019)

		for subtype in subtypes:
			self.assertIs(constant.Subtype.Reference, subtype.Type.Reference)

	def test_Subtype(self) -> None:
		"""``subtype S is T;`` shares the range record of ``T``: ``S_range_record`` isn't declared."""
		subtype = Subtype("S", _subtypeSymbol("T"))
		package = Package("p", declaredItems=[self._type, subtype])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)

		self.assertNotHasAttr(subtype, "RangeRecord")
		self.assertFalse(package._namespace.Lookup("s_range_record").IsVisible)

	def test_RemoveType(self) -> None:
		"""Removing the type removes its range record and the record's operations from the namespace."""
		package = Package("p", declaredItems=[self._type])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)
		rangeRecord = self._type.RangeRecord

		package.RemoveDeclaredItem(self._type)

		self.assertNotIn("t_range_record", package._namespace.ImplicitDeclarations)
		for operations in package._namespace.ImplicitOperations.values():
			for operation in operations:
				self.assertIsNot(rangeRecord, operation.Parent)


class UseClauses(Testcase):
	"""A use clause and the range record ``T_range_record`` (IEEE Std 1076-2019, 12.4)."""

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
		"""``use work.p.all;`` makes the range record and its implicit operations visible."""
		entity = self._entity("work.p.all")

		self.assertTupleEqual((self._type.RangeRecord, ), entity._namespace.Lookup("t_range_record").Declarations)
		self._assertOperationsImported(entity)

	def test_Type(self) -> None:
		"""
		``use work.p.T;`` doesn't make the range record visible by its name, but imports its implicit operations.

		nvc 1.23.1 imports neither.
		"""
		entity = self._entity("work.p.T")

		self.assertFalse(entity._namespace.Lookup("t_range_record").IsVisible)
		self._assertOperationsImported(entity)

	def test_Subtype(self) -> None:
		"""``use work.p.S;`` imports the implicit operations of the range record of the base type ``T``."""
		entity = self._entity("work.p.S")

		self.assertFalse(entity._namespace.Lookup("t_range_record").IsVisible)
		self._assertOperationsImported(entity)

	def test_RangeRecord(self) -> None:
		"""``use work.p.T_range_record;`` makes the range record and its implicit operations visible."""
		entity = self._entity("work.p.T_range_record")

		self.assertTupleEqual((self._type.RangeRecord, ), entity._namespace.Lookup("t_range_record").Declarations)
		self.assertFalse(entity._namespace.Lookup("t").IsVisible)
		self._assertOperationsImported(entity)

	def test_ExpandedName(self) -> None:
		"""``constant C : work.p.T_range_record;`` without a use clause."""
		self._type = _enumeration("T", "a", "b")
		typeMark =   SimpleSubtypeSymbol(SelectedName("T_range_record", SelectedName("p", SimpleName("work"))))
		entity =     Entity("e", declaredItems=[Constant(("C", ), typeMark, IntegerLiteral(1))])
		_design(Package("p", declaredItems=[self._type]), entity, vhdlVersion=VHDLVersion.VHDL2019)

		self.assertIs(self._type.RangeRecord, typeMark.Reference)


class Operations(Testcase):
	"""The implicit operations of a range record are indexed in the region of its scalar type."""

	def setUp(self) -> None:
		self._type = _enumeration("T", "a", "b")

	def test_Indexed(self) -> None:
		"""The namespace of the package holds the operations of ``T`` and of ``T_range_record``."""
		package = Package("p", declaredItems=[self._type])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)

		for designator in ("=", "/=", "to_string"):
			self.assertIn(_operationOf(self._type, designator), package._namespace.ImplicitOperations[designator])
			self.assertIn(_operationOf(self._type, designator), package._namespace.Lookup(designator).Declarations)

	def test_Position(self) -> None:
		"""The operations of the range record are visible after ``T``, like the record."""
		before =  _constant("C0", "integer")
		after =   _constant("C1", "integer")
		package = Package("p", declaredItems=[before, self._type, after])
		_design(package, vhdlVersion=VHDLVersion.VHDL2019)
		equality = _operationOf(self._type, "=")

		self.assertNotIn(equality, package._namespace.Lookup("=", before).Declarations)
		self.assertIn(equality, package._namespace.Lookup("=", after).Declarations)

	def test_Hidden(self) -> None:
		"""An explicit ``"="`` of ``T_range_record`` hides the implicit one, also from a use clause."""
		parameters = [
			ParameterConstantInterfaceItem((identifier, ), Mode.In, _subtypeSymbol("T_range_record"))
			for identifier in ("L", "R")
		]
		equality = Operator("=", _subtypeSymbol("boolean"), parameterItems=parameters)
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
		"""The implicit ``use std.standard.all;`` makes ``integer_range_record`` and its operations visible."""
		entity =   Entity("e")
		design =   _design(entity, vhdlVersion=VHDLVersion.VHDL2019)
		integer =  design.Libraries["std"].Packages["standard"].Types["integer"]
		equality = _operationOf(integer, "=")

		self.assertTupleEqual((integer.RangeRecord, ), entity._namespace.Lookup("integer_range_record").Declarations)
		self.assertIn(equality, entity._namespace.Lookup("=").Declarations)

	def test_Natural(self) -> None:
		"""The subtype ``natural`` has no range record of its own."""
		entity = Entity("e")
		_design(entity, vhdlVersion=VHDLVersion.VHDL2019)

		self.assertFalse(entity._namespace.Lookup("natural_range_record").IsVisible)

	def test_AnonymousTypes(self) -> None:
		"""
		``universal_integer_range_record`` and ``universal_real_range_record`` are visible, by the implicit use clause and
		by an expanded name, although no name denotes their anonymous types.
		"""
		entity =   Entity("e")
		design =   _design(entity, vhdlVersion=VHDLVersion.VHDL2019)
		standard = design.Libraries["std"].Packages["standard"]
		for identifier, anonymousType in standard.AnonymousTypes.items():
			rangeRecord = anonymousType.RangeRecord

			self.assertTupleEqual((rangeRecord, ), entity._namespace.Lookup(f"{identifier}_range_record").Declarations)
			self.assertTupleEqual((rangeRecord, ), standard._namespace.FindDeclarations(f"{identifier}_range_record"))
			self.assertIn(_operationOf(anonymousType, "="), entity._namespace.Lookup("=").Declarations)
			self.assertFalse(entity._namespace.Lookup(identifier).IsVisible)
