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
"""Tests for pyVHDLModel.IEEE.StdLogicTextIOPkg."""
from pyTooling.Testing       import Testcase
from pyTooling.Warning       import WarningCollector

from pyVHDLModel             import Design, IEEEFlavor, VHDLVersion
from pyVHDLModel.Base        import Mode
from pyVHDLModel.Declaration import Alias
from pyVHDLModel.Subprogram  import Procedure
from pyVHDLModel.IEEE        import Std_Logic_TextIO, Std_Logic_TextIO_Synopsys


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class StdLogicTextIOs(Testcase):
	"""Package ``ieee.std_logic_textio``: empty in VHDL-2008, aliases of procedures of ``ieee.std_logic_1164`` in 2019."""

	def test_Empty(self) -> None:
		"""The VHDL-2008 package declares nothing."""
		self.assertListEqual([], Std_Logic_TextIO().DeclaredItems)

	def test_Aliases_VHDL2019(self) -> None:
		"""VHDL-2019: ``alias READ is IEEE.std_logic_1164.READ [LINE, STD_ULOGIC];``: 12 aliases with a signature."""
		textIO =  Std_Logic_TextIO(VHDLVersion.VHDL2019)
		aliases = textIO.DeclaredItems

		self.assertListEqual(
			[*(["read"] * 4), *(["write"] * 2), *(["hread"] * 2), "hwrite", *(["oread"] * 2), "owrite"],
			[alias.Identifier for alias in aliases]
		)
		self.assertListEqual(
			[f"ieee.std_logic_1164.{alias.Identifier}" for alias in aliases],
			[str(alias.Name.Name) for alias in aliases]
		)
		self.assertListEqual(
			[
				"[line, std_ulogic]",
				"[line, std_ulogic, boolean]",
				"[line, std_ulogic_vector]",
				"[line, std_ulogic_vector, boolean]",
				"[line, std_ulogic, side, width]",
				"[line, std_ulogic_vector, side, width]",
				*([
					"[line, std_ulogic_vector]",
					"[line, std_ulogic_vector, boolean]",
					"[line, std_ulogic_vector, side, width]"
				] * 2)
			],
			[str(alias.Signature) for alias in aliases]
		)
		for alias in aliases:
			self.assertIsInstance(alias, Alias)
			self.assertIs(textIO, alias.Parent)
			self.assertIsNone(alias.Subtype)
			self.assertIs(alias, alias.Signature.Parent)
			self.assertIsNone(alias.Signature.ReturnType)
			self.assertTrue(alias.IsOverloadable)

		self.assertDictEqual({}, textIO.Procedures)

	def test_AnalyzeAliases_VHDL2019(self) -> None:
		"""
		The analysis of ``std``, ``ieee`` and the VITAL packages of VHDL-2019 raises no warning and resolves the name of
		each alias to the procedure of ``ieee.std_logic_1164`` of the signature's type profile, e.g.
		``READ [LINE, STD_ULOGIC]`` to the second overload of ``READ``.
		"""
		design = Design("design")
		design.LoadStdLibrary(VHDLVersion.VHDL2019)
		design.LoadIEEELibrary(VHDLVersion.VHDL2019)
		design.LoadVITALPackages()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		textIO =       design.Libraries["ieee"].Packages["std_logic_textio"]
		stdLogic1164 = design.Libraries["ieee"].Packages["std_logic_1164"]
		aliases =      textIO.DeclaredItems
		self.assertEqual(12, len(aliases))
		for alias in aliases:
			self.assertIn(alias.Name.Reference, stdLogic1164.Procedures[alias.Identifier])
			self.assertTrue(alias.Name.Reference.Signature.HasSameTypeProfile(alias.Signature))

		self.assertListEqual(
			[1, 0, 3, 2, 0, 1, 1, 0, 0, 1, 0, 0],
			[stdLogic1164.Procedures[alias.Identifier].index(alias.Name.Reference) for alias in aliases]
		)
		line, value = aliases[0].Signature.ParameterTypes
		self.assertIs(design.Libraries["std"].Packages["textio"].Types["line"], line.Reference)
		self.assertIs(stdLogic1164.Types["std_ulogic"], value.Reference)

	def test_AnalyzeAliases_VHDL2008(self) -> None:
		"""The VHDL-2008 package stays empty after the analysis."""
		design = Design("design")
		design.LoadStdLibrary()
		design.LoadIEEELibrary()
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		self.assertListEqual([], design.Libraries["ieee"].Packages["std_logic_textio"].DeclaredItems)


class StdLogicTextIOSynopsys(Testcase):
	"""Synopsys package ``ieee.std_logic_textio``."""

	def test_Declarations(self) -> None:
		"""21 procedures with the package as parent; the VHDL name is ``std_logic_textio``."""
		textIO =       Std_Logic_TextIO_Synopsys()
		declarations = textIO.DeclaredItems

		self.assertEqual("std_logic_textio", textIO.NormalizedIdentifier)
		self.assertEqual(21, len(declarations))
		for declaration in declarations:
			self.assertIsInstance(declaration, Procedure)
			self.assertIs(textIO, declaration.Parent)

	def test_Overloads(self) -> None:
		"""The number of overloads per designator."""
		self.assertDictEqual(
			{"read": 6, "write": 3, "hread": 4, "hwrite": 2, "oread": 4, "owrite": 2},
			{identifier: len(overloads) for identifier, overloads in Std_Logic_TextIO_Synopsys().Procedures.items()}
		)
		self.assertDictEqual({}, Std_Logic_TextIO_Synopsys().Functions)

	def test_Read(self) -> None:
		"""``READ(L:inout LINE; VALUE:out STD_ULOGIC; GOOD: out BOOLEAN)``"""
		read = Std_Logic_TextIO_Synopsys().Procedures["read"][1]

		self.assertListEqual([("L", ), ("VALUE", ), ("GOOD", )], [item.Identifiers for item in read.ParameterItems])
		self.assertListEqual([Mode.InOut, Mode.Out, Mode.Out], [item.Mode for item in read.ParameterItems])
		self.assertEqual("std_ulogic", read.ParameterItems[1].Subtype.Name.Identifier)

	def test_Write(self) -> None:
		"""``HWRITE(L:inout LINE; VALUE:in STD_LOGIC_VECTOR; JUSTIFIED:in SIDE := RIGHT; FIELD:in WIDTH := 0)``"""
		hwrite = Std_Logic_TextIO_Synopsys().Procedures["hwrite"][1]

		self.assertListEqual(
			["line", "std_logic_vector", "side", "width"],
			[item.Subtype.Name.Identifier for item in hwrite.ParameterItems]
		)
		self.assertEqual("right", hwrite.ParameterItems[2].DefaultExpression.Name.Identifier)
		self.assertEqual(0, hwrite.ParameterItems[3].DefaultExpression.Value)

	def test_Analyze(self) -> None:
		"""With the Synopsys flavor, every type mark resolves, e.g. ``LINE`` of ``std.textio``."""
		design = Design("design")
		design.LoadStdLibrary()
		design.LoadIEEELibrary(flavor=IEEEFlavor.Synopsys)
		with WarningCollector() as collector:
			design.Analyze()

		self.assertListEqual([], list(collector.Warnings))
		textIO = design.Libraries["ieee"].Packages["std_logic_textio"]
		line =   design.Libraries["std"].Packages["textio"].Types["line"]
		self.assertIsInstance(textIO, Std_Logic_TextIO_Synopsys)
		self.assertIs(line, textIO.Procedures["read"][0].ParameterItems[0].Subtype.Reference)
