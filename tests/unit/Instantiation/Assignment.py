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
"""Tests for conditional/selected/force/release assignment statements (Concurrent.py, Sequential.py, Common.py)."""
from pyTooling.Testing      import Testcase

from pyVHDLModel.Name       import SimpleName
from pyVHDLModel.Symbol     import SignalSymbol, VariableSymbol, AggregateSymbol, SimpleObjectOrFunctionCallSymbol
from pyVHDLModel.Base       import WaveformElement, Mode, ForceMode
from pyVHDLModel.Expression import IntegerLiteral, CharacterLiteral, SimpleAggregateElement, PhysicalIntegerLiteral
from pyVHDLModel.Sequential import IndexedChoice, SequentialVariableAssignment, SequentialSimpleSignalAssignment, \
                                   SequentialConditionalVariableAssignment, SequentialConditionalSignalAssignment, \
                                   SequentialSelectedVariableAssignment, SequentialSelectedSignalAssignment, \
                                   SignalForceAssignment, SignalReleaseAssignment
from pyVHDLModel.Common     import ConditionalWaveform, ConditionalExpression, SelectedWaveform, \
                                   OthersSelectedWaveform, SelectedExpression, OthersSelectedExpression
from pyVHDLModel.Concurrent import ConcurrentSimpleSignalAssignment, ConcurrentConditionalSignalAssignment, \
                                   ConcurrentSelectedSignalAssignment

from tests.unit             import _signalSymbol, _variableSymbol


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


def _signals() -> AggregateSymbol:
	"""Aggregate of two signals as assignment target: ``(a, b)``."""
	return AggregateSymbol([SimpleAggregateElement(_signalSymbol("a")), SimpleAggregateElement(_signalSymbol("b"))])


def _variables() -> AggregateSymbol:
	"""Aggregate of two variables as assignment target: ``(a, b)``."""
	return AggregateSymbol([SimpleAggregateElement(_variableSymbol("a")), SimpleAggregateElement(_variableSymbol("b"))])


class ConditionalAndSelectedBuildingBlocks(Testcase):
	def test_ConditionalWaveform(self) -> None:
		condition = IntegerLiteral(1)
		waveform = [WaveformElement(CharacterLiteral("1"))]
		cw = ConditionalWaveform(waveform, condition)

		self.assertIs(condition, cw.Condition)
		self.assertEqual(1, len(cw.Waveform))

	def test_ConditionalWaveform_FinalBranch(self) -> None:
		"""The final ('else') branch has no condition."""
		cw = ConditionalWaveform([WaveformElement(CharacterLiteral("0"))])

		self.assertIsNone(cw.Condition)

	def test_ConditionalExpression(self) -> None:
		condition = IntegerLiteral(1)
		expression = CharacterLiteral("1")
		ce = ConditionalExpression(expression, condition)

		self.assertIs(expression, ce.Expression)
		self.assertIs(condition, ce.Condition)

	def test_SelectedWaveform(self) -> None:
		choice = IndexedChoice(IntegerLiteral(0))
		waveform = [WaveformElement(CharacterLiteral("1"))]
		sw = SelectedWaveform([choice], waveform)

		self.assertEqual(1, len(sw.Choices))
		self.assertEqual(1, len(sw.Waveform))

	def test_OthersSelectedWaveform(self) -> None:
		waveform = [WaveformElement(CharacterLiteral("0"))]
		osw = OthersSelectedWaveform(waveform)

		self.assertEqual(1, len(osw.Waveform))

	def test_SelectedExpression(self) -> None:
		choice = IndexedChoice(IntegerLiteral(0))
		expression = CharacterLiteral("1")
		se = SelectedExpression([choice], expression)

		self.assertEqual(1, len(se.Choices))
		self.assertIs(expression, se.Expression)

	def test_OthersSelectedExpression(self) -> None:
		expression = CharacterLiteral("0")
		ose = OthersSelectedExpression(expression)

		self.assertIs(expression, ose.Expression)

	def test_ToString_Conditional(self) -> None:
		"""``'1' after 5 ns, '0' after 10 ns when cond else '0'``; ``?`` marks the unresolved symbol ``cond``."""
		waveform =        ConditionalWaveform(
			[
				WaveformElement(CharacterLiteral("1"), PhysicalIntegerLiteral(5, "ns")),
				WaveformElement(CharacterLiteral("0"), PhysicalIntegerLiteral(10, "ns"))
			],
			SimpleObjectOrFunctionCallSymbol(SimpleName("cond"))
		)
		finalWaveform =   ConditionalWaveform([WaveformElement(CharacterLiteral("0"))])
		expression =      ConditionalExpression(CharacterLiteral("1"), SimpleObjectOrFunctionCallSymbol(SimpleName("cond")))
		finalExpression = ConditionalExpression(CharacterLiteral("0"))

		self.assertEqual("'1' after 5 ns, '0' after 10 ns when cond?", str(waveform))
		self.assertEqual("'0'", str(finalWaveform))
		self.assertEqual("'1' when cond?", str(expression))
		self.assertEqual("'0'", str(finalExpression))

	def test_ToString_Selected(self) -> None:
		"""``'1' after 5 ns when 0 | 1, '0' when others``"""
		waveform =         SelectedWaveform(
			[IndexedChoice(IntegerLiteral(0)), IndexedChoice(IntegerLiteral(1))],
			[WaveformElement(CharacterLiteral("1"), PhysicalIntegerLiteral(5, "ns"))]
		)
		othersWaveform =   OthersSelectedWaveform([WaveformElement(CharacterLiteral("0"))])
		expression =       SelectedExpression(
			[IndexedChoice(IntegerLiteral(0)), IndexedChoice(IntegerLiteral(1))],
			CharacterLiteral("1")
		)
		othersExpression = OthersSelectedExpression(CharacterLiteral("0"))

		self.assertEqual("'1' after 5 ns when 0 | 1", str(waveform))
		self.assertEqual("'0' when others", str(othersWaveform))
		self.assertEqual("'1' when 0 | 1", str(expression))
		self.assertEqual("'0' when others", str(othersExpression))


class ConcurrentAssignments(Testcase):
	def test_ConditionalSignalAssignment(self) -> None:
		"""
		``s <= '1' when cond else '0';``

		Regression test: this class was previously a bare stub accepting a single 'expression' parameter that didn't fit
		what a conditional signal assignment actually needs to store at all.
		"""
		cw1 = ConditionalWaveform([WaveformElement(CharacterLiteral("1"))], IntegerLiteral(1))
		cw2 = ConditionalWaveform([WaveformElement(CharacterLiteral("0"))])

		assignment = ConcurrentConditionalSignalAssignment("lbl", _signalSymbol("s"), [cw1, cw2])

		self.assertEqual(2, len(assignment.ConditionalWaveforms))
		self.assertIsNone(assignment.ConditionalWaveforms[-1].Condition)

	def test_SelectedSignalAssignment(self) -> None:
		"""``with sel select s <= '1' when 0, '0' when others;`` - same kind of stub as above."""
		sw = SelectedWaveform([IndexedChoice(IntegerLiteral(0))], [WaveformElement(CharacterLiteral("1"))])
		osw = OthersSelectedWaveform([WaveformElement(CharacterLiteral("0"))])

		assignment = ConcurrentSelectedSignalAssignment("lbl", _signalSymbol("s"), IntegerLiteral(0), [sw, osw])

		self.assertEqual(2, len(assignment.SelectedWaveforms))
		self.assertFalse(assignment.IsMatching)
		self.assertFalse(assignment.IsGuarded)

	def test_SelectedSignalAssignment_Matching(self) -> None:
		"""``with sel select? s <= '1' when "1-", '0' when others;`` (VHDL-2008)"""
		osw = OthersSelectedWaveform([WaveformElement(CharacterLiteral("0"))])

		assignment = ConcurrentSelectedSignalAssignment(
			"lbl", _signalSymbol("s"), IntegerLiteral(0), [osw], isMatching=True
		)

		self.assertTrue(assignment.IsMatching)

	def test_SelectedSignalAssignment_Matching_None(self) -> None:
		osw = OthersSelectedWaveform([WaveformElement(CharacterLiteral("0"))])

		with self.assertRaises(ValueError) as context:
			ConcurrentSelectedSignalAssignment("lbl", _signalSymbol("s"), IntegerLiteral(0), [osw], isMatching=None)

		self.assertEqual("Parameter 'isMatching' is None.", str(context.exception))

	def test_SelectedSignalAssignment_Matching_WrongType(self) -> None:
		osw = OthersSelectedWaveform([WaveformElement(CharacterLiteral("0"))])

		with self.assertRaises(TypeError) as context:
			ConcurrentSelectedSignalAssignment("lbl", _signalSymbol("s"), IntegerLiteral(0), [osw], isMatching="?")

		self.assertEqual("Parameter 'isMatching' is not of type 'bool'.", str(context.exception))

	def test_SelectedSignalAssignment_Guarded(self) -> None:
		"""``with sel select s <= guarded '0' when others;``"""
		osw =        OthersSelectedWaveform([WaveformElement(CharacterLiteral("0"))])
		assignment = ConcurrentSelectedSignalAssignment(None, _signalSymbol("s"), IntegerLiteral(0), [osw], isGuarded=True)

		self.assertTrue(assignment.IsGuarded)

	def test_ConditionalSignalAssignment_Guarded(self) -> None:
		"""``s <= guarded '0';`` as a conditional signal assignment."""
		cw =         ConditionalWaveform([WaveformElement(CharacterLiteral("0"))])
		assignment = ConcurrentConditionalSignalAssignment(None, _signalSymbol("s"), [cw], isGuarded=True)

		self.assertTrue(assignment.IsGuarded)

	def test_SimpleSignalAssignment_Guarded(self) -> None:
		"""``s <= guarded '0';``"""
		waveform =   [WaveformElement(CharacterLiteral("0"))]
		assignment = ConcurrentSimpleSignalAssignment(None, _signalSymbol("s"), waveform, isGuarded=True)

		self.assertTrue(assignment.IsGuarded)

	def test_Guarded_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			ConcurrentSimpleSignalAssignment(None, _signalSymbol("s"), [], isGuarded=None)

		self.assertEqual("Parameter 'isGuarded' is None.", str(context.exception))

	def test_Guarded_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			ConcurrentSimpleSignalAssignment(None, _signalSymbol("s"), [], isGuarded="guarded")

		self.assertEqual("Parameter 'isGuarded' is not of type 'bool'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)


class SequentialAssignments(Testcase):
	def test_SimpleVariableAssignment(self) -> None:
		"""``v := '1';``"""
		assignment = SequentialVariableAssignment(_variableSymbol("v"), CharacterLiteral("1"))

		self.assertEqual("'1'", str(assignment.Expression))

	def test_ConditionalVariableAssignment(self) -> None:
		"""``v := '1' when cond else '0';`` (VHDL-2008)"""
		ce1 = ConditionalExpression(CharacterLiteral("1"), IntegerLiteral(1))
		ce2 = ConditionalExpression(CharacterLiteral("0"))

		assignment = SequentialConditionalVariableAssignment(_variableSymbol("v"), [ce1, ce2])

		self.assertEqual(2, len(assignment.ConditionalExpressions))
		self.assertIsNotNone(assignment.Target)

	def test_ConditionalSignalAssignment(self) -> None:
		"""``s <= '1' when cond else '0';`` (sequential form, VHDL-2008)"""
		cw1 = ConditionalWaveform([WaveformElement(CharacterLiteral("1"))], IntegerLiteral(1))
		cw2 = ConditionalWaveform([WaveformElement(CharacterLiteral("0"))])

		assignment = SequentialConditionalSignalAssignment(_signalSymbol("s"), [cw1, cw2])

		self.assertEqual(2, len(assignment.ConditionalWaveforms))

	def test_SelectedVariableAssignment(self) -> None:
		"""``with sel select v := '1' when 0, '0' when others;``"""
		se = SelectedExpression([IndexedChoice(IntegerLiteral(0))], CharacterLiteral("1"))
		ose = OthersSelectedExpression(CharacterLiteral("0"))

		assignment = SequentialSelectedVariableAssignment(_variableSymbol("v"), IntegerLiteral(0), [se, ose])

		self.assertEqual(2, len(assignment.SelectedExpressions))
		self.assertFalse(assignment.IsMatching)

	def test_SelectedVariableAssignment_Matching(self) -> None:
		"""``with sel select? v := '1' when "1-", '0' when others;`` (VHDL-2008)"""
		ose = OthersSelectedExpression(CharacterLiteral("0"))

		assignment = SequentialSelectedVariableAssignment(_variableSymbol("v"), IntegerLiteral(0), [ose], isMatching=True)

		self.assertTrue(assignment.IsMatching)

	def test_SelectedSignalAssignment(self) -> None:
		"""``with sel select s <= '1' when 0, '0' when others;`` (sequential form)"""
		sw = SelectedWaveform([IndexedChoice(IntegerLiteral(0))], [WaveformElement(CharacterLiteral("1"))])
		osw = OthersSelectedWaveform([WaveformElement(CharacterLiteral("0"))])

		assignment = SequentialSelectedSignalAssignment(_signalSymbol("s"), IntegerLiteral(0), [sw, osw])

		self.assertEqual(2, len(assignment.SelectedWaveforms))
		self.assertFalse(assignment.IsMatching)

	def test_SelectedSignalAssignment_Matching(self) -> None:
		"""``with sel select? s <= '1' when "1-", '0' when others;`` (sequential form, VHDL-2008)"""
		osw = OthersSelectedWaveform([WaveformElement(CharacterLiteral("0"))])

		assignment = SequentialSelectedSignalAssignment(_signalSymbol("s"), IntegerLiteral(0), [osw], isMatching=True)

		self.assertTrue(assignment.IsMatching)

	def test_SignalForceAssignment(self) -> None:
		"""``s <= force '1';`` (VHDL-2008)"""
		assignment = SignalForceAssignment(_signalSymbol("s"), CharacterLiteral("1"))

		self.assertEqual("'1'", str(assignment.Expression))
		self.assertIsNone(assignment.ForceMode)

	def test_SignalForceAssignment_ForceModeIn(self) -> None:
		"""``s <= force in '1';`` (VHDL-2008)"""
		assignment = SignalForceAssignment(_signalSymbol("s"), CharacterLiteral("1"), forceMode=ForceMode.In)

		self.assertIs(ForceMode.In, assignment.ForceMode)

	def test_SignalForceAssignment_ForceModeOut(self) -> None:
		"""``s <= force out '1';`` (VHDL-2008)"""
		assignment = SignalForceAssignment(_signalSymbol("s"), CharacterLiteral("1"), forceMode=ForceMode.Out)

		self.assertIs(ForceMode.Out, assignment.ForceMode)

	def test_SignalForceAssignment_ForceModeNone(self) -> None:
		assignment = SignalForceAssignment(_signalSymbol("s"), CharacterLiteral("1"), forceMode=None)

		self.assertIsNone(assignment.ForceMode)

	def test_SignalForceAssignment_ForceMode_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			SignalForceAssignment(_signalSymbol("s"), CharacterLiteral("1"), forceMode=Mode.In)

		self.assertEqual("Parameter 'forceMode' is not of type 'ForceMode'.", str(context.exception))
		self.assertListEqual(["Got type 'pyVHDLModel.Base.Mode'."], context.exception.__notes__)

	def test_SignalReleaseAssignment(self) -> None:
		"""``s <= release;`` (VHDL-2008) - no expression at all."""
		assignment = SignalReleaseAssignment(_signalSymbol("s"))

		self.assertIsNotNone(assignment.Target)
		self.assertIsNone(assignment.ForceMode)

	def test_SignalReleaseAssignment_ForceModeIn(self) -> None:
		"""``s <= release in;`` (VHDL-2008)"""
		assignment = SignalReleaseAssignment(_signalSymbol("s"), forceMode=ForceMode.In)

		self.assertIs(ForceMode.In, assignment.ForceMode)

	def test_SignalReleaseAssignment_ForceModeOut(self) -> None:
		"""``s <= release out;`` (VHDL-2008)"""
		assignment = SignalReleaseAssignment(_signalSymbol("s"), forceMode=ForceMode.Out)

		self.assertIs(ForceMode.Out, assignment.ForceMode)

	def test_SignalReleaseAssignment_ForceMode_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			SignalReleaseAssignment(_signalSymbol("s"), forceMode="out")

		self.assertEqual("Parameter 'forceMode' is not of type 'ForceMode'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)


class Documentation(Testcase):
	def test_ConcurrentConditionalSignalAssignment(self) -> None:
		default = ConcurrentConditionalSignalAssignment(
			"lbl", _signalSymbol("s"), [ConditionalWaveform([WaveformElement(CharacterLiteral("1"))])]
		)
		documented = ConcurrentConditionalSignalAssignment(
			"lbl", _signalSymbol("s"), [ConditionalWaveform([WaveformElement(CharacterLiteral("1"))])],
			documentation="Comment."
		)

		self.assertIsNone(default.Documentation)
		self.assertEqual("Comment.", documented.Documentation)

	def test_ConcurrentSelectedSignalAssignment(self) -> None:
		default = ConcurrentSelectedSignalAssignment(
			"lbl", _signalSymbol("s"), IntegerLiteral(0), [OthersSelectedWaveform([WaveformElement(CharacterLiteral("1"))])]
		)
		documented = ConcurrentSelectedSignalAssignment(
			"lbl", _signalSymbol("s"), IntegerLiteral(0), [OthersSelectedWaveform([WaveformElement(CharacterLiteral("1"))])],
			documentation="Comment."
		)

		self.assertIsNone(default.Documentation)
		self.assertEqual("Comment.", documented.Documentation)

	def test_SequentialVariableAssignment(self) -> None:
		default =    SequentialVariableAssignment(_variableSymbol("v"), CharacterLiteral("1"))
		documented = SequentialVariableAssignment(_variableSymbol("v"), CharacterLiteral("1"), documentation="Comment.")

		self.assertIsNone(default.Documentation)
		self.assertEqual("Comment.", documented.Documentation)

	def test_SequentialConditionalVariableAssignment(self) -> None:
		default = SequentialConditionalVariableAssignment(
			_variableSymbol("v"), [ConditionalExpression(CharacterLiteral("1"))]
		)
		documented = SequentialConditionalVariableAssignment(
			_variableSymbol("v"), [ConditionalExpression(CharacterLiteral("1"))],
			documentation="Comment."
		)

		self.assertIsNone(default.Documentation)
		self.assertEqual("Comment.", documented.Documentation)

	def test_SequentialConditionalSignalAssignment(self) -> None:
		default = SequentialConditionalSignalAssignment(
			_signalSymbol("s"), [ConditionalWaveform([WaveformElement(CharacterLiteral("1"))])]
		)
		documented = SequentialConditionalSignalAssignment(
			_signalSymbol("s"), [ConditionalWaveform([WaveformElement(CharacterLiteral("1"))])],
			documentation="Comment."
		)

		self.assertIsNone(default.Documentation)
		self.assertEqual("Comment.", documented.Documentation)

	def test_SequentialSelectedVariableAssignment(self) -> None:
		default = SequentialSelectedVariableAssignment(
			_variableSymbol("v"), IntegerLiteral(0), [OthersSelectedExpression(CharacterLiteral("1"))]
		)
		documented = SequentialSelectedVariableAssignment(
			_variableSymbol("v"), IntegerLiteral(0), [OthersSelectedExpression(CharacterLiteral("1"))],
			documentation="Comment."
		)

		self.assertIsNone(default.Documentation)
		self.assertEqual("Comment.", documented.Documentation)

	def test_SequentialSelectedSignalAssignment(self) -> None:
		default = SequentialSelectedSignalAssignment(
			_signalSymbol("s"), IntegerLiteral(0), [OthersSelectedWaveform([WaveformElement(CharacterLiteral("1"))])]
		)
		documented = SequentialSelectedSignalAssignment(
			_signalSymbol("s"), IntegerLiteral(0), [OthersSelectedWaveform([WaveformElement(CharacterLiteral("1"))])],
			documentation="Comment."
		)

		self.assertIsNone(default.Documentation)
		self.assertEqual("Comment.", documented.Documentation)

	def test_SignalForceAssignment(self) -> None:
		default =    SignalForceAssignment(_signalSymbol("s"), CharacterLiteral("1"))
		documented = SignalForceAssignment(_signalSymbol("s"), CharacterLiteral("1"), documentation="Comment.")

		self.assertIsNone(default.Documentation)
		self.assertEqual("Comment.", documented.Documentation)

	def test_SignalReleaseAssignment(self) -> None:
		default =    SignalReleaseAssignment(_signalSymbol("s"))
		documented = SignalReleaseAssignment(_signalSymbol("s"), documentation="Comment.")

		self.assertIsNone(default.Documentation)
		self.assertEqual("Comment.", documented.Documentation)


class AggregateTargets(Testcase):
	def test_ConcurrentSimpleSignalAssignment(self) -> None:
		"""``(a, b) <= x;``"""
		target =     _signals()
		assignment = ConcurrentSimpleSignalAssignment(None, target, [WaveformElement(CharacterLiteral("1"))])

		self.assertIs(target, assignment.Target)
		self.assertIs(assignment, target.Parent)

	def test_ConcurrentConditionalSignalAssignment(self) -> None:
		"""``(a, b) <= x when cond else y;``"""
		target =     _signals()
		assignment = ConcurrentConditionalSignalAssignment(
			None, target, [ConditionalWaveform([WaveformElement(CharacterLiteral("1"))])]
		)

		self.assertIs(target, assignment.Target)

	def test_ConcurrentSelectedSignalAssignment(self) -> None:
		"""``with sel select (a, b) <= x when others;``"""
		target =     _signals()
		assignment = ConcurrentSelectedSignalAssignment(
			None, target, IntegerLiteral(0), [OthersSelectedWaveform([WaveformElement(CharacterLiteral("1"))])]
		)

		self.assertIs(target, assignment.Target)

	def test_SequentialSimpleSignalAssignment(self) -> None:
		"""``(a, b) <= x;`` (sequential form)"""
		target =     _signals()
		assignment = SequentialSimpleSignalAssignment(target, [WaveformElement(CharacterLiteral("1"))])

		self.assertIs(target, assignment.Target)
		self.assertIs(assignment, target.Parent)

	def test_SequentialConditionalSignalAssignment(self) -> None:
		"""``(a, b) <= x when cond else y;`` (sequential form)"""
		target =     _signals()
		assignment = SequentialConditionalSignalAssignment(
			target, [ConditionalWaveform([WaveformElement(CharacterLiteral("1"))])]
		)

		self.assertIs(target, assignment.Target)

	def test_SequentialSelectedSignalAssignment(self) -> None:
		"""``with sel select (a, b) <= x when others;`` (sequential form)"""
		target =     _signals()
		assignment = SequentialSelectedSignalAssignment(
			target, IntegerLiteral(0), [OthersSelectedWaveform([WaveformElement(CharacterLiteral("1"))])]
		)

		self.assertIs(target, assignment.Target)

	def test_SequentialVariableAssignment(self) -> None:
		"""``(a, b) := x;``"""
		target =     _variables()
		assignment = SequentialVariableAssignment(target, CharacterLiteral("1"))

		self.assertIs(target, assignment.Target)
		self.assertIs(assignment, target.Parent)

	def test_SequentialConditionalVariableAssignment(self) -> None:
		"""``(a, b) := x when cond else y;``"""
		target =     _variables()
		assignment = SequentialConditionalVariableAssignment(target, [ConditionalExpression(CharacterLiteral("1"))])

		self.assertIs(target, assignment.Target)

	def test_SequentialSelectedVariableAssignment(self) -> None:
		"""``with sel select (a, b) := x when others;``"""
		target =     _variables()
		assignment = SequentialSelectedVariableAssignment(
			target, IntegerLiteral(0), [OthersSelectedExpression(CharacterLiteral("1"))]
		)

		self.assertIs(target, assignment.Target)

	def test_SignalForceAssignment(self) -> None:
		"""``(a, b) <= force x;`` is an error (IEEE Std 1076-2008, 10.5.2.1)."""
		with self.assertRaises(TypeError) as context:
			SignalForceAssignment(_signals(), CharacterLiteral("1"))

		self.assertEqual("Parameter 'target' is not of type 'SignalSymbol'.", str(context.exception))

	def test_SignalReleaseAssignment(self) -> None:
		"""``(a, b) <= release;`` is an error (IEEE Std 1076-2008, 10.5.2.1)."""
		with self.assertRaises(TypeError) as context:
			SignalReleaseAssignment(_signals())

		self.assertEqual("Parameter 'target' is not of type 'SignalSymbol'.", str(context.exception))


class Targets(Testcase):
	def test_SignalTarget_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			SequentialSimpleSignalAssignment(None, [WaveformElement(CharacterLiteral("1"))])

		self.assertEqual("Parameter 'target' is None.", str(context.exception))

	def test_SignalTarget_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			ConcurrentSimpleSignalAssignment(None, _variableSymbol("v"), [WaveformElement(CharacterLiteral("1"))])

		self.assertEqual(
			"Parameter 'target' is not of type 'SignalSymbol' or 'AggregateSymbol'.",
			str(context.exception)
		)

	def test_VariableTarget_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			SequentialVariableAssignment(None, CharacterLiteral("1"))

		self.assertEqual("Parameter 'target' is None.", str(context.exception))

	def test_VariableTarget_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			SequentialVariableAssignment(_signalSymbol("s"), CharacterLiteral("1"))

		self.assertEqual(
			"Parameter 'target' is not of type 'VariableSymbol' or 'AggregateSymbol'.",
			str(context.exception)
		)

	def test_ConditionalVariableTarget_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			SequentialConditionalVariableAssignment(_signalSymbol("s"), [ConditionalExpression(CharacterLiteral("1"))])

		self.assertEqual(
			"Parameter 'target' is not of type 'VariableSymbol' or 'AggregateSymbol'.",
			str(context.exception)
		)

	def test_SelectedVariableTarget_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			SequentialSelectedVariableAssignment(
				_signalSymbol("s"), IntegerLiteral(0), [OthersSelectedExpression(CharacterLiteral("1"))]
			)

		self.assertEqual(
			"Parameter 'target' is not of type 'VariableSymbol' or 'AggregateSymbol'.",
			str(context.exception)
		)
