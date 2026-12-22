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
Copy tests for the declared items of :mod:`pyVHDLModel.DesignUnit`: clauses, local packages, package bodies and
components.
"""
from pyTooling.Testing        import Testcase

from pyVHDLModel.Base         import Mode
from pyVHDLModel.DesignUnit   import Component, ContextReference, LibraryClause, Package, PackageBody, UseClause
from pyVHDLModel.Interface    import GenericConstantInterfaceItem, GenericGroup, GenericTypeInterfaceItem, \
                                     PortGroup, PortSimpleSignalInterfaceItem
from pyVHDLModel.Name         import SelectedName, SimpleName
from pyVHDLModel.Symbol       import ContextReferenceSymbol, LibraryReferenceSymbol, PackageSymbol

from tests.unit               import _Element, _subtypeSymbol
from tests.unit.Copy          import _copyAboveConstructor
from tests.unit.Visibility    import _constant, _use


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class CopyMethods(Testcase):
	def test_Constructor(self) -> None:
		"""The clauses, the package, the package body and the component have a ``Copy()`` calling their own constructor."""
		classes = (LibraryClause, UseClause, ContextReference, Package, PackageBody, Component)

		self.assertListEqual([], _copyAboveConstructor(classes))


class References(Testcase):
	def test_UseClause(self) -> None:
		"""``use work.p.all, work.q.c;``: the symbols are copies."""
		original = _use("work.p.all", "work.q.c")

		copy = original.Copy()

		self.assertIs(UseClause, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNone(copy.Original)
		self.assertEqual(str(original), str(copy))
		for originalSymbol, symbol in zip(original.Symbols, copy.Symbols):
			self.assertIs(originalSymbol.__class__, symbol.__class__)
			self.assertIsNot(originalSymbol, symbol)

	def test_LibraryClause(self) -> None:
		"""``library ieee;``: the symbol is a copy."""
		original = LibraryClause([LibraryReferenceSymbol(SimpleName("ieee"))])

		copy = original.Copy()

		self.assertIs(LibraryClause, type(copy))
		self.assertEqual("library ieee", str(copy))
		self.assertIsNot(original.Symbols[0], copy.Symbols[0])

	def test_ContextReference(self) -> None:
		"""``context ieee.ieee_std_context;``: the symbol is a copy."""
		original = ContextReference([ContextReferenceSymbol(SelectedName("ieee_std_context", SimpleName("ieee")))])

		copy = original.Copy()

		self.assertIs(ContextReference, type(copy))
		self.assertEqual("context ieee.ieee_std_context", str(copy))
		self.assertIsNot(original.Symbols[0], copy.Symbols[0])


class Packages(Testcase):
	def test_Copy(self) -> None:
		"""A local package: the generics, grouped as these are, and the declared items are copies."""
		generics = [GenericTypeInterfaceItem("T"), GenericConstantInterfaceItem(("N", ), Mode.In, _subtypeSymbol("T"))]
		original = Package(
			"local",
			genericItems=generics,
			declaredItems=[_use("work.p.all"), _constant("K", "T")],
			documentation="Documentation.",
			allowBlackbox=True,
			parent=_Element(),
			genericGroups=[GenericGroup(generics[:1], "Types", "Group documentation."), GenericGroup(generics[1:])]
		)

		copy = original.Copy()

		self.assertIs(Package, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNone(copy.Original)
		self.assertEqual("local", copy.Identifier)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertTrue(copy.AllowBlackbox)
		self.assertEqual(2, len(copy.DeclaredItems))
		for originalItem, item in zip(original.DeclaredItems, copy.DeclaredItems):
			self.assertIs(originalItem.__class__, item.__class__)
			self.assertIsNot(originalItem, item)
			self.assertIs(copy, item.Parent)

		self.assertEqual(2, len(copy.GenericItems))
		for originalItem, item in zip(original.GenericItems, copy.GenericItems):
			self.assertIs(originalItem.__class__, item.__class__)
			self.assertIsNot(originalItem, item)
			self.assertIs(copy, item.Parent)

		self.assertListEqual(["Types", None], [group.Identifier for group in copy.GenericGroups])
		self.assertEqual("Group documentation.", copy.GenericGroups[0].Documentation)
		self.assertListEqual(copy.GenericItems[:1], copy.GenericGroups[0].GenericItems)

	def test_Copy_ContextItems(self) -> None:
		"""A package with a context clause: the context items are copies."""
		library =  LibraryClause([LibraryReferenceSymbol(SimpleName("ieee"))])
		original = Package("p", [library, _use("ieee.std_logic_1164.all")])

		copy = original.Copy()

		self.assertEqual(2, len(copy.ContextItems))
		self.assertIs(LibraryClause, type(copy.LibraryReferences[0]))
		self.assertIs(UseClause, type(copy.PackageReferences[0]))
		for originalItem, item in zip(original.ContextItems, copy.ContextItems):
			self.assertIsNot(originalItem, item)


class PackageBodies(Testcase):
	def test_Copy(self) -> None:
		"""A local package body: the package symbol and the declared items are copies."""
		original = PackageBody(
			PackageSymbol(SimpleName("local")),
			declaredItems=[_constant("K", "natural")],
			documentation="Documentation.",
			parent=_Element()
		)

		copy = original.Copy()

		self.assertIs(PackageBody, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNone(copy.Original)
		self.assertEqual("local", copy.Identifier)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertIsNot(original.Package, copy.Package)
		self.assertIs(copy, copy.Package.Parent)
		self.assertEqual(1, len(copy.DeclaredItems))
		self.assertIsNot(original.DeclaredItems[0], copy.DeclaredItems[0])
		self.assertIs(copy, copy.DeclaredItems[0].Parent)


class Components(Testcase):
	def test_Copy(self) -> None:
		"""A component: the generics and the ports, grouped as these are, are copies; the copy isn't linked."""
		ports =    [
			PortSimpleSignalInterfaceItem(("a", ), Mode.In, _subtypeSymbol("bit")),
			PortSimpleSignalInterfaceItem(("b", ), Mode.Out, _subtypeSymbol("bit"))
		]
		original = Component(
			"comp",
			[GenericConstantInterfaceItem(("N", ), Mode.In, _subtypeSymbol("natural"))],
			ports,
			"Documentation.",
			True,
			_Element(),
			portGroups=[PortGroup(ports[:1], "Inputs"), PortGroup(ports[1:], "Outputs")]
		)

		copy = original.Copy()

		self.assertIs(Component, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNone(copy.Original)
		self.assertIsNone(copy.Entity)
		self.assertEqual("comp", copy.Identifier)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertTrue(copy.AllowBlackbox)
		self.assertEqual(1, len(copy.GenericItems))
		self.assertIsNot(original.GenericItems[0], copy.GenericItems[0])
		self.assertIs(copy, copy.GenericItems[0].Parent)
		self.assertEqual(2, len(copy.PortItems))
		for originalItem, item in zip(original.PortItems, copy.PortItems):
			self.assertIsNot(originalItem, item)
			self.assertIs(copy, item.Parent)

		self.assertListEqual(["Inputs", "Outputs"], [group.Identifier for group in copy.PortGroups])
		self.assertListEqual(copy.PortItems[1:], copy.PortGroups[1].PortItems)
