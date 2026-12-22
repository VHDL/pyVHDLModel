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
Package instantiations declared in a declarative part (IEEE Std 1076-2008, 4.9): in an architecture, an entity, a
package, a package body, a subprogram, a block, a generate statement or a process.

Each is linked to its uninstantiated package like a package instantiation, which is a library unit: the library clauses
of the enclosing design unit make the library of the uninstantiated package visible, and the enclosing design unit
depends on the uninstantiated package. A type mark like ``i.T`` is then looked up in the instance.
"""
from pyTooling.Testing         import Testcase

from pyVHDLModel               import Design, DependencyGraphEdgeKind
from pyVHDLModel.Base          import Direction, SimpleRange
from pyVHDLModel.Concurrent    import ConcurrentBlockStatement, ForGenerateStatement, ProcessStatement
from pyVHDLModel.DesignUnit    import Architecture, DesignUnit, Entity, Package, PackageBody
from pyVHDLModel.Exception     import PackageInstantiationLibraryNotVisibleError
from pyVHDLModel.Expression    import IntegerLiteral
from pyVHDLModel.Instantiation import PackageInstantiation
from pyVHDLModel.Interface     import GenericTypeInterfaceItem
from pyVHDLModel.Name          import SelectedName, SimpleName
from pyVHDLModel.Object        import Constant, Signal, Variable
from pyVHDLModel.Subprogram    import ProcedureBody
from pyVHDLModel.Symbol        import EntitySymbol, PackageReferenceSymbol, PackageSymbol, SimpleSubtypeSymbol
from pyVHDLModel.Type          import BaseType

from tests.unit.Resolution.GenericMaps import _association, _instantiation, _libraryClause, _name
from tests.unit.Visibility             import _design


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _genericPackage() -> Package:
	"""``package gp is generic (type T); end package;``."""
	return Package("gp", genericItems=[GenericTypeInterfaceItem("T")])


def _instance() -> PackageInstantiation:
	"""``package i is new work.gp generic map (T => integer);``."""
	return _instantiation("i", "gp", _association("T", _name("integer")))


def _typeMark() -> SimpleSubtypeSymbol:
	"""The type mark ``i.T``."""
	return SimpleSubtypeSymbol(SelectedName("T", SimpleName("i")))


class InDeclarativePart(Testcase):
	"""A package instantiation in a declarative part is linked to ``gp``; ``i.T`` resolves to ``integer``."""

	def _assertLinked(self, design: Design, instance: PackageInstantiation, typeMark: SimpleSubtypeSymbol) -> None:
		"""The instance is linked to ``gp``, and the type mark ``i.T`` resolves to ``integer``."""
		library = design.Libraries["lib"]
		self.assertIs(library.Packages["gp"], instance.PackageReference.Package)
		self.assertIs(design.Libraries["std"].Packages["standard"].Types["integer"], typeMark.Reference)

	def _assertDependency(self, designUnit: DesignUnit, genericPackage: Package) -> None:
		"""The enclosing design unit has one dependency edge of kind ``PackageInstantiation`` to ``gp``."""
		edges = [
			edge for edge in designUnit._dependencyVertex.IterateOutboundEdges()
			if edge.Destination is genericPackage._dependencyVertex
		]
		self.assertEqual(1, len(edges))
		self.assertIs(DependencyGraphEdgeKind.PackageInstantiation, edges[0]["kind"])

	def test_Architecture(self) -> None:
		"""``architecture rtl of top is package i is new work.gp ...; signal s : i.T; begin end architecture;``"""
		genericPackage = _genericPackage()
		instance =       _instance()
		typeMark =       _typeMark()
		architecture =   Architecture(
			"rtl", EntitySymbol(SimpleName("top")), declaredItems=[instance, Signal(("s", ), typeMark)]
		)
		design =         _design(genericPackage, Entity("top"), architecture)

		self._assertLinked(design, instance, typeMark)
		self._assertDependency(architecture, genericPackage)
		self.assertEqual(0, architecture._hierarchyVertex.OutboundEdgeCount)

	def test_Entity(self) -> None:
		"""``entity top is package i is new work.gp ...; constant c : i.T := 1; end entity;``"""
		genericPackage = _genericPackage()
		instance =       _instance()
		typeMark =       _typeMark()
		entity =         Entity("top", declaredItems=[instance, Constant(("c", ), typeMark, IntegerLiteral(1))])
		design =         _design(genericPackage, entity)

		self._assertLinked(design, instance, typeMark)
		self._assertDependency(entity, genericPackage)

	def test_Package(self) -> None:
		"""``package p is package i is new work.gp ...; constant c : i.T := 2; end package;``"""
		genericPackage = _genericPackage()
		instance =       _instance()
		typeMark =       _typeMark()
		package =        Package("p", declaredItems=[instance, Constant(("c", ), typeMark, IntegerLiteral(2))])
		design =         _design(genericPackage, package)

		self._assertLinked(design, instance, typeMark)
		self._assertDependency(package, genericPackage)

	def test_PackageBody(self) -> None:
		"""``package body p is package i is new work.gp ...; constant c : i.T := 3; end package body;``"""
		genericPackage = _genericPackage()
		instance =       _instance()
		typeMark =       _typeMark()
		packageBody =    PackageBody(
			PackageSymbol(SimpleName("p")), declaredItems=[instance, Constant(("c", ), typeMark, IntegerLiteral(3))]
		)
		design =         _design(genericPackage, Package("p"), packageBody)

		self._assertLinked(design, instance, typeMark)
		self._assertDependency(packageBody, genericPackage)

	def test_Subprogram(self) -> None:
		"""``procedure proc is package i is new work.gp ...; variable v : i.T; begin end procedure;`` in a package body."""
		genericPackage = _genericPackage()
		instance =       _instance()
		typeMark =       _typeMark()
		procedure =      ProcedureBody("proc", declaredItems=[instance, Variable(("v", ), typeMark)])
		packageBody =    PackageBody(PackageSymbol(SimpleName("p")), declaredItems=[procedure])
		design =         _design(genericPackage, Package("p"), packageBody)

		self._assertLinked(design, instance, typeMark)
		self._assertDependency(packageBody, genericPackage)

	def test_Block(self) -> None:
		"""``blk: block package i is new work.gp ...; signal s : i.T; begin end block;``"""
		genericPackage = _genericPackage()
		instance =       _instance()
		typeMark =       _typeMark()
		block =          ConcurrentBlockStatement("blk", declaredItems=[instance, Signal(("s", ), typeMark)])
		architecture =   Architecture("rtl", EntitySymbol(SimpleName("top")), statements=[block])
		design =         _design(genericPackage, Entity("top"), architecture)

		self._assertLinked(design, instance, typeMark)
		self._assertDependency(architecture, genericPackage)

	def test_ForGenerate(self) -> None:
		"""``gen: for n in 0 to 1 generate package i is new work.gp ...; signal s : i.T; begin end generate;``"""
		genericPackage = _genericPackage()
		instance =       _instance()
		typeMark =       _typeMark()
		statement =      ForGenerateStatement(
			"gen", "n", SimpleRange(IntegerLiteral(0), IntegerLiteral(1), Direction.To),
			declaredItems=[instance, Signal(("s", ), typeMark)]
		)
		architecture = Architecture("rtl", EntitySymbol(SimpleName("top")), statements=[statement])
		design =       _design(genericPackage, Entity("top"), architecture)

		self._assertLinked(design, instance, typeMark)
		self._assertDependency(architecture, genericPackage)

	def test_Process(self) -> None:
		"""``proc: process package i is new work.gp ...; variable v : i.T; begin wait; end process;``"""
		genericPackage = _genericPackage()
		instance =       _instance()
		typeMark =       _typeMark()
		process =        ProcessStatement("proc", declaredItems=[instance, Variable(("v", ), typeMark)])
		architecture =   Architecture("rtl", EntitySymbol(SimpleName("top")), statements=[process])
		design =         _design(genericPackage, Entity("top"), architecture)

		self._assertLinked(design, instance, typeMark)
		self._assertDependency(architecture, genericPackage)


class LibraryClauses(Testcase):
	"""The library clauses of the enclosing design unit make the library of the uninstantiated package visible."""

	def test_ClauseOfEntity(self) -> None:
		"""``library other;`` of the entity makes ``other.gp`` visible to an instantiation in its architecture."""
		instance =     PackageInstantiation(
			"i", PackageReferenceSymbol(SelectedName("gp", SimpleName("other"))),
			genericAssociationItems=[_association("T", _name("integer"))]
		)
		architecture = Architecture("rtl", EntitySymbol(SimpleName("top")), declaredItems=[instance])
		design =       _design(
			Entity("top", contextItems=[_libraryClause("other")]), architecture,
			libraries=[("other", [_genericPackage()])]
		)

		self.assertIs(design.Libraries["other"].Packages["gp"], instance.PackageReference.Package)

	def test_NoClause(self) -> None:
		"""Without ``library other;``, an instantiation of ``other.gp`` in an architecture is rejected."""
		instance =     PackageInstantiation(
			"i", PackageReferenceSymbol(SelectedName("gp", SimpleName("other"))),
			genericAssociationItems=[_association("T", _name("integer"))]
		)
		architecture = Architecture("rtl", EntitySymbol(SimpleName("top")), declaredItems=[instance])
		design =       _design(Entity("top"), architecture, libraries=[("other", [_genericPackage()])], analyze=False)

		with self.assertRaises(PackageInstantiationLibraryNotVisibleError) as context:
			design.Analyze()

		self.assertEqual(
			"Package instantiation of 'i' references library 'other', which was not referenced by a library clause.",
			str(context.exception)
		)
		self.assertEqual(["Add a library clause like: 'library other;'."], context.exception.__notes__)


class InGenericPackage(Testcase):
	"""A package instantiation in an uninstantiated package."""

	def test_Linked(self) -> None:
		"""``package gp2 is generic (type U); package inner is new work.gp generic map (T => U); end package;``"""
		genericPackage = _genericPackage()
		inner =          _instantiation("inner", "gp", _association("T", _name("U")))
		gp2 =            Package("gp2", genericItems=[GenericTypeInterfaceItem("U")], declaredItems=[inner])
		_design(genericPackage, gp2)

		self.assertIs(genericPackage, inner.PackageReference.Package)
		edges = [
			edge for edge in gp2._dependencyVertex.IterateOutboundEdges()
			if edge.Destination is genericPackage._dependencyVertex
		]
		self.assertEqual(1, len(edges))
		self.assertIs(DependencyGraphEdgeKind.PackageInstantiation, edges[0]["kind"])
