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
Components in the dependency graph, the hierarchy graph and the compile order.

A component declaration has a vertex, an edge from its declaring design unit, an edge to the entity it's bound to (IEEE
Std 1076-2008, 7.3.3) and an edge from each instantiation.

The compile order follows GHDL (``ghdl -a --std=08``): an architecture instantiating a component is analyzed after the
package declaring the component, but may be analyzed before the entity the component is bound to.
"""
from pathlib                   import Path

from pyTooling.Graph           import Vertex
from pyTooling.Testing         import Testcase
from pyTooling.Warning         import WarningCollector

from pyVHDLModel               import Design, DependencyGraphEdgeKind, DependencyGraphVertexKind, Document
from pyVHDLModel.Association   import GenericAssociationItem
from pyVHDLModel.Base          import Direction, Mode, SimpleRange
from pyVHDLModel.Concurrent    import CaseGenerateStatement, ComponentInstantiation, ConcurrentBlockStatement, \
                                      ElseGenerateBranch, EntityInstantiation, ForGenerateStatement, GenerateCase, \
                                      IfGenerateBranch, IfGenerateStatement, IndexedGenerateChoice, OthersGenerateCase
from pyVHDLModel.DesignUnit    import Architecture, Component, Entity, Package, UseClause
from pyVHDLModel.Exception     import ComponentEntityNotFoundError
from pyVHDLModel.Warning       import BlackboxWarning
from pyVHDLModel.Expression    import IntegerLiteral
from pyVHDLModel.Instantiation import PackageInstantiation
from pyVHDLModel.Interface     import GenericConstantInterfaceItem, GenericTypeInterfaceItem, \
                                      PortSimpleSignalInterfaceItem
from pyVHDLModel.Name          import AllName, SelectedName, SimpleName
from pyVHDLModel.Symbol        import AllPackageMembersReferenceSymbol, ComponentInstantiationSymbol, \
                                      EntityInstantiationSymbol, PackageReferenceSymbol, \
                                      SimpleObjectOrFunctionCallSymbol

from tests.unit                import _entitySymbol, _subtypeSymbol, _warningsOfType


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _instance(label: str, identifier: str) -> ComponentInstantiation:
	"""``<label>: component <identifier>;``"""
	return ComponentInstantiation(label, ComponentInstantiationSymbol(SimpleName(identifier)))


def _usePackage(identifier: str) -> UseClause:
	"""``use work.<identifier>.all;``"""
	return UseClause([AllPackageMembersReferenceSymbol(AllName(SelectedName(identifier, SimpleName("work"))))])


def _document(path: str, *designUnits) -> Document:
	"""A document with design units."""
	document = Document(Path(path))
	for designUnit in designUnits:
		document.AddDesignUnit(designUnit)

	return document


def _design(*documents: Document, allowBlackbox: bool = False) -> Design:
	"""An analyzed design with the library ``std`` and library ``lib`` holding the documents."""
	design = Design("design", allowBlackbox=allowBlackbox)
	design.LoadStdLibrary()
	library = design.GetLibrary("lib")
	for document in documents:
		design.AddDocument(document, library)

	design.Analyze()
	return design


def _top(declaredItems: list, statements: list) -> Document:
	"""Document :file:`top.vhdl`: entity ``top`` using package ``pkg``, its architecture ``rtl``."""
	return _document(
		"top.vhdl",
		Entity("top", [_usePackage("pkg")]),
		Architecture("rtl", _entitySymbol("top"), declaredItems=declaredItems, statements=statements)
	)


def _package(*declaredItems) -> Document:
	"""Document :file:`pkg.vhdl`: package ``pkg``."""
	return _document("pkg.vhdl", Package("pkg", declaredItems=declaredItems))


def _adder() -> Document:
	"""Document :file:`adder.vhdl`: entity ``adder``."""
	return _document("adder.vhdl", Entity("adder"))


def _vertexIDs(design: Design) -> list[str]:
	"""The IDs of all component vertices."""
	return [vertex.ID for vertex in design.DependencyGraph.IterateVertices(
		predicate=lambda v: v["kind"] is DependencyGraphVertexKind.Component
	)]


def _edges(vertex: Vertex, kind: DependencyGraphEdgeKind) -> list[str]:
	"""The destination IDs of a vertex' outbound edges of one kind."""
	return [edge.Destination.ID for edge in vertex.IterateOutboundEdges(predicate=lambda e: e["kind"] is kind)]


class Vertices(Testcase):
	"""A vertex per component declaration; its ID names the declaring design unit and the nested regions."""

	def test_Package(self) -> None:
		component = Component("adder")
		design =    _design(_package(component), _adder())

		vertex = component.DependencyVertex
		self.assertIsInstance(vertex, Vertex)
		self.assertIs(design.DependencyGraph, vertex.Graph)
		self.assertEqual("lib.pkg:adder", vertex.ID)
		self.assertIs(component, vertex.Value)
		self.assertIs(DependencyGraphVertexKind.Component, vertex["kind"])
		self.assertFalse(vertex["predefined"])

	def test_Architecture(self) -> None:
		component = Component("adder")
		_design(_package(), _adder(), _top([component], []))

		self.assertEqual("lib.top(rtl):adder", component.DependencyVertex.ID)

	def test_Block(self) -> None:
		"""``blk: block component adder ...; begin end block;``"""
		component = Component("adder")
		_design(_package(), _adder(), _top([], [ConcurrentBlockStatement("blk", declaredItems=[component])]))

		self.assertEqual("lib.top(rtl):blk:adder", component.DependencyVertex.ID)

	def test_ForGenerate(self) -> None:
		"""``gen: for i in 0 to 3 generate component adder ...; begin end generate;``"""
		component = Component("adder")
		statement = ForGenerateStatement(
			"gen", "i", SimpleRange(IntegerLiteral(0), IntegerLiteral(3), Direction.To), declaredItems=[component]
		)
		_design(_package(), _adder(), _top([], [statement]))

		self.assertEqual("lib.top(rtl):gen:adder", component.DependencyVertex.ID)

	def test_IfGenerate(self) -> None:
		"""
		``gen: if fast: true generate component adder ...; else generate component adder ...; end generate;``

		A branch is named by its alternative label, a branch without alternative label by its position.
		"""
		ifComponent =   Component("adder")
		elseComponent = Component("adder")
		statement =     IfGenerateStatement(
			"gen",
			IfGenerateBranch(
				SimpleObjectOrFunctionCallSymbol(SimpleName("true")), declaredItems=[ifComponent], alternativeLabel="Fast"
			),
			elseBranch=ElseGenerateBranch(declaredItems=[elseComponent])
		)
		_design(_package(), _adder(), _top([], [statement]))

		self.assertEqual("lib.top(rtl):gen(fast):adder", ifComponent.DependencyVertex.ID)
		self.assertEqual("lib.top(rtl):gen(2):adder", elseComponent.DependencyVertex.ID)

	def test_CaseGenerate(self) -> None:
		"""
		``gen: case 1 generate when 1 => component adder ...; when rest: others => component adder ...; end generate;``

		An alternative is named by its alternative label, an alternative without alternative label by its position.
		"""
		firstComponent =  Component("adder")
		othersComponent = Component("adder")
		statement =       CaseGenerateStatement("gen", IntegerLiteral(1), [
			GenerateCase([IndexedGenerateChoice(IntegerLiteral(1))], declaredItems=[firstComponent]),
			OthersGenerateCase(declaredItems=[othersComponent], alternativeLabel="Rest")
		])
		_design(_package(), _adder(), _top([], [statement]))

		self.assertEqual("lib.top(rtl):gen(1):adder", firstComponent.DependencyVertex.ID)
		self.assertEqual("lib.top(rtl):gen(rest):adder", othersComponent.DependencyVertex.ID)

	def test_NestedRegions(self) -> None:
		"""``gen: if true generate blk: block component adder ...; begin end block; end generate;``"""
		component = Component("adder")
		statement = IfGenerateStatement("gen", IfGenerateBranch(
			SimpleObjectOrFunctionCallSymbol(SimpleName("true")),
			statements=[ConcurrentBlockStatement("blk", declaredItems=[component])]
		))
		_design(_package(), _adder(), _top([], [statement]))

		self.assertEqual("lib.top(rtl):gen(1):blk:adder", component.DependencyVertex.ID)

	def test_PackageInstantiation(self) -> None:
		"""A package instantiation, which doesn't copy the component of its generic package, has no component vertex."""
		component = Component("adder")
		generic =   GenericConstantInterfaceItem(["W"], Mode.Default, _subtypeSymbol("natural"))
		design =    _design(
			_document(
				"pkg.vhdl",
				PackageInstantiation(
					"ipkg",
					PackageReferenceSymbol(SelectedName("gpkg", SimpleName("work"))),
					genericAssociationItems=[GenericAssociationItem(SimpleName("W"), IntegerLiteral(8))]
				),
				Package("gpkg", genericItems=[generic], declaredItems=[component])
			),
			_adder()
		)

		instantiation = design.GetLibrary("lib").Packages["ipkg"]
		self.assertIs(component, instantiation.Components["adder"])
		self.assertListEqual(["lib.gpkg:adder"], _vertexIDs(design))

	def test_PackageInstantiation_Copy(self) -> None:
		"""A package instantiation, which copies the component of its generic package, declares the copy."""
		port =      PortSimpleSignalInterfaceItem(["x"], Mode.In, _subtypeSymbol("T"))
		component = Component("adder", portItems=[port])
		design =    _design(
			_document(
				"pkg.vhdl",
				PackageInstantiation(
					"ipkg",
					PackageReferenceSymbol(SelectedName("gpkg", SimpleName("work"))),
					genericAssociationItems=[GenericAssociationItem(SimpleName("T"), _subtypeSymbol("bit"))]
				),
				Package("gpkg", genericItems=[GenericTypeInterfaceItem("T")], declaredItems=[component])
			),
			_adder()
		)

		copy = design.GetLibrary("lib").Packages["ipkg"].Components["adder"]
		self.assertIs(component, copy.Original)
		self.assertEqual("lib.ipkg:adder", copy.DependencyVertex.ID)
		self.assertEqual("lib.gpkg:adder", component.DependencyVertex.ID)


class Edges(Testcase):
	"""The edges of a component: declared by a design unit, bound to an entity, instantiated by architectures."""

	def test_Declaration_Package(self) -> None:
		"""The edge points from the component to its package."""
		component = Component("adder")
		design =    _design(_package(component), _adder())

		package = design.GetLibrary("lib").Packages["pkg"]
		edges =   list(component.DependencyVertex.IterateOutboundEdges(
			predicate=lambda e: DependencyGraphEdgeKind.DeclaredIn in e["kind"]
		))
		self.assertEqual(1, len(edges))
		self.assertIs(package.DependencyVertex, edges[0].Destination)
		self.assertIs(DependencyGraphEdgeKind.DeclaringPackage, edges[0]["kind"])
		self.assertIsNone(edges[0].Value)

	def test_Declaration_PackageInstantiation(self) -> None:
		"""The copy of a component in a package instantiation is declared in the package instantiation."""
		port =      PortSimpleSignalInterfaceItem(["x"], Mode.In, _subtypeSymbol("T"))
		component = Component("adder", portItems=[port])
		design =    _design(
			_document(
				"pkg.vhdl",
				Package("gpkg", genericItems=[GenericTypeInterfaceItem("T")], declaredItems=[component]),
				PackageInstantiation(
					"ipkg",
					PackageReferenceSymbol(SelectedName("gpkg", SimpleName("work"))),
					genericAssociationItems=[GenericAssociationItem(SimpleName("T"), _subtypeSymbol("bit"))]
				)
			),
			_adder()
		)

		copy = design.GetLibrary("lib").Packages["ipkg"].Components["adder"]
		self.assertIs(component, copy.Original)
		self.assertListEqual(["lib.ipkg"], _edges(copy.DependencyVertex, DependencyGraphEdgeKind.DeclaringPackage))

	def test_Declaration_Architecture(self) -> None:
		component = Component("adder")
		_design(_package(), _adder(), _top([component], []))

		self.assertListEqual(
			["lib.top(rtl)"],
			_edges(component.DependencyVertex, DependencyGraphEdgeKind.DeclaringArchitecture)
		)

	def test_Declaration_NestedRegion(self) -> None:
		"""A component declared in a block statement is declared in the architecture."""
		component = Component("adder")
		_design(_package(), _adder(), _top([], [ConcurrentBlockStatement("blk", declaredItems=[component])]))

		self.assertListEqual(
			["lib.top(rtl)"],
			_edges(component.DependencyVertex, DependencyGraphEdgeKind.DeclaringArchitecture)
		)

	def test_Binding(self) -> None:
		component = Component("adder")
		design =    _design(_package(component), _adder())

		entity = design.GetLibrary("lib").Entities["adder"]
		edges =  list(component.DependencyVertex.IterateOutboundEdges(
			predicate=lambda e: DependencyGraphEdgeKind.Binding in e["kind"]
		))
		self.assertIs(entity, component.Entity)
		self.assertEqual(1, len(edges))
		self.assertIs(entity.DependencyVertex, edges[0].Destination)
		self.assertIs(DependencyGraphEdgeKind.EntityBinding, edges[0]["kind"])
		self.assertIsNone(edges[0].Value)

	def test_OutboundEdges(self) -> None:
		"""A component depends on its declaring design unit and on the entity it's bound to."""
		component = Component("adder")
		_design(_package(component), _adder())

		self.assertListEqual(
			[("lib.pkg", DependencyGraphEdgeKind.DeclaringPackage), ("lib.adder", DependencyGraphEdgeKind.EntityBinding)],
			[(edge.Destination.ID, edge["kind"]) for edge in component.DependencyVertex.IterateOutboundEdges()]
		)

	def test_Instantiation_Package(self) -> None:
		"""``inst: component adder;`` of the component declared in package ``pkg``, made visible by a use clause."""
		component = Component("adder")
		instance =  _instance("inst", "adder")
		design =    _design(_package(component), _adder(), _top([], [instance]))

		architecture = design.GetLibrary("lib").Architectures["top"]["rtl"]
		edges =        list(architecture.DependencyVertex.IterateOutboundEdges(
			predicate=lambda e: DependencyGraphEdgeKind.Instantiation in e["kind"]
		))
		self.assertIs(component, instance.Component.Component)
		self.assertEqual(1, len(edges))
		self.assertIs(component.DependencyVertex, edges[0].Destination)
		self.assertIs(DependencyGraphEdgeKind.ComponentInstantiation, edges[0]["kind"])
		self.assertIs(instance, edges[0].Value)

	def test_Instantiation_Architecture(self) -> None:
		"""Each instantiation of a component declared in the architecture is an edge of its own."""
		component = Component("adder")
		instances = [_instance("inst1", "adder"), _instance("inst2", "adder")]
		design =    _design(_package(), _adder(), _top([component], instances))

		architecture = design.GetLibrary("lib").Architectures["top"]["rtl"]
		edges =        list(architecture.DependencyVertex.IterateOutboundEdges(
			predicate=lambda e: e["kind"] is DependencyGraphEdgeKind.ComponentInstantiation
		))
		self.assertListEqual(instances, [edge.Value for edge in edges])
		for edge in edges:
			self.assertIs(component.DependencyVertex, edge.Destination)

	def test_EntityDependents(self) -> None:
		"""The entity bound to a component is no destination of an instantiation edge, only of the binding edge."""
		component = Component("adder")
		design =    _design(_package(component), _adder(), _top([], [_instance("inst", "adder")]))

		entity = design.GetLibrary("lib").Entities["adder"]
		self.assertListEqual(
			[("lib.pkg:adder", DependencyGraphEdgeKind.EntityBinding)],
			[(edge.Source.ID, edge["kind"]) for edge in entity.DependencyVertex.IterateInboundEdges()]
		)


class Unbound(Testcase):
	"""A component without an entity of its name: a blackbox, where blackboxes are allowed, otherwise an error."""

	def test_Blackbox(self) -> None:
		"""The blackbox has a vertex and is instantiated, but isn't bound: no binding edge, no hierarchy edge."""
		component = Component("primitive")
		instance =  _instance("inst", "primitive")
		design =    Design("design", allowBlackbox=True)
		design.LoadStdLibrary()
		design.AddDocument(_top([component], [instance]), design.GetLibrary("lib"))
		design.AddDocument(_package(), design.GetLibrary("lib"))

		with WarningCollector() as collector:
			design.Analyze()

		architecture = design.GetLibrary("lib").Architectures["top"]["rtl"]
		warnings =     _warningsOfType(collector, BlackboxWarning)
		self.assertTrue(component.IsBlackbox)
		self.assertIsNone(component.Entity)
		self.assertEqual("lib.top(rtl):primitive", component.DependencyVertex.ID)
		self.assertListEqual(
			[("lib.top(rtl)", DependencyGraphEdgeKind.DeclaringArchitecture)],
			[(edge.Destination.ID, edge["kind"]) for edge in component.DependencyVertex.IterateOutboundEdges()]
		)
		self.assertListEqual(
			["lib.top(rtl):primitive"],
			_edges(architecture.DependencyVertex, DependencyGraphEdgeKind.ComponentInstantiation)
		)
		self.assertEqual(1, len(warnings))
		self.assertIs(instance, warnings[0].Instance)
		self.assertEqual(0, architecture.HierarchyVertex.OutboundEdgeCount)

	def test_NotAllowed(self) -> None:
		"""A component without an entity raises, also if it isn't instantiated."""
		with self.assertRaises(ComponentEntityNotFoundError) as context:
			_design(_package(Component("primitive")))

		self.assertEqual(
			"Entity 'primitive' not found for component 'primitive' in library 'lib'.",
			str(context.exception)
		)


class Hierarchy(Testcase):
	"""The hierarchy graph leads from an architecture through its component instantiations to the bound entities."""

	def test_ComponentInstantiation(self) -> None:
		design = _design(_package(Component("adder")), _adder(), _top([], [_instance("inst", "adder")]))

		self.assertListEqual(
			[
				("lib.top", "lib.top(rtl)", DependencyGraphEdgeKind.EntityImplementation),
				("lib.top(rtl)", "lib.adder", DependencyGraphEdgeKind.ComponentInstantiation)
			],
			[(edge.Source.ID, edge.Destination.ID, edge["kind"]) for edge in design.HierarchyGraph.IterateEdges()]
		)
		self.assertEqual("top", design.TopLevel.Identifier)

	def test_EntityAndComponentInstantiation(self) -> None:
		"""An architecture instantiating the entity directly and as a component has one edge to it."""
		statements = [
			EntityInstantiation("inst1", EntityInstantiationSymbol(SelectedName("adder", SimpleName("work")))),
			_instance("inst2", "adder")
		]
		design = _design(_package(Component("adder")), _adder(), _top([], statements))

		architecture = design.GetLibrary("lib").Architectures["top"]["rtl"]
		edges =        list(architecture.HierarchyVertex.IterateOutboundEdges())
		self.assertEqual(1, len(edges))
		self.assertEqual("lib.adder", edges[0].Destination.ID)
		self.assertIs(DependencyGraphEdgeKind.EntityInstantiation, edges[0]["kind"])

	def test_ComponentVertexNotCopied(self) -> None:
		"""The hierarchy graph has no component vertices."""
		design = _design(_package(Component("adder")), _adder(), _top([], [_instance("inst", "adder")]))

		self.assertListEqual(
			["lib.adder", "lib.top", "lib.top(rtl)"],
			sorted(vertex.ID for vertex in design.HierarchyGraph.IterateVertices())
		)


class CompileOrder(Testcase):
	"""A component instantiation makes its document depend on the component's package, not on the bound entity."""

	def test_ComponentInPackage(self) -> None:
		design = _design(_top([], [_instance("inst", "adder")]), _adder(), _package(Component("adder")))

		documents = [document.Path.name for document in design.IterateDocumentsInCompileOrder()]
		self.assertListEqual(
			[("top.vhdl", "pkg.vhdl")],
			[(edge.Source.ID, edge.Destination.ID) for edge in design.CompileOrderGraph.IterateEdges()]
		)
		self.assertLess(documents.index("pkg.vhdl"), documents.index("top.vhdl"))

	def test_ComponentInArchitecture(self) -> None:
		"""The component's design unit is the instantiating architecture: no compile order edge."""
		design = _design(_package(), _top([Component("adder")], [_instance("inst", "adder")]), _adder())

		self.assertListEqual(
			[("top.vhdl", "pkg.vhdl")],
			[(edge.Source.ID, edge.Destination.ID) for edge in design.CompileOrderGraph.IterateEdges()]
		)


class Reset(Testcase):
	def test_ResetAnalysis(self) -> None:
		"""After ``ResetAnalysis()``, a component has no vertex, entity or blackbox state."""
		component = Component("adder")
		design =    _design(_package(component), _adder())

		design.ResetAnalysis()

		self.assertIsNone(component.DependencyVertex)
		self.assertIsNone(component.Entity)
		self.assertIsNone(component.IsBlackbox)

	def test_Reanalysis(self) -> None:
		"""A design analyzed again has the same component vertices and edges."""
		component = Component("adder")
		design =    _design(_package(component), _adder(), _top([], [_instance("inst", "adder")]))
		edges =     [(edge.Source.ID, edge.Destination.ID, edge["kind"]) for edge in design.DependencyGraph.IterateEdges()]

		design.Analyze()

		self.assertListEqual(["lib.pkg:adder"], _vertexIDs(design))
		self.assertIs(design.DependencyGraph, component.DependencyVertex.Graph)
		self.assertListEqual(
			edges,
			[(edge.Source.ID, edge.Destination.ID, edge["kind"]) for edge in design.DependencyGraph.IterateEdges()]
		)
