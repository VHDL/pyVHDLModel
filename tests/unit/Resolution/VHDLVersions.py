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
VHDL versions: the analysis reports a document whose VHDL version differs from the one of the predefined library std.
"""
from pathlib               import Path

from pyTooling.Testing     import Testcase
from pyTooling.Warning     import WarningCollector

from pyVHDLModel           import Design, Document, VHDLVersion
from pyVHDLModel.Exception import VHDLVersionWarning


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _analyze(design: Design) -> list:
	"""Analyze the design; return the collected warnings."""
	with WarningCollector() as collector:
		design.Analyze()

	return list(collector.Warnings)


class Versions(Testcase):
	"""One critical warning per document of another VHDL version than library ``std``."""

	def test_SameVersion(self) -> None:
		"""A VHDL-2019 document with the VHDL-2019 library ``std``: no warning."""
		design = Design("design")
		design.LoadStdLibrary(VHDLVersion.VHDL2019)
		design.AddDocument(Document(Path("a.vhdl"), vhdlVersion=VHDLVersion.VHDL2019), design.GetLibrary("lib"))

		self.assertListEqual([], _analyze(design))

	def test_Mismatch(self) -> None:
		"""A VHDL-2019 document with the VHDL-2008 library ``std``."""
		design =   Design("design")
		std =      design.LoadStdLibrary()
		document = Document(Path("a.vhdl"), vhdlVersion=VHDLVersion.VHDL2019)
		design.AddDocument(document, design.GetLibrary("lib"))

		warnings = [warning for warning in _analyze(design) if isinstance(warning, VHDLVersionWarning)]
		self.assertEqual(1, len(warnings))
		warning = warnings[0]
		self.assertIs(document, warning.Document)
		self.assertIs(std, warning.Library)
		self.assertEqual("Document 'a.vhdl' has VHDL version VHDL'19, the predefined library 'std' VHDL'08.", str(warning))
		self.assertListEqual(["Load the predefined libraries with the VHDL version of the documents."], warning.__notes__)

	def test_OnePerDocument(self) -> None:
		"""Two mismatching documents, one matching: two warnings."""
		design = Design("design")
		design.LoadStdLibrary()
		library = design.GetLibrary("lib")
		for name, vhdlVersion in (
			("a.vhdl", VHDLVersion.VHDL2019),
			("b.vhdl", VHDLVersion.VHDL2008),
			("c.vhdl", VHDLVersion.VHDL93)
		):
			design.AddDocument(Document(Path(name), vhdlVersion=vhdlVersion), library)

		warnings = [warning for warning in _analyze(design) if isinstance(warning, VHDLVersionWarning)]
		self.assertListEqual(["a.vhdl", "c.vhdl"], [warning.Document.Path.name for warning in warnings])

	def test_NoStd(self) -> None:
		"""Without the predefined library ``std``, nothing is checked."""
		design = Design("design")
		design.AddDocument(Document(Path("a.vhdl"), vhdlVersion=VHDLVersion.VHDL2019), design.GetLibrary("lib"))
		with WarningCollector() as collector:
			design.CheckVHDLVersions()

		self.assertListEqual([], list(collector.Warnings))
