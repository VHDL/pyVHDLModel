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
Copy tests for attribute declarations and attribute specifications (:mod:`pyVHDLModel.Declaration`).
"""
from pyTooling.Testing        import Testcase

from pyVHDLModel.Declaration  import Attribute, AttributeSpecification, EntityClass, AllEntityNameList, \
                                     OthersEntityNameList
from pyVHDLModel.Expression   import IntegerLiteral
from pyVHDLModel.Name         import SimpleName

from tests.unit               import _Element, _subtypeSymbol
from tests.unit.Copy          import _copyAboveConstructor


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class CopyMethods(Testcase):
	def test_Constructor(self) -> None:
		"""Attribute declarations, attribute specifications and entity name lists have a ``Copy()`` of their constructor."""
		self.assertListEqual(
			[],
			_copyAboveConstructor((Attribute, AttributeSpecification, AllEntityNameList, OthersEntityNameList))
		)


class Attributes(Testcase):
	def test_Copy(self) -> None:
		"""``attribute width : natural;``: the subtype is a copy."""
		original = Attribute("width", _subtypeSymbol("natural"), "Documentation.", _Element())

		copy = original.Copy()

		self.assertIs(Attribute, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNone(copy.Original)
		self.assertEqual("width", copy.Identifier)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertIsNot(original.Subtype, copy.Subtype)
		self.assertEqual("natural", str(copy.Subtype.Name))
		self.assertIs(copy, copy.Subtype.Parent)


class AttributeSpecifications(Testcase):
	def test_Copy(self) -> None:
		"""``attribute width of a, b : signal is 8;``: the names, the attribute name and the expression are copies."""
		original = AttributeSpecification(
			[SimpleName("a"), SimpleName("b")],
			SimpleName("width"),
			EntityClass.Signal,
			IntegerLiteral(8),
			"Documentation.",
			_Element()
		)

		copy = original.Copy()

		self.assertIs(AttributeSpecification, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNone(copy.Original)
		self.assertIs(EntityClass.Signal, copy.EntityClass)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertEqual(str(original), str(copy))
		self.assertIsNot(original.Attribute, copy.Attribute)
		self.assertIs(copy, copy.Attribute.Parent)
		self.assertIsNot(original.Expression, copy.Expression)
		self.assertIs(copy, copy.Expression.Parent)
		for originalName, name in zip(original.Identifiers, copy.Identifiers):
			self.assertIsNot(originalName, name)
			self.assertIs(copy, name.Parent)

	def test_Copy_All(self) -> None:
		"""``attribute keep of all : signal is true;``: the ``all`` entity name list is a copy."""
		original = AttributeSpecification(AllEntityNameList(), SimpleName("keep"), EntityClass.Signal, IntegerLiteral(1))

		copy = original.Copy()

		self.assertIsInstance(copy.Identifiers, AllEntityNameList)
		self.assertIsNot(original.Identifiers, copy.Identifiers)
		self.assertIs(copy, copy.Identifiers.Parent)
		self.assertEqual(str(original), str(copy))

	def test_Copy_Others(self) -> None:
		"""``attribute keep of others : signal is false;``: the ``others`` entity name list is a copy."""
		original = AttributeSpecification(OthersEntityNameList(), SimpleName("keep"), EntityClass.Signal, IntegerLiteral(0))

		copy = original.Copy()

		self.assertIsInstance(copy.Identifiers, OthersEntityNameList)
		self.assertIsNot(original.Identifiers, copy.Identifiers)
		self.assertIs(copy, copy.Identifiers.Parent)
		self.assertEqual(str(original), str(copy))
