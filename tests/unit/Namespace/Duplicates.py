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
Duplicate declarations: the same identifier declared **twice in one declarative region**.

This is not hiding. VHDL rejects it as *identifier already used for a declaration*, and a declarative
region can span more than one namespace in this model - an entity and its architecture are one region,
as are a package and its body - so the check follows those links.

Overloadable declarations are exempt: several subprograms may share a name. Signatures are not compared
yet, so any two subprograms sharing a name are accepted.

The expectations below were established with the GHDL analyzer (``ghdl -a --std=08``).
"""
from pathlib import Path

from pyTooling.Warning      import CriticalWarning, UnhandledCriticalWarningError, WarningCollector
from pyTooling.Testing      import Testcase

from pyVHDLModel            import Design, Document, Library, VHDLVersion
from pyVHDLModel.Base       import Mode
from pyVHDLModel.Concurrent import ProcessStatement
from pyVHDLModel.DesignUnit import Architecture, Component, DesignUnit, Entity, Package, PackageBody
from pyVHDLModel.Exception  import DuplicateDeclarationWarning, VHDLModelCriticalWarning
from pyVHDLModel.Interface  import GenericConstantInterfaceItem, PortSimpleSignalInterfaceItem
from pyVHDLModel.Name       import SimpleName
from pyVHDLModel.Object     import Constant, Signal, Variable
from pyVHDLModel.Subprogram import FunctionDeclaration, ProcedureDeclaration
from pyVHDLModel.Symbol     import EntitySymbol, PackageSymbol, SimpleSubtypeSymbol
from pyVHDLModel.Type       import RecordType, RecordTypeElement

from tests.unit             import _signal, _subtypeSymbol, _warningsOfType
from tests.unit.Visibility  import _constant, _design, _distance, _enumeration, _function


if __name__ == "__main__":
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)



class OneDeclarativePart(Testcase):
	"""Two declarations in the same declarative part."""

	def test_TwoSignalsWithTheSameName(self) -> None:
		items = [_signal("s", "natural"), _signal("s", "natural")]
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=items)

		with WarningCollector() as collector:
			architecture.IndexDeclaredItems()

		self.assertEqual(1, len(_warningsOfType(collector, DuplicateDeclarationWarning)))

	def test_WarningFields(self) -> None:
		"""The warning carries the identifier, the namespace and both declarations."""
		items = [_signal("s", "natural"), _signal("S", "natural")]
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=items)

		with WarningCollector() as collector:
			architecture.IndexDeclaredItems()

		warning = _warningsOfType(collector, DuplicateDeclarationWarning)[0]
		self.assertEqual("S", warning.Identifier)
		self.assertEqual("s", warning.NormalizedIdentifier)
		self.assertIs(architecture._namespace, warning.Namespace)
		self.assertIs(items[0], warning.Existing)
		self.assertIs(items[1], warning.Element)

	def test_WarningFields_MessageOnly(self) -> None:
		warning = DuplicateDeclarationWarning("Identifier is already used for a declaration.")

		self.assertIsNone(warning.Identifier)
		self.assertIsNone(warning.NormalizedIdentifier)
		self.assertIsNone(warning.Namespace)
		self.assertIsNone(warning.Element)
		self.assertIsNone(warning.Existing)

	def test_Critical(self) -> None:
		"""A duplicate declaration is a critical warning."""
		warning = DuplicateDeclarationWarning("Identifier is already used for a declaration.")

		self.assertIsInstance(warning, VHDLModelCriticalWarning)
		self.assertIsInstance(warning, CriticalWarning)

	def test_WithoutCollector(self) -> None:
		"""Without a collector, a duplicate declaration raises, caused by the warning."""
		items = [_signal("s", "natural"), _signal("s", "natural")]
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=items)

		with self.assertRaises(UnhandledCriticalWarningError) as context:
			architecture.IndexDeclaredItems()

		self.assertIsInstance(context.exception.__cause__, DuplicateDeclarationWarning)

	def test_SignalAndConstantWithTheSameName(self) -> None:
		"""Different kinds still collide - VHDL keys on the identifier, not the kind."""
		items = [_signal("s", "natural"), Constant(["s"], _subtypeSymbol("bit"))]
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=items)

		with WarningCollector() as collector:
			architecture.IndexDeclaredItems()

		self.assertEqual(1, len(_warningsOfType(collector, DuplicateDeclarationWarning)))

	def test_DistinctNamesAreAccepted(self) -> None:
		items = [_signal("a", "natural"), _signal("b", "natural")]
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=items)

		with WarningCollector() as collector:
			architecture.IndexDeclaredItems()

		self.assertEqual(0, len(_warningsOfType(collector, DuplicateDeclarationWarning)))

	def test_ReIndexingIsNotADuplicate(self) -> None:
		"""Indexing twice must not report the *same* item as a duplicate."""
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=[_signal("s", "natural")])

		with WarningCollector() as collector:
			architecture.IndexDeclaredItems()
			architecture.IndexDeclaredItems()

		self.assertEqual(0, len(_warningsOfType(collector, DuplicateDeclarationWarning)))

	def test_DeclarationHidesVisiblePackage(self) -> None:
		"""A package made visible by 'use lib.pkg;' (its parent is a library) is hidden by a declaration of its name."""
		package = Package("pkg")
		package.Library = Library("lib")
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=[_signal("pkg", "natural")])
		architecture._namespace.AddImport("pkg", package, None)

		with WarningCollector() as collector:
			architecture.IndexDeclaredItems()

		self.assertEqual(0, len(_warningsOfType(collector, DuplicateDeclarationWarning)))
		self.assertIs(architecture.DeclaredItems[0], architecture._namespace._elements["pkg"])

	def test_DeclarationHidesImportedItem(self) -> None:
		"""An item imported by a use clause is hidden by a declaration of the same identifier."""
		imported = Constant(["s"], _subtypeSymbol("bit"))
		Package("other", declaredItems=[imported])
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=[_signal("s", "natural")])
		architecture._namespace.AddImport("s", imported, None)

		with WarningCollector() as collector:
			architecture.IndexDeclaredItems()

		self.assertEqual(0, len(_warningsOfType(collector, DuplicateDeclarationWarning)))
		self.assertIs(architecture.DeclaredItems[0], architecture._namespace._elements["s"])


class OverloadableDeclarations(Testcase):
	"""Subprograms may share a name; GHDL accepts them as long as the signatures differ."""

	def test_TwoProceduresSharingAName(self) -> None:
		package = Package("pk", declaredItems=[ProcedureDeclaration("foo"), ProcedureDeclaration("foo")])

		with WarningCollector() as collector:
			package.IndexDeclaredItems()

		self.assertEqual(0, len(_warningsOfType(collector, DuplicateDeclarationWarning)))

	def test_FunctionAndProcedureSharingAName(self) -> None:
		package = Package(
			"pk",
			declaredItems=[ProcedureDeclaration("foo"), FunctionDeclaration("foo", _subtypeSymbol("bit"))]
		)

		with WarningCollector() as collector:
			package.IndexDeclaredItems()

		self.assertEqual(0, len(_warningsOfType(collector, DuplicateDeclarationWarning)))

	def test_SubprogramCollidesWithASignal(self) -> None:
		"""A subprogram is overloadable, but not against a non-overloadable declaration."""
		items =        [_signal("foo", "natural"), ProcedureDeclaration("foo")]
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=items)

		with WarningCollector() as collector:
			architecture.IndexDeclaredItems()

		self.assertEqual(1, len(_warningsOfType(collector, DuplicateDeclarationWarning)))


class InterfaceItems(Testcase):
	"""A generic and a port sharing an identifier: GHDL rejects it in an entity and in a component alike."""

	def test_Entity(self) -> None:
		generic = GenericConstantInterfaceItem(["g"], Mode.Default, _subtypeSymbol("integer"))
		port =    PortSimpleSignalInterfaceItem(["G"], Mode.In, _subtypeSymbol("bit"))
		entity =  Entity("ent", genericItems=[generic], portItems=[port])

		with WarningCollector() as collector:
			entity.IndexDeclaredItems()

		warnings = _warningsOfType(collector, DuplicateDeclarationWarning)
		self.assertEqual(1, len(warnings))
		self.assertEqual("Identifier 'g' is already used for a declaration in 'ent'.", str(warnings[0]))
		self.assertEqual("G", warnings[0].Identifier)
		self.assertIs(entity._namespace, warnings[0].Namespace)
		self.assertIs(port, warnings[0].Element)
		self.assertIs(generic, warnings[0].Existing)

	def test_Component(self) -> None:
		generic =   GenericConstantInterfaceItem(["g"], Mode.Default, _subtypeSymbol("integer"))
		port =      PortSimpleSignalInterfaceItem(["G"], Mode.In, _subtypeSymbol("bit"))
		component = Component("comp", genericItems=[generic], portItems=[port])

		with WarningCollector() as collector:
			component.IndexDeclaredItems()

		warnings = _warningsOfType(collector, DuplicateDeclarationWarning)
		self.assertEqual(1, len(warnings))
		self.assertEqual("Identifier 'g' is already used for a declaration in 'comp'.", str(warnings[0]))
		self.assertEqual("G", warnings[0].Identifier)
		self.assertIs(component._namespace, warnings[0].Namespace)
		self.assertIs(port, warnings[0].Element)
		self.assertIs(generic, warnings[0].Existing)

	def test_Component_WithoutCollector(self) -> None:
		"""Without a collector, a duplicate declaration raises, caused by the warning."""
		generic =   GenericConstantInterfaceItem(["g"], Mode.Default, _subtypeSymbol("integer"))
		port =      PortSimpleSignalInterfaceItem(["g"], Mode.In, _subtypeSymbol("bit"))
		component = Component("comp", genericItems=[generic], portItems=[port])

		with self.assertRaises(UnhandledCriticalWarningError) as context:
			component.IndexDeclaredItems()

		self.assertIsInstance(context.exception.__cause__, DuplicateDeclarationWarning)

	def test_Component_HidesEnclosingDeclaration(self) -> None:
		"""A component is a region of its own: a generic named like a signal of the architecture hides it."""
		signal =       _signal("g", "bit")
		generic =      GenericConstantInterfaceItem(["g"], Mode.Default, _subtypeSymbol("integer"))
		component =    Component("comp", genericItems=[generic])
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=[signal, component])

		with WarningCollector() as collector:
			architecture.IndexDeclaredItems()
			component.IndexDeclaredItems()

		self.assertEqual(0, len(_warningsOfType(collector, DuplicateDeclarationWarning)))
		self.assertFalse(component._namespace.SharesRegionWithParent)


class RegionsSpanningTwoNamespaces(Testcase):
	"""An entity and its architecture, and a package and its body, are each one declarative region."""

	def _design(self, entityItems, architectureItems, packageItems, bodyItems) -> Design:
		design = Design()
		library = Library("work")
		design.AddLibrary(library)
		document = Document(Path("virtual.vhdl"))

		document._AddDesignUnit(Entity("ent", declaredItems=entityItems))
		document._AddDesignUnit(Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=architectureItems))
		document._AddDesignUnit(Package("pk", declaredItems=packageItems))
		document._AddDesignUnit(PackageBody(PackageSymbol(SimpleName("pk")), declaredItems=bodyItems))

		design.AddDocument(document, library)
		design.CreateDependencyGraph()
		design.LinkArchitectures()
		design.LinkPackageBodies()
		return design

	def test_ArchitectureDeclarationDuplicatesEntityDeclaration(self) -> None:
		design = self._design([_signal("x", "natural")], [_signal("x", "natural")], [], [])

		with WarningCollector() as collector:
			design.IndexEntities()
			design.IndexArchitectures()

		self.assertEqual(1, len(_warningsOfType(collector, DuplicateDeclarationWarning)))

	def test_ArchitectureDeclarationDuplicatesEntityPort(self) -> None:
		ports = [PortSimpleSignalInterfaceItem(["p"], Mode.In, _subtypeSymbol("bit"))]
		design = Design()
		library = Library("work")
		design.AddLibrary(library)
		document = Document(Path("virtual.vhdl"))
		document._AddDesignUnit(Entity("ent", portItems=ports))
		architecture = Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=[_signal("p", "natural")])
		document._AddDesignUnit(architecture)
		design.AddDocument(document, library)
		design.CreateDependencyGraph()
		design.LinkArchitectures()

		with WarningCollector() as collector:
			design.IndexEntities()
			design.IndexArchitectures()

		self.assertEqual(1, len(_warningsOfType(collector, DuplicateDeclarationWarning)))

	def test_ArchitectureDeclarationDuplicatesEntityDeclaration_Analyze(self) -> None:
		"""Each analysis reports a signal of the architecture named like a signal of its entity."""
		entitySignal =       _signal("x", "natural")
		architectureSignal = _signal("x", "natural")
		design =             self._design([entitySignal], [architectureSignal], [], [])
		design.LoadStdLibrary()

		with WarningCollector() as firstCollector:
			design.Analyze()

		with WarningCollector() as secondCollector:
			design.Analyze()

		for collector in (firstCollector, secondCollector):
			warnings = _warningsOfType(collector, DuplicateDeclarationWarning)
			self.assertEqual(1, len(warnings))
			self.assertEqual("Identifier 'x' is already used for a declaration in 'ent'.", str(warnings[0]))
			self.assertIs(architectureSignal, warnings[0].Element)
			self.assertIs(entitySignal, warnings[0].Existing)

	def test_ArchitectureDeclarationDuplicatesEntityPort_Analyze(self) -> None:
		"""A signal of the architecture named like a port of its entity."""
		port =    PortSimpleSignalInterfaceItem(["p"], Mode.In, _subtypeSymbol("bit"))
		signal =  _signal("p", "natural")
		design =  Design()
		library = Library("work")
		design.AddLibrary(library)
		document = Document(Path("virtual.vhdl"))
		document._AddDesignUnit(Entity("ent", portItems=[port]))
		document._AddDesignUnit(Architecture("rtl", EntitySymbol(SimpleName("ent")), declaredItems=[signal]))
		design.AddDocument(document, library)
		design.LoadStdLibrary()

		with WarningCollector() as collector:
			design.Analyze()

		warnings = _warningsOfType(collector, DuplicateDeclarationWarning)
		self.assertEqual(1, len(warnings))
		self.assertEqual("Identifier 'p' is already used for a declaration in 'ent'.", str(warnings[0]))
		self.assertIs(signal, warnings[0].Element)
		self.assertIs(port, warnings[0].Existing)

	def test_PackageBodyDeclarationDuplicatesPackageDeclaration(self) -> None:
		design = self._design([], [], [Constant(["c"], _subtypeSymbol("bit"))], [Constant(["c"], _subtypeSymbol("bit"))])

		with WarningCollector() as collector:
			design.IndexPackages()
			design.IndexPackageBodies()

		self.assertEqual(1, len(_warningsOfType(collector, DuplicateDeclarationWarning)))

	def test_PackageBodyDeclarationDuplicatesPackageDeclaration_Analyze(self) -> None:
		"""Each analysis reports the duplicate, also an analysis repeated."""
		design = self._design([], [], [Constant(["c"], _subtypeSymbol("bit"))], [Constant(["c"], _subtypeSymbol("bit"))])
		design.LoadStdLibrary()

		with WarningCollector() as firstCollector:
			design.Analyze()

		with WarningCollector() as secondCollector:
			design.Analyze()

		self.assertEqual(1, len(_warningsOfType(firstCollector, DuplicateDeclarationWarning)))
		self.assertEqual(1, len(_warningsOfType(secondCollector, DuplicateDeclarationWarning)))

	def test_DistinctNamesAcrossTheRegionAreAccepted(self) -> None:
		design = self._design([_signal("a", "natural")], [_signal("b", "natural")], [], [])

		with WarningCollector() as collector:
			design.IndexEntities()
			design.IndexArchitectures()

		self.assertEqual(0, len(_warningsOfType(collector, DuplicateDeclarationWarning)))


class ImplicitDeclarations(Testcase):
	"""
	Enumeration literals and physical units are declarations of the type's declarative region (IEEE Std 1076-2008, 12.3).

	An explicit declaration of the same designator is a homograph, unless both are overloadable. A range record has no
	name (IEEE Std 1076-2019, 5.3.3.2). The expectations were established with ``ghdl -a`` and ``nvc -a``.
	"""

	def _analyze(
		self,
		*designUnits: DesignUnit,
		vhdlVersion:  VHDLVersion = VHDLVersion.VHDL2008
	) -> list[DuplicateDeclarationWarning]:
		"""Analyze the design units and return the duplicate declarations."""
		design = _design(*designUnits, analyze=False, vhdlVersion=vhdlVersion)

		with WarningCollector() as collector:
			design.Analyze()

		return _warningsOfType(collector, DuplicateDeclarationWarning)

	def test_EnumerationLiteral(self) -> None:
		"""``type T is (a, b); constant a : integer := 1;`` (GHDL: identifier "a" already used for a declaration)."""
		enumeration = _enumeration("T", "a", "b")
		constant =    _constant("a", "integer")
		warnings =    self._analyze(Package("p", declaredItems=[enumeration, constant]))

		self.assertEqual(1, len(warnings))
		self.assertEqual("Identifier 'a' is already used for a declaration in 'p'.", str(warnings[0]))
		self.assertIs(constant, warnings[0].Element)
		self.assertIs(enumeration.Literals[0], warnings[0].Existing)

	def test_EnumerationLiteral_Preceded(self) -> None:
		"""``constant a : integer := 1; type T is (a, b);``: the literal is reported."""
		constant =    _constant("a", "integer")
		enumeration = _enumeration("T", "a", "b")
		warnings =    self._analyze(Package("p", declaredItems=[constant, enumeration]))

		self.assertEqual(1, len(warnings))
		self.assertEqual("Identifier 'a' is already used for a declaration in 'p'.", str(warnings[0]))
		self.assertIs(enumeration.Literals[0], warnings[0].Element)
		self.assertIs(constant, warnings[0].Existing)

	def test_EnumerationLiteral_TypeName(self) -> None:
		"""``type T is (t, u);``: the literal ``t`` is a homograph of its type."""
		enumeration = _enumeration("T", "t", "u")
		warnings =    self._analyze(Package("p", declaredItems=[enumeration]))

		self.assertEqual(1, len(warnings))
		self.assertIs(enumeration.Literals[0], warnings[0].Element)
		self.assertIs(enumeration, warnings[0].Existing)

	def test_EnumerationLiteral_Overloadable(self) -> None:
		"""``type T1 is (a, b); type T2 is (a, c); function a (x : T1) return integer;``: overloadable, accepted."""
		items =    [_enumeration("T1", "a", "b"), _enumeration("T2", "a", "c"), _function("a", "T1")]
		warnings = self._analyze(Package("p", declaredItems=items))

		self.assertListEqual([], warnings)

	def test_PhysicalUnit(self) -> None:
		"""``type distance is range ... units mm; cm = 10 mm; end units; constant cm : integer := 1;``."""
		distance = _distance()
		constant = _constant("cm", "integer")
		warnings = self._analyze(Package("p", declaredItems=[distance, constant]))

		self.assertEqual(1, len(warnings))
		self.assertEqual("Identifier 'cm' is already used for a declaration in 'p'.", str(warnings[0]))
		self.assertIs(constant, warnings[0].Element)
		self.assertIs(distance.SecondaryUnits[0], warnings[0].Existing)

	def test_PhysicalUnit_EnumerationLiteral(self) -> None:
		"""``type T is (mm, b); type distance is range ... units mm; ...``: a unit isn't overloadable (GHDL rejects)."""
		enumeration = _enumeration("T", "mm", "b")
		distance =    _distance()
		warnings =    self._analyze(Package("p", declaredItems=[enumeration, distance]))

		self.assertEqual(1, len(warnings))
		self.assertIs(distance.PrimaryUnit, warnings[0].Element)
		self.assertIs(enumeration.Literals[0], warnings[0].Existing)

	def test_Architecture(self) -> None:
		"""``entity e is type T is (a, b); end entity;`` and ``signal a : bit;`` in its architecture: one region."""
		architecture = Architecture("rtl", EntitySymbol(SimpleName("e")), declaredItems=[_signal("a", "bit")])
		warnings =     self._analyze(Entity("e", declaredItems=[_enumeration("T", "a", "b")]), architecture)

		self.assertEqual(1, len(warnings))
		self.assertEqual("Identifier 'a' is already used for a declaration in 'e'.", str(warnings[0]))

	def test_Process(self) -> None:
		"""``variable a : integer;`` in a process hides the literal ``a`` of the architecture: accepted."""
		process =      ProcessStatement("proc", declaredItems=[Variable(("a", ), _subtypeSymbol("integer"))])
		architecture = Architecture(
			"rtl", EntitySymbol(SimpleName("e")), declaredItems=[_enumeration("T", "a", "b")], statements=[process]
		)
		warnings =     self._analyze(Entity("e"), architecture)

		self.assertListEqual([], warnings)

	def test_RangeRecord(self) -> None:
		"""``type T is (x, y); type T_range_record is record ...``: no name denotes the range record of ``T`` (accepted)."""
		record =   RecordType("T_range_record", [RecordTypeElement(("l", ), _subtypeSymbol("integer"))])
		items =    [_enumeration("T", "x", "y"), record]
		warnings = self._analyze(Package("p", declaredItems=items), vhdlVersion=VHDLVersion.VHDL2019)

		self.assertListEqual([], warnings)

	def test_RangeRecord_Preceded(self) -> None:
		"""``type T_range_record is record ...; type T is (x, y);`` (accepted)."""
		record =   RecordType("T_range_record", [RecordTypeElement(("l", ), _subtypeSymbol("integer"))])
		items =    [record, _enumeration("T", "x", "y")]
		warnings = self._analyze(Package("p", declaredItems=items), vhdlVersion=VHDLVersion.VHDL2019)

		self.assertListEqual([], warnings)

	def test_RemoveType_VHDLVersionChanged(self) -> None:
		"""A type indexed before its package's document follows VHDL-2019 is removed."""
		enumeration = _enumeration("T", "x", "y")
		package =     Package("p", declaredItems=[enumeration])
		package.IndexDeclaredItems()
		Document(Path("p.vhdl"), vhdlVersion=VHDLVersion.VHDL2019)._AddDesignUnit(package)

		self.assertIsNotNone(enumeration.RangeRecord)

		package.RemoveDeclaredItem(enumeration)

		self.assertDictEqual({}, package._namespace.ImplicitDeclarations)
		self.assertDictEqual({}, package._namespace.Elements)
