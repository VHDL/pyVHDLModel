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
Copy tests for package instantiations (:mod:`pyVHDLModel.Instantiation`).
"""
from pyTooling.Testing         import Testcase

from pyVHDLModel.Association   import GenericAssociationItem
from pyVHDLModel.Instantiation import PackageInstantiation
from pyVHDLModel.Name          import SelectedName, SimpleName
from pyVHDLModel.Symbol        import PackageReferenceSymbol

from tests.unit                import _Element
from tests.unit.Copy           import _copyAboveConstructor, _object


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class CopyMethods(Testcase):
	def test_Constructor(self) -> None:
		"""The package instantiation has a ``Copy()`` calling its own constructor."""
		self.assertListEqual([], _copyAboveConstructor((PackageInstantiation, )))


class PackageInstantiations(Testcase):
	def test_Copy(self) -> None:
		"""``package inner is new work.gp generic map (T => integer);``: the reference and the associations are copies."""
		original = PackageInstantiation(
			"inner",
			PackageReferenceSymbol(SelectedName("gp", SimpleName("work"))),
			genericAssociationItems=[GenericAssociationItem(SimpleName("T"), _object("integer"))],
			documentation="Documentation.",
			parent=_Element()
		)

		copy = original.Copy()

		self.assertIs(PackageInstantiation, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNone(copy.Original)
		self.assertEqual("inner", copy.Identifier)
		self.assertEqual("Documentation.", copy.Documentation)
		self.assertIsNot(original.PackageReference, copy.PackageReference)
		self.assertIs(copy, copy.PackageReference.Parent)
		self.assertEqual("work.gp", str(copy.PackageReference.Name))
		self.assertEqual(1, len(copy.GenericAssociationItems))
		self.assertIsNot(original.GenericAssociationItems[0], copy.GenericAssociationItems[0])
		self.assertEqual(str(original.GenericAssociationItems[0]), str(copy.GenericAssociationItems[0]))
