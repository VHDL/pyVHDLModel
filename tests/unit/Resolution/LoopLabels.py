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
Loop labels (IEEE Std 1076-2008, 10.11 and 10.12): the analysis links a next or exit statement to the loop statement it
controls.

A loop label denotes an enclosing loop statement; without loop label, the innermost enclosing loop statement is
controlled.
"""
from pathlib                import Path

from pyTooling.Testing      import Testcase
from pyTooling.Warning      import WarningCollector

from pyVHDLModel            import Design, Document
from pyVHDLModel.Base       import SimpleRange, Direction
from pyVHDLModel.Concurrent import ProcessStatement
from pyVHDLModel.DesignUnit import Architecture, Entity
from pyVHDLModel.Exception  import LoopControlWarning
from pyVHDLModel.Expression import IntegerLiteral
from pyVHDLModel.Name       import SimpleName
from pyVHDLModel.Sequential import EndlessLoopStatement, ForLoopStatement, WhileLoopStatement, NextStatement, \
                                   ExitStatement, IfStatement, IfBranch, ElsifBranch, ElseBranch, CaseStatement, Case, \
                                   OthersCase, IndexedChoice, NullStatement, WaitStatement
from pyVHDLModel.Subprogram import ProcedureBody
from pyVHDLModel.Symbol     import LoopSymbol

from tests.unit             import _entitySymbol


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _loopSymbol(label: str) -> LoopSymbol:
	"""The loop label ``<label>`` of a next or exit statement."""
	return LoopSymbol(SimpleName(label))


def _design(*statements, declaredItems=()) -> Design:
	"""
	Library ``std`` and in library ``lib``: ``entity e`` and ``architecture rtl`` with
	``process is <declaredItems> begin <statements> end process;``
	"""
	process =  ProcessStatement(declaredItems=declaredItems, statements=statements)
	document = Document(Path("lib.vhdl"))
	document._AddDesignUnit(Entity("e"))
	document._AddDesignUnit(Architecture("rtl", _entitySymbol("e"), statements=[process]))

	design = Design("design")
	design.LoadStdLibrary()
	design.AddDocument(document, design.GetLibrary("lib"))
	return design


def _analyze(*statements, declaredItems=()) -> list:
	"""Analyze the design of :func:`_design`; return the collected warnings."""
	with WarningCollector() as collector:
		_design(*statements, declaredItems=declaredItems).Analyze()

	return list(collector.Warnings)


class Links(Testcase):
	"""A next or exit statement references the loop statement it controls."""

	def test_Innermost(self) -> None:
		"""``outer: loop inner: loop next; end loop; end loop;``"""
		statement = NextStatement()
		inner =     EndlessLoopStatement([statement], "inner")
		outer =     EndlessLoopStatement([inner], "outer")

		self.assertListEqual([], _analyze(outer))
		self.assertIs(inner, statement.Loop)

	def test_Unlabeled(self) -> None:
		"""``loop exit; end loop;``: the innermost loop doesn't need a label."""
		statement = ExitStatement()
		loop =      EndlessLoopStatement([statement])

		self.assertListEqual([], _analyze(loop))
		self.assertIs(loop, statement.Loop)

	def test_Label(self) -> None:
		"""``outer: for i in 0 to 3 loop inner: while 1 loop next outer; end loop; end loop;``"""
		loopSymbol = _loopSymbol("outer")
		statement =  NextStatement(loopLabel=loopSymbol)
		inner =      WhileLoopStatement(IntegerLiteral(1), [statement], "inner")
		rng =        SimpleRange(IntegerLiteral(0), IntegerLiteral(3), Direction.To)
		outer =      ForLoopStatement("i", rng, [inner], "outer")

		self.assertListEqual([], _analyze(outer))
		self.assertIs(outer, statement.Loop)
		self.assertIs(outer, loopSymbol.Loop)

	def test_Label_CaseInsensitive(self) -> None:
		"""``Outer: loop exit OUTER; end loop;``"""
		loopSymbol = _loopSymbol("OUTER")
		statement =  ExitStatement(loopLabel=loopSymbol)
		outer =      EndlessLoopStatement([statement], "Outer")

		self.assertListEqual([], _analyze(outer))
		self.assertIs(outer, loopSymbol.Loop)

	def test_IfBranches(self) -> None:
		"""``outer: loop if 1 then next outer; elsif 2 then exit; else next; end if; end loop;``"""
		statements = (NextStatement(loopLabel=_loopSymbol("outer")), ExitStatement(), NextStatement())
		outer = EndlessLoopStatement(
			[
				IfStatement(
					IfBranch(IntegerLiteral(1), [statements[0]]),
					[ElsifBranch(IntegerLiteral(2), [statements[1]])],
					ElseBranch([statements[2]])
				)
			],
			"outer"
		)

		self.assertListEqual([], _analyze(outer))
		for statement in statements:
			self.assertIs(outer, statement.Loop)

	def test_CaseAlternatives(self) -> None:
		"""``outer: loop case 1 is when 1 => next outer; when others => exit; end case; end loop;``"""
		statements = (NextStatement(loopLabel=_loopSymbol("outer")), ExitStatement())
		outer = EndlessLoopStatement(
			[
				CaseStatement(
					IntegerLiteral(1),
					[Case([IndexedChoice(IntegerLiteral(1))], [statements[0]]), OthersCase([statements[1]])]
				)
			],
			"outer"
		)

		self.assertListEqual([], _analyze(outer))
		for statement in statements:
			self.assertIs(outer, statement.Loop)

	def test_Procedure(self) -> None:
		"""``procedure p is begin l: loop exit l; end loop; end procedure;`` in the process' declarative part."""
		loopSymbol = _loopSymbol("l")
		loop =       EndlessLoopStatement([ExitStatement(loopLabel=loopSymbol)], "l")
		procedure =  ProcedureBody("p", statements=[loop])

		self.assertListEqual([], _analyze(WaitStatement(), declaredItems=[procedure]))
		self.assertIs(loop, loopSymbol.Loop)

	def test_Reset(self) -> None:
		"""``ResetAnalysis()`` unlinks the statements; analyzing again links them again."""
		loopSymbol = _loopSymbol("outer")
		labeled =    NextStatement(loopLabel=loopSymbol)
		unlabeled =  ExitStatement()
		outer =      EndlessLoopStatement([labeled, unlabeled], "outer")
		design =     _design(outer)

		design.Analyze()
		design.ResetAnalysis()
		self.assertIsNone(labeled.Loop)
		self.assertIsNone(loopSymbol.Loop)
		self.assertIsNone(unlabeled.Loop)

		design.Analyze()
		self.assertIs(outer, labeled.Loop)
		self.assertIs(outer, loopSymbol.Loop)
		self.assertIs(outer, unlabeled.Loop)


class Warnings(Testcase):
	"""A next or exit statement outside of the loop statement it controls is reported; it isn't linked."""

	def test_UnknownLabel(self) -> None:
		"""``inner: loop exit unknown; end loop;``"""
		loopSymbol = _loopSymbol("unknown")
		statement =  ExitStatement(loopLabel=loopSymbol)

		warnings = _analyze(EndlessLoopStatement([statement], "inner"))
		self.assertEqual(1, len(warnings))
		warning = warnings[0]
		self.assertIsInstance(warning, LoopControlWarning)
		self.assertIs(statement, warning.Statement)
		self.assertEqual(
			"Loop label 'unknown' of ExitStatement doesn't denote an enclosing loop statement.",
			str(warning)
		)
		self.assertListEqual(["Labels of the enclosing loop statements: 'inner'."], warning.__notes__)
		self.assertIsNone(statement.Loop)
		self.assertIsNone(loopSymbol.Loop)

	def test_NotEnclosing(self) -> None:
		"""``other: loop null; end loop; loop next other; end loop;``: the labeled loop doesn't enclose the statement."""
		loopSymbol = _loopSymbol("other")
		statement =  NextStatement(loopLabel=loopSymbol)

		warnings = _analyze(EndlessLoopStatement([NullStatement()], "other"), EndlessLoopStatement([statement]))
		self.assertEqual(1, len(warnings))
		warning = warnings[0]
		self.assertIsInstance(warning, LoopControlWarning)
		self.assertIs(statement, warning.Statement)
		self.assertEqual(
			"Loop label 'other' of NextStatement doesn't denote an enclosing loop statement.",
			str(warning)
		)
		self.assertListEqual(["No enclosing loop statement has a label."], warning.__notes__)
		self.assertIsNone(statement.Loop)
		self.assertIsNone(loopSymbol.Loop)

	def test_NotALoop(self) -> None:
		"""``lif: if 1 then next lif; end if;``: the label denotes an if statement."""
		statement = NextStatement(loopLabel=_loopSymbol("lif"))

		warnings = _analyze(IfStatement(IfBranch(IntegerLiteral(1), [statement]), label="lif"))
		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], LoopControlWarning)
		self.assertEqual("Loop label 'lif' of NextStatement doesn't denote an enclosing loop statement.", str(warnings[0]))
		self.assertIsNone(statement.Loop)

	def test_OutsideOfLoops(self) -> None:
		"""``next;`` directly in the process."""
		statement = NextStatement()

		warnings = _analyze(statement)
		self.assertEqual(1, len(warnings))
		warning = warnings[0]
		self.assertIsInstance(warning, LoopControlWarning)
		self.assertIs(statement, warning.Statement)
		self.assertEqual("NextStatement isn't inside a loop statement.", str(warning))
		self.assertIsNone(statement.Loop)

	def test_LoopOfTheProcess(self) -> None:
		"""``procedure p is begin exit outer; end procedure;`` declared in a process with ``outer: loop p; end loop;``"""
		statement = ExitStatement(loopLabel=_loopSymbol("outer"))
		procedure = ProcedureBody("p", statements=[statement])

		warnings = _analyze(EndlessLoopStatement([NullStatement()], "outer"), declaredItems=[procedure])
		self.assertEqual(1, len(warnings))
		self.assertIsInstance(warnings[0], LoopControlWarning)
		self.assertIs(statement, warnings[0].Statement)
		self.assertIsNone(statement.Loop)
