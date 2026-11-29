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
Deferred constants (IEEE Std 1076-2008, 4.8): the analysis links a deferred constant to its full declaration.

Each identifier of a deferred constant needs a constant declaration with the same identifier in the package body.
"""
from pyTooling.Testing      import Testcase
from pyTooling.Warning      import WarningCollector

from pyVHDLModel            import Design, VHDLVersion
from pyVHDLModel.DesignUnit import Package, PackageBody
from pyVHDLModel.Exception  import DeferredConstantWarning, NotImplementedWarning
from pyVHDLModel.Expression import IntegerLiteral
from pyVHDLModel.Name       import SimpleName
from pyVHDLModel.Object     import Constant, DeferredConstant
from pyVHDLModel.Symbol     import PackageSymbol

from tests.unit             import _subtypeSymbol
from tests.unit.Visibility  import _design


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _deferred(*identifiers: str) -> DeferredConstant:
	"""``constant <identifiers> : integer;``"""
	return DeferredConstant(identifiers, _subtypeSymbol("integer"))


def _full(*identifiers: str) -> Constant:
	"""``constant <identifiers> : integer := 1;``"""
	return Constant(identifiers, _subtypeSymbol("integer"), IntegerLiteral(1))


def _body(*declaredItems) -> PackageBody:
	"""``package body p is <declaredItems> end package body;``"""
	return PackageBody(PackageSymbol(SimpleName("p")), declaredItems=declaredItems)


def _analyze(*designUnits) -> list:
	"""Analyze the design units in library ``lib``; return the collected warnings."""
	with WarningCollector() as collector:
		_design(*designUnits, analyze=False).Analyze()

	return list(collector.Warnings)


class Links(Testcase):
	"""A deferred constant references its full declaration in the package body."""

	def test_Linked(self) -> None:
		"""``constant c : integer;`` completed by ``constant c : integer := 1;``"""
		deferredConstant = _deferred("c")
		fullConstant =     _full("c")
		warnings =         _analyze(Package("p", declaredItems=[deferredConstant]), _body(fullConstant))

		self.assertListEqual([], warnings)
		self.assertIs(fullConstant, deferredConstant.ConstantReference)

	def test_SeveralIdentifiers(self) -> None:
		"""``constant a, b : integer;`` completed by ``constant a, b : integer := 1;``"""
		deferredConstant = _deferred("a", "b")
		fullConstant =     _full("a", "b")
		warnings =         _analyze(Package("p", declaredItems=[deferredConstant]), _body(fullConstant))

		self.assertListEqual([], warnings)
		self.assertIs(fullConstant, deferredConstant.ConstantReference)

	def test_Reset(self) -> None:
		"""``ResetAnalysis()`` unlinks the deferred constant; analyzing again links it again."""
		deferredConstant = _deferred("c")
		fullConstant =     _full("c")
		design =           _design(Package("p", declaredItems=[deferredConstant]), _body(fullConstant))

		design.ResetAnalysis()
		self.assertIsNone(deferredConstant.ConstantReference)

		design.Analyze()
		self.assertIs(fullConstant, deferredConstant.ConstantReference)


class Warnings(Testcase):
	"""A deferred constant without full declaration is reported; it isn't linked."""

	def test_NoFullDeclaration(self) -> None:
		"""The package body declares no constant ``c``."""
		deferredConstant = _deferred("c")
		warnings =         _analyze(Package("p", declaredItems=[deferredConstant]), _body(_full("d")))

		self.assertEqual(1, len(warnings))
		warning = warnings[0]
		self.assertIsInstance(warning, DeferredConstantWarning)
		self.assertEqual("Deferred constant 'c' of package 'p' has no full declaration in its package body.", str(warning))
		self.assertIs(deferredConstant, warning.DeferredConstant)
		self.assertEqual("c", warning.Identifier)
		self.assertIsNone(deferredConstant.ConstantReference)

	def test_NoPackageBody(self) -> None:
		"""The package has no package body; each identifier is reported."""
		deferredConstant = _deferred("a", "b")
		warnings =         _analyze(Package("p", declaredItems=[deferredConstant]))

		self.assertListEqual(["a", "b"], [warning.Identifier for warning in warnings])
		for warning in warnings:
			self.assertIsInstance(warning, DeferredConstantWarning)
			self.assertIs(deferredConstant, warning.DeferredConstant)

		self.assertEqual(
			"Deferred constant 'a' of package 'p' has no full declaration: the package has no package body.",
			str(warnings[0])
		)
		self.assertIsNone(deferredConstant.ConstantReference)

	def test_SeveralFullDeclarations(self) -> None:
		"""``constant a, b : integer;`` completed by two constant declarations: not linked yet."""
		deferredConstant = _deferred("a", "b")
		warnings =         _analyze(Package("p", declaredItems=[deferredConstant]), _body(_full("a"), _full("b")))

		self.assertEqual(1, len(warnings))
		warning = warnings[0]
		self.assertIsInstance(warning, NotImplementedWarning)
		self.assertIs(deferredConstant, warning.Item)
		self.assertIsNone(deferredConstant.ConstantReference)


class PredefinedPackages(Testcase):
	"""The deferred constants of the predefined packages reference the full constants of their package bodies."""

	def test_Env_VHDL2019(self) -> None:
		"""``std.env.dir_separator``."""
		design = Design("design")
		std =    design.LoadStdLibrary(VHDLVersion.VHDL2019)
		with WarningCollector() as collector:
			design.Analyze()

		env = std.Packages["env"]
		self.assertListEqual([], list(collector.Warnings))
		self.assertIs(env.PackageBody.Constants["dir_separator"], env.DeferredConstants["dir_separator"].ConstantReference)

	def test_IEEE(self) -> None:
		"""``ieee.VITAL_Primitives`` and ``ieee.float_generic_pkg``."""
		design = Design("design")
		design.LoadStdLibrary()
		ieee =   design.LoadIEEELibrary()
		design.LoadVITALPackages()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		for packageIdentifier, constantIdentifier in (
			("vital_primitives",  "vitaldefdelay01"),
			("vital_primitives",  "vitaldefdelay01z"),
			("float_generic_pkg", "fphdlsynth_or_real")
		):
			package = ieee.Packages[packageIdentifier]
			self.assertIs(
				package.PackageBody.Constants[constantIdentifier],
				package.DeferredConstants[constantIdentifier].ConstantReference
			)
