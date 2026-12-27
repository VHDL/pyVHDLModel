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
Cycles in the compile order: documents or design units depending on each other; design units declared too early.

Documents depending on each other have no compile order, although their design units may have an order of analysis
(IEEE Std 1076-2008, 13.5): GHDL fails analyzing such documents file by file, in either order, but analyzes their design
units by ``ghdl -i`` and ``ghdl -m``. Design units depending on each other have no order of analysis at all.
"""
from pathlib                   import Path

from pyTooling.Exceptions      import CycleError
from pyTooling.Testing         import Testcase
from pyTooling.Warning         import UnhandledCriticalWarningError, WarningCollector

from pyVHDLModel               import Design, Document, VHDLModelException
from pyVHDLModel.Association   import GenericAssociationItem
from pyVHDLModel.DesignUnit    import Architecture, Context, ContextReference, DesignUnit, Entity, Package, \
                                      PackageBody, UseClause
from pyVHDLModel.Exception     import CompileOrderCycleError
from pyVHDLModel.Instantiation import PackageInstantiation
from pyVHDLModel.Interface     import GenericTypeInterfaceItem
from pyVHDLModel.Name          import AllName, SelectedName, SimpleName
from pyVHDLModel.Symbol        import AllPackageMembersReferenceSymbol, ContextReferenceSymbol, \
                                      PackageReferenceSymbol, PackageSymbol
from pyVHDLModel.Warning       import CompileOrderCycleWarning, DesignUnitCycleWarning, DesignUnitOrderWarning

from tests.unit                import _entitySymbol, _subtypeSymbol, _warningsOfType


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _use(*packages: str) -> list[UseClause]:
	"""``use work.<package>.all;`` per package."""
	return [
		UseClause([AllPackageMembersReferenceSymbol(AllName(SelectedName(package, SimpleName("work"))))])
		for package in packages
	]


def _document(path: str, *designUnits: DesignUnit) -> Document:
	"""A document with design units."""
	document = Document(Path(path))
	for designUnit in designUnits:
		document.AddDesignUnit(designUnit)

	return document


def _design(*documents: Document) -> Design:
	"""A design with the library ``std`` and library ``lib`` holding the documents; not analyzed."""
	design = Design("design")
	design.LoadStdLibrary()
	library = design.GetLibrary("lib")
	for document in documents:
		design.AddDocument(document, library)

	return design


def _twoDocuments() -> tuple[Document, Document]:
	"""``a.vhdl``: package ``P``, entity ``E2`` using ``Q``; ``b.vhdl``: package ``Q``, entity ``E1`` using ``P``."""
	return (
		_document("a.vhdl", Package("P"), Entity("E2", _use("Q"))),
		_document("b.vhdl", Package("Q"), Entity("E1", _use("P")))
	)


def _analyze(design: Design) -> list:
	"""Analyze a design; return the collected warnings."""
	with WarningCollector() as collector:
		design.Analyze()

	return list(collector.Warnings)


def _order(design: Design) -> list[str]:
	"""The identifiers of the design units of the documents, in the order the object analysis visits them."""
	return [designUnit.Identifier for designUnit in design._analysisOrder]


class DocumentCycles(Testcase):
	"""Documents depending on each other: a critical warning per cycle, the design units are analyzed in their order."""

	def test_TwoDocuments(self) -> None:
		a, b =   _twoDocuments()
		design = _design(a, b)

		warnings = _analyze(design)

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], CompileOrderCycleWarning)
		self.assertEqual(
			"Documents 'a.vhdl', 'b.vhdl' depend on each other in a cycle: they have no compile order.",
			str(warnings[0])
		)
		self.assertTupleEqual((a, b), warnings[0].Documents)
		self.assertListEqual(["P", "Q", "E2", "E1"], _order(design))
		self.assertTupleEqual(((a, b), ), design.CompileOrderGraph["cycles"])

	def test_ThreeDocuments(self) -> None:
		"""``a.vhdl`` uses ``c.vhdl``, ``c.vhdl`` uses ``b.vhdl``, ``b.vhdl`` uses ``a.vhdl``."""
		a =      _document("a.vhdl", Package("P"), Entity("EA", _use("R")))
		b =      _document("b.vhdl", Package("Q", _use("P")))
		c =      _document("c.vhdl", Package("R", _use("Q")))
		design = _design(a, b, c)

		warnings = _analyze(design)

		self.assertEqual(1, len(warnings))
		self.assertTupleEqual((a, b, c), warnings[0].Documents)
		self.assertListEqual(["P", "Q", "R", "EA"], _order(design))

	def test_IndependentCycles(self) -> None:
		"""Two cycles of two documents each: one warning per cycle."""
		a, b =   _twoDocuments()
		c =      _document("c.vhdl", Package("R"), Entity("EC", _use("S")))
		d =      _document("d.vhdl", Package("S"), Entity("ED", _use("R")))
		design = _design(a, b, c, d)

		warnings = _analyze(design)

		self.assertListEqual([(a, b), (c, d)], [warning.Documents for warning in warnings])

	def test_SelfDependency(self) -> None:
		"""An entity using a package declared before it in the same document: no cycle."""
		design = _design(_document("s.vhdl", Package("R"), Entity("E3", _use("R"))))

		warnings = _analyze(design)

		self.assertListEqual([], warnings)
		self.assertListEqual(["R", "E3"], _order(design))
		self.assertTupleEqual((), design.CompileOrderGraph["cycles"])

	def test_WithoutCollector(self) -> None:
		"""A critical warning without a collector raises: the analysis stops after the dependency analysis."""
		design = _design(*_twoDocuments())

		with self.assertRaises(UnhandledCriticalWarningError) as context:
			design.Analyze()

		self.assertIsInstance(context.exception.__cause__, CompileOrderCycleWarning)
		self.assertTrue(design.CompileOrderGraph["computed"])


class IterateDocumentsInCompileOrder(Testcase):
	def test_Cycle(self) -> None:
		"""Documents depending on each other have no compile order."""
		a, b =   _twoDocuments()
		design = _design(a, b)
		_analyze(design)

		with self.assertRaises(CompileOrderCycleError) as context:
			list(design.IterateDocumentsInCompileOrder())

		self.assertEqual("Compile order has 1 cycle(s): documents depend on each other.", str(context.exception))
		self.assertListEqual(["Cycle: a.vhdl, b.vhdl"], context.exception.__notes__)
		self.assertTupleEqual(((a, b), ), context.exception.Cycles)
		self.assertIsInstance(context.exception, CycleError)
		self.assertIsInstance(context.exception, VHDLModelException)

	def test_NoCycle(self) -> None:
		"""A document using a package of another document is iterated after it."""
		a =      _document("a.vhdl", Entity("E", _use("P")))
		b =      _document("b.vhdl", Package("P"))
		design = _design(a, b)
		_analyze(design)

		self.assertListEqual([b, a], list(design.IterateDocumentsInCompileOrder()))


class DesignUnitCycles(Testcase):
	"""Design units depending on each other: a critical warning per cycle, the analysis completes."""

	def test_OneDocument(self) -> None:
		"""Package ``U`` uses ``V``, ``V`` uses ``U``, both in ``u.vhdl``: the documents have a compile order."""
		u =      Package("U", _use("V"))
		v =      Package("V", _use("U"))
		design = _design(_document("u.vhdl", u, v))

		warnings = _analyze(design)

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], DesignUnitCycleWarning)
		self.assertEqual(
			"Design units 'lib.U', 'lib.V' depend on each other in a cycle: they have no order of analysis.",
			str(warnings[0])
		)
		self.assertTupleEqual((u, v), warnings[0].DesignUnits)
		self.assertEqual(1, len(list(design.IterateDocumentsInCompileOrder())))

	def test_TwoDocuments(self) -> None:
		"""Package ``U`` in ``u.vhdl`` uses ``V`` in ``v.vhdl`` and vice versa: a cycle of documents and of design units."""
		u =      Package("U", _use("V"))
		v =      Package("V", _use("U"))
		design = _design(_document("u.vhdl", u), _document("v.vhdl", v))

		warnings = _analyze(design)

		self.assertEqual(1, len(_warningsOfType(warnings, CompileOrderCycleWarning)))
		self.assertListEqual(
			[(u, v)],
			[warning.DesignUnits for warning in _warningsOfType(warnings, DesignUnitCycleWarning)]
		)

	def test_Contexts(self) -> None:
		"""Contexts ``C1`` and ``C2`` reference each other."""
		c1 =     Context("C1", [ContextReference([ContextReferenceSymbol(SelectedName("C2", SimpleName("work")))])])
		c2 =     Context("C2", [ContextReference([ContextReferenceSymbol(SelectedName("C1", SimpleName("work")))])])
		design = _design(_document("c.vhdl", c1, c2))

		warnings = _analyze(design)

		self.assertListEqual(
			[(c1, c2)],
			[warning.DesignUnits for warning in _warningsOfType(warnings, DesignUnitCycleWarning)]
		)


class DesignUnitOrder(Testcase):
	"""
	A design unit referencing a primary unit declared after it in the same document: a critical warning per design unit
	(IEEE Std 1076-2008, 13.1 and 13.5). GHDL can't analyze such a document (``ghdl -a``).
	"""

	def test_UseClause(self) -> None:
		"""The object analysis visits the package first, the document is ordered."""
		entity =   Entity("E", _use("P"))
		package =  Package("P")
		document = _document("d.vhdl", entity, package)
		design =   _design(document)

		warnings = _analyze(design)

		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], DesignUnitOrderWarning)
		self.assertEqual(
			"Entity 'E' references Package 'P' declared after it in document 'd.vhdl'.",
			str(warnings[0])
		)
		self.assertIs(entity, warnings[0].DesignUnit)
		self.assertTupleEqual((package, ), warnings[0].PrimaryUnits)
		self.assertListEqual(["P", "E"], _order(design))
		self.assertListEqual([document], list(design.IterateDocumentsInCompileOrder()))

	def test_SeveralPrimaryUnits(self) -> None:
		"""One warning per design unit, naming the later packages in the document's order, a package used twice once."""
		entity = Entity("E", _use("R", "P", "Q", "P"))
		q =      Package("Q")
		r =      Package("R")
		design = _design(_document("d.vhdl", Package("P"), entity, q, r))

		warnings = _analyze(design)

		self.assertEqual(1, len(warnings))
		self.assertTupleEqual((q, r), warnings[0].PrimaryUnits)
		self.assertEqual(
			"Entity 'E' references Package 'Q', Package 'R' declared after it in document 'd.vhdl'.",
			str(warnings[0])
		)

	def test_SeveralDesignUnits(self) -> None:
		"""The warnings are in the order of the design units."""
		first =  Entity("E1", _use("P"))
		second = Entity("E2", _use("P"))
		design = _design(_document("d.vhdl", first, second, Package("P")))

		warnings = _analyze(design)

		self.assertListEqual([first, second], [warning.DesignUnit for warning in warnings])

	def test_Architecture(self) -> None:
		"""An architecture declared before its entity."""
		entity =       Entity("E")
		architecture = Architecture("rtl", _entitySymbol("E"))
		design =       _design(_document("d.vhdl", architecture, entity))

		warnings = _analyze(design)

		self.assertListEqual([(architecture, (entity, ))], [(w.DesignUnit, w.PrimaryUnits) for w in warnings])

	def test_PackageBody(self) -> None:
		"""A package body declared before its package."""
		package =     Package("P")
		packageBody = PackageBody(PackageSymbol(SimpleName("P")))
		design =      _design(_document("d.vhdl", packageBody, package))

		warnings = _analyze(design)

		self.assertListEqual([(packageBody, (package, ))], [(w.DesignUnit, w.PrimaryUnits) for w in warnings])

	def test_Context(self) -> None:
		"""An entity referencing a context declared after it."""
		context = Context("C")
		entity =  Entity("E", [ContextReference([ContextReferenceSymbol(SelectedName("C", SimpleName("work")))])])
		design =  _design(_document("d.vhdl", entity, context))

		warnings = _analyze(design)

		self.assertListEqual([(entity, (context, ))], [(w.DesignUnit, w.PrimaryUnits) for w in warnings])

	def test_GenericPackageBody(self) -> None:
		"""The body of a generic package may follow a package instantiation: a package body is no primary unit."""
		generic =  Package("GP", genericItems=[GenericTypeInterfaceItem("T")])
		instance = PackageInstantiation(
			"IP",
			PackageReferenceSymbol(SelectedName("GP", SimpleName("work"))),
			genericAssociationItems=[GenericAssociationItem(SimpleName("T"), _subtypeSymbol("bit"))]
		)
		design =   _design(_document("d.vhdl", generic, instance, PackageBody(PackageSymbol(SimpleName("GP")))))

		self.assertListEqual([], _analyze(design))

	def test_OtherDocument(self) -> None:
		"""A package in a later document is a matter of the compile order."""
		design = _design(_document("a.vhdl", Entity("E", _use("P"))), _document("b.vhdl", Package("P")))

		self.assertListEqual([], _analyze(design))

	def test_Cycle(self) -> None:
		"""Design units of a cycle are reported as a cycle only, a design unit using them as declared too early."""
		entity = Entity("E", _use("U"))
		u =      Package("U", _use("V"))
		v =      Package("V", _use("U"))
		design = _design(_document("d.vhdl", entity, u, v))

		warnings = _analyze(design)

		self.assertEqual(2, len(warnings))
		self.assertEqual(1, len(_warningsOfType(warnings, DesignUnitCycleWarning)))
		self.assertListEqual(
			[(entity, (u, ))],
			[(w.DesignUnit, w.PrimaryUnits) for w in _warningsOfType(warnings, DesignUnitOrderWarning)]
		)

	def test_WithoutCollector(self) -> None:
		design = _design(_document("d.vhdl", Entity("E", _use("P")), Package("P")))

		with self.assertRaises(UnhandledCriticalWarningError) as context:
			design.Analyze()

		self.assertIsInstance(context.exception.__cause__, DesignUnitOrderWarning)


class AnalysisOrder(Testcase):
	def test_Reset(self) -> None:
		"""After ``ResetAnalysis()``, no order of analysis is computed."""
		design = _design(*_twoDocuments())
		_analyze(design)

		design.ResetAnalysis()

		self.assertListEqual([], design._analysisOrder)

	def test_PredefinedFirst(self) -> None:
		"""The design units of the predefined library ``std`` precede the design units of the documents."""
		design = _design(_document("a.vhdl", Package("P")))
		_analyze(design)

		self.assertListEqual(
			["standard", "textio", "env", "standard", "textio", "env", "p"],
			[designUnit.NormalizedIdentifier for designUnit in design._DesignUnitsInAnalysisOrder()]
		)
