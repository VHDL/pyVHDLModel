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
#
"""
Copy tests for sequential statements (:mod:`pyVHDLModel.Sequential`) and their alternatives
(:mod:`pyVHDLModel.Common`).

A package instantiation copies a subprogram body depending on a generic: the copy has copies of its statements.
"""
from pyTooling.Testing           import Testcase

from pyVHDLModel                 import Common as CommonModule, Sequential as SequentialModule
from pyVHDLModel.Association     import ParameterAssociationItem
from pyVHDLModel.Base            import Direction, ModelEntity, SimpleRange, WaveformElement
from pyVHDLModel.Common          import ConditionalExpression, ConditionalWaveform, OthersSelectedExpression, \
                                        OthersSelectedWaveform, SelectedExpression, SelectedWaveform
from pyVHDLModel.Expression      import EqualExpression, IntegerLiteral, StringLiteral
from pyVHDLModel.Formatting.VHDL import VHDLWriter
from pyVHDLModel.Name            import SimpleName
from pyVHDLModel.Sequential      import Case, CaseStatement, ElseBranch, ElsifBranch, EndlessLoopStatement, \
                                        ExitStatement, ForLoopStatement, IfBranch, IfStatement, IndexedChoice, \
                                        NextStatement, NullStatement, OthersCase, RangedChoice, ReturnStatement, \
                                        SequentialAssertStatement, SequentialConditionalSignalAssignment, \
                                        SequentialConditionalVariableAssignment, SequentialProcedureCall, \
                                        SequentialReportStatement, SequentialSelectedSignalAssignment, \
                                        SequentialSelectedVariableAssignment, SequentialSimpleSignalAssignment, \
                                        SequentialVariableAssignment, SignalForceAssignment, SignalReleaseAssignment, \
                                        WaitStatement, WhileLoopStatement
from pyVHDLModel.Symbol          import LoopSymbol

from tests.unit                  import _Element, _signalSymbol, _variableSymbol
from tests.unit.Copy             import _object, _concreteModelClasses, _copyAboveConstructor


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _range() -> SimpleRange:
	"""``0 to 7``."""
	return SimpleRange(IntegerLiteral(0), IntegerLiteral(7), Direction.To)


class _CopyTestcase(Testcase):
	def _assertCopy(self, original: ModelEntity) -> ModelEntity:
		"""Copy a statement or an alternative, check the class, the missing parent and the VHDL text, return the copy."""
		original.Parent = _Element()

		copy = original.Copy()

		self.assertIs(type(original), type(copy))
		self.assertIsNot(original, copy)
		self.assertIsNone(copy.Parent)
		self.assertEqual(VHDLWriter().Format(original), VHDLWriter().Format(copy))
		return copy


class CopyMethods(Testcase):
	def test_Constructor(self) -> None:
		"""Every sequential statement class has a ``Copy()`` calling its own constructor."""
		classes = _concreteModelClasses(SequentialModule)

		self.assertIn(WaitStatement, classes)
		self.assertListEqual([], _copyAboveConstructor(classes))

	def test_Constructor_Common(self) -> None:
		"""Every alternative class of :mod:`pyVHDLModel.Common` has a ``Copy()`` calling its own constructor."""
		classes = _concreteModelClasses(CommonModule)

		self.assertIn(SelectedWaveform, classes)
		self.assertListEqual([], _copyAboveConstructor(classes))


class Assignments(_CopyTestcase):
	def test_SimpleSignal(self) -> None:
		"""``lbl : s <= '1' after 5;``: target and waveform elements are copies, label and documentation are kept."""
		original = SequentialSimpleSignalAssignment(
			_signalSymbol("s"),
			[WaveformElement(_object("a"), IntegerLiteral(5))],
			label="lbl",
			documentation="Comment."
		)

		copy = self._assertCopy(original)

		self.assertEqual("lbl", copy.Label)
		self.assertEqual("Comment.", copy.Documentation)
		self.assertIsNot(original.Target, copy.Target)
		self.assertIs(copy, copy.Target.Parent)
		self.assertIsNot(original.Waveform[0], copy.Waveform[0])
		self.assertIs(copy, copy.Waveform[0].Parent)

	def test_Variable(self) -> None:
		"""``v := 1;``: target and expression are copies."""
		original = SequentialVariableAssignment(_variableSymbol("v"), IntegerLiteral(1))

		copy = self._assertCopy(original)

		self.assertIsNone(copy.Label)
		self.assertIsNot(original.Target, copy.Target)
		self.assertIs(copy, copy.Expression.Parent)

	def test_ConditionalVariable(self) -> None:
		"""``v := 1 when c else 2;``: the alternatives are copies."""
		original = SequentialConditionalVariableAssignment(
			_variableSymbol("v"),
			[ConditionalExpression(IntegerLiteral(1), _object("c")), ConditionalExpression(IntegerLiteral(2))]
		)

		copy = self._assertCopy(original)

		self.assertEqual(2, len(copy.ConditionalExpressions))
		for originalAlternative, alternative in zip(original.ConditionalExpressions, copy.ConditionalExpressions):
			self.assertIsNot(originalAlternative, alternative)
			self.assertIs(copy, alternative.Parent)

	def test_ConditionalSignal(self) -> None:
		"""``s <= a when c else b;``: the alternatives are copies."""
		original = SequentialConditionalSignalAssignment(
			_signalSymbol("s"),
			[
				ConditionalWaveform([WaveformElement(_object("a"))], _object("c")),
				ConditionalWaveform([WaveformElement(_object("b"))])
			]
		)

		copy = self._assertCopy(original)

		self.assertEqual(2, len(copy.ConditionalWaveforms))
		for originalAlternative, alternative in zip(original.ConditionalWaveforms, copy.ConditionalWaveforms):
			self.assertIsNot(originalAlternative, alternative)
			self.assertIs(copy, alternative.Parent)

	def test_SelectedVariable(self) -> None:
		"""``with sel select v := 1 when 0, 2 when others;``: the selecting expression and the alternatives are copies."""
		original = SequentialSelectedVariableAssignment(
			_variableSymbol("v"),
			_object("sel"),
			[
				SelectedExpression([IndexedChoice(IntegerLiteral(0))], IntegerLiteral(1)),
				OthersSelectedExpression(IntegerLiteral(2))
			]
		)

		copy = self._assertCopy(original)

		self.assertIsNot(original.Expression, copy.Expression)
		for originalAlternative, alternative in zip(original.SelectedExpressions, copy.SelectedExpressions):
			self.assertIsNot(originalAlternative, alternative)
			self.assertIs(copy, alternative.Parent)

	def test_SelectedSignal(self) -> None:
		"""``with sel select s <= a when 0 to 7, b when others;``: the alternatives are copies."""
		original = SequentialSelectedSignalAssignment(
			_signalSymbol("s"),
			_object("sel"),
			[
				SelectedWaveform([RangedChoice(_range())], [WaveformElement(_object("a"))]),
				OthersSelectedWaveform([WaveformElement(_object("b"))])
			]
		)

		copy = self._assertCopy(original)

		self.assertIsNot(original.Expression, copy.Expression)
		for originalAlternative, alternative in zip(original.SelectedWaveforms, copy.SelectedWaveforms):
			self.assertIsNot(originalAlternative, alternative)
			self.assertIs(copy, alternative.Parent)

	def test_Force(self) -> None:
		"""``s <= force 1;``: target and expression are copies."""
		original = SignalForceAssignment(_signalSymbol("s"), IntegerLiteral(1))

		copy = self._assertCopy(original)

		self.assertIs(copy, copy.Target.Parent)
		self.assertIs(copy, copy.Expression.Parent)

	def test_Release(self) -> None:
		"""``s <= release;``: the target is a copy."""
		original = SignalReleaseAssignment(_signalSymbol("s"))

		copy = self._assertCopy(original)

		self.assertIsNot(original.Target, copy.Target)
		self.assertIs(copy, copy.Target.Parent)


class Alternatives(_CopyTestcase):
	def test_WaveformElement(self) -> None:
		"""``a after 5``: value and delay are copies."""
		original = WaveformElement(_object("a"), IntegerLiteral(5), _Element())

		copy = original.Copy()

		self.assertIs(WaveformElement, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNot(original.Expression, copy.Expression)
		self.assertIs(copy, copy.Expression.Parent)
		self.assertIs(copy, copy.After.Parent)

	def test_WaveformElement_WithoutDelay(self) -> None:
		original = WaveformElement(_object("a"))

		copy = original.Copy()

		self.assertIsNone(copy.After)

	def test_ConditionalWaveform(self) -> None:
		"""The waveform elements and the condition of an alternative are copies."""
		original = ConditionalWaveform([WaveformElement(_object("a"))], _object("c"), _Element())

		copy = original.Copy()

		self.assertIs(ConditionalWaveform, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIs(copy, copy.Waveform[0].Parent)
		self.assertIs(copy, copy.Condition.Parent)

	def test_ConditionalWaveform_Else(self) -> None:
		"""The final alternative has no condition."""
		copy = ConditionalWaveform([WaveformElement(_object("a"))]).Copy()

		self.assertIsNone(copy.Condition)

	def test_ConditionalExpression(self) -> None:
		"""The expression and the condition of an alternative are copies."""
		original = ConditionalExpression(IntegerLiteral(1), _object("c"), _Element())

		copy = original.Copy()

		self.assertIs(ConditionalExpression, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIs(copy, copy.Expression.Parent)
		self.assertIs(copy, copy.Condition.Parent)

	def test_ConditionalExpression_Else(self) -> None:
		copy = ConditionalExpression(IntegerLiteral(1)).Copy()

		self.assertIsNone(copy.Condition)

	def test_SelectedWaveform(self) -> None:
		"""The choices and the waveform elements of an alternative are copies."""
		original = SelectedWaveform([IndexedChoice(IntegerLiteral(0))], [WaveformElement(_object("a"))], _Element())

		copy = original.Copy()

		self.assertIs(SelectedWaveform, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNot(original.Choices[0], copy.Choices[0])
		self.assertIs(copy, copy.Choices[0].Parent)
		self.assertIs(copy, copy.Waveform[0].Parent)

	def test_OthersSelectedWaveform(self) -> None:
		original = OthersSelectedWaveform([WaveformElement(_object("a"))], _Element())

		copy = original.Copy()

		self.assertIs(OthersSelectedWaveform, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIs(copy, copy.Waveform[0].Parent)

	def test_SelectedExpression(self) -> None:
		"""The choices and the expression of an alternative are copies."""
		original = SelectedExpression([RangedChoice(_range())], IntegerLiteral(1), _Element())

		copy = original.Copy()

		self.assertIs(SelectedExpression, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIsNot(original.Choices[0].Range, copy.Choices[0].Range)
		self.assertIs(copy, copy.Choices[0].Parent)
		self.assertIs(copy, copy.Expression.Parent)

	def test_OthersSelectedExpression(self) -> None:
		original = OthersSelectedExpression(IntegerLiteral(1), _Element())

		copy = original.Copy()

		self.assertIs(OthersSelectedExpression, type(copy))
		self.assertIsNone(copy.Parent)
		self.assertIs(copy, copy.Expression.Parent)


class Calls(_CopyTestcase):
	def test_ProcedureCall(self) -> None:
		"""``lbl : p(a, x => b);``: procedure name and parameter associations are copies."""
		original = SequentialProcedureCall(
			_object("p"),
			[ParameterAssociationItem(None, _object("a")), ParameterAssociationItem(SimpleName("x"), _object("b"))],
			label="lbl"
		)

		copy = self._assertCopy(original)

		self.assertEqual("lbl", copy.Label)
		self.assertIsNot(original.Procedure, copy.Procedure)
		for originalItem, item in zip(original.ParameterAssociationItems, copy.ParameterAssociationItems):
			self.assertIsNot(originalItem, item)
			self.assertIs(copy, item.Parent)

	def test_ProcedureCall_WithoutParameters(self) -> None:
		copy = self._assertCopy(SequentialProcedureCall(_object("p")))

		self.assertListEqual([], copy.ParameterAssociationItems)


class Reports(_CopyTestcase):
	def test_Report(self) -> None:
		"""``report "x" severity note;``: message and severity are copies."""
		original = SequentialReportStatement(StringLiteral("x"), _object("note"))

		copy = self._assertCopy(original)

		self.assertIs(copy, copy.Message.Parent)
		self.assertIs(copy, copy.Severity.Parent)

	def test_Report_WithoutSeverity(self) -> None:
		copy = self._assertCopy(SequentialReportStatement(StringLiteral("x")))

		self.assertIsNone(copy.Severity)

	def test_Assert(self) -> None:
		"""``assert c report "x" severity error;``: condition, message and severity are copies."""
		original = SequentialAssertStatement(_object("c"), StringLiteral("x"), _object("error"))

		copy = self._assertCopy(original)

		self.assertIs(copy, copy.Condition.Parent)
		self.assertIs(copy, copy.Message.Parent)
		self.assertIs(copy, copy.Severity.Parent)

	def test_Assert_WithoutMessage(self) -> None:
		copy = self._assertCopy(SequentialAssertStatement(_object("c")))

		self.assertIsNone(copy.Message)
		self.assertIsNone(copy.Severity)


class IfStatements(_CopyTestcase):
	def test_If(self) -> None:
		"""``if a = 1 then ... elsif b then ... else ... end if;``: the branches and their statements are copies."""
		original = IfStatement(
			IfBranch(EqualExpression(_object("a"), IntegerLiteral(1)), [NullStatement()]),
			[ElsifBranch(_object("b"), [NullStatement()])],
			ElseBranch([NullStatement()], "Comment."),
			label="lbl"
		)

		copy = self._assertCopy(original)

		self.assertIsNot(original.IfBranch, copy.IfBranch)
		self.assertIs(copy, copy.IfBranch.Parent)
		self.assertIs(copy.IfBranch, copy.IfBranch.Condition.Parent)
		self.assertIs(copy.IfBranch, copy.IfBranch.Statements[0].Parent)
		for originalBranch, branch in zip(original.ElsIfBranches, copy.ElsIfBranches):
			self.assertIsNot(originalBranch, branch)
			self.assertIs(copy, branch.Parent)
			self.assertIs(branch, branch.Condition.Parent)

		self.assertIs(copy, copy.ElseBranch.Parent)
		self.assertIs(copy.ElseBranch, copy.ElseBranch.Statements[0].Parent)
		self.assertEqual("Comment.", copy.ElseBranch.Documentation)

	def test_If_WithoutElse(self) -> None:
		copy = self._assertCopy(IfStatement(IfBranch(_object("a"), [NullStatement()])))

		self.assertListEqual([], copy.ElsIfBranches)
		self.assertIsNone(copy.ElseBranch)


class CaseStatements(_CopyTestcase):
	def test_Case(self) -> None:
		"""``case sel is when 0 => ... when 1 to 7 => ... when others => ... end case;``: the alternatives are copies."""
		original = CaseStatement(
			_object("sel"),
			[
				Case([IndexedChoice(IntegerLiteral(0))], [NullStatement()]),
				Case([RangedChoice(_range())], [NullStatement()]),
				OthersCase([NullStatement()])
			]
		)

		copy = self._assertCopy(original)

		self.assertIsNot(original.SelectExpression, copy.SelectExpression)
		self.assertIs(OthersCase, type(copy.Cases[2]))
		for originalCase, case in zip(original.Cases, copy.Cases):
			self.assertIsNot(originalCase, case)
			self.assertIs(copy, case.Parent)
			self.assertIs(case, case.Statements[0].Parent)

		for case in copy.Cases[:2]:
			self.assertIs(case, case.Choices[0].Parent)


class Loops(_CopyTestcase):
	def test_Endless(self) -> None:
		"""``lbl : loop next lbl when c; end loop;``: the statements are copies."""
		original = EndlessLoopStatement([NextStatement(_object("c"), LoopSymbol(SimpleName("lbl")))], label="lbl")

		copy = self._assertCopy(original)

		self.assertIs(copy, copy.Statements[0].Parent)
		self.assertIsNot(original.Statements[0].LoopReference, copy.Statements[0].LoopReference)
		self.assertIs(copy.Statements[0], copy.Statements[0].LoopReference.Parent)

	def test_For(self) -> None:
		"""``for i in 0 to 7 loop exit; end loop;``: the range and the statements are copies."""
		original = ForLoopStatement("i", _range(), [ExitStatement()])

		copy = self._assertCopy(original)

		self.assertEqual("i", copy.LoopIndex)
		self.assertIsNot(original.Range, copy.Range)
		self.assertIs(copy, copy.Range.Parent)
		self.assertIs(ExitStatement, type(copy.Statements[0]))
		self.assertIsNone(copy.Statements[0].Condition)
		self.assertIsNone(copy.Statements[0].LoopReference)

	def test_While(self) -> None:
		"""``while c loop null; end loop;``: the condition and the statements are copies."""
		original = WhileLoopStatement(_object("c"), [NullStatement()])

		copy = self._assertCopy(original)

		self.assertIs(copy, copy.Condition.Parent)
		self.assertIs(copy, copy.Statements[0].Parent)


class OtherStatements(_CopyTestcase):
	def test_Null(self) -> None:
		copy = self._assertCopy(NullStatement("lbl", "Comment."))

		self.assertEqual("lbl", copy.Label)
		self.assertEqual("Comment.", copy.Documentation)

	def test_Return(self) -> None:
		"""``return a;``: the return value is a copy."""
		original = ReturnStatement(_object("a"))

		copy = self._assertCopy(original)

		self.assertIsNot(original.ReturnValue, copy.ReturnValue)
		self.assertIs(copy, copy.ReturnValue.Parent)

	def test_Return_WithoutValue(self) -> None:
		copy = self._assertCopy(ReturnStatement())

		self.assertIsNone(copy.ReturnValue)

	def test_Wait(self) -> None:
		"""``wait on clk until c for 5;``: sensitivity list, condition and timeout are copies."""
		original = WaitStatement([_signalSymbol("clk")], _object("c"), IntegerLiteral(5))

		copy = self._assertCopy(original)

		self.assertIsNot(original.SensitivityList[0], copy.SensitivityList[0])
		self.assertIs(copy, copy.SensitivityList[0].Parent)
		self.assertIs(copy, copy.Condition.Parent)
		self.assertIs(copy, copy.Timeout.Parent)

	def test_Wait_WithoutClauses(self) -> None:
		"""``wait;``: no sensitivity list, condition or timeout."""
		copy = self._assertCopy(WaitStatement())

		self.assertIsNone(copy.SensitivityList)
		self.assertIsNone(copy.Condition)
		self.assertIsNone(copy.Timeout)
