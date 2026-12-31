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
"""Tests for the data model of state machines extracted from VHDL."""
from pyTooling.StateMachine                 import AssignmentAction, State
from pyTooling.Testing                      import Testcase

from pyVHDLModel.Analysis.Attributes        import AttributeValue
from pyVHDLModel.Analysis.StateMachineModel import VHDLStateMachine, VHDLTransition
from pyVHDLModel.Declaration                import AttributeSpecification, EntityClass
from pyVHDLModel.DesignUnit                 import Architecture
from pyVHDLModel.Expression                 import StringLiteral
from pyVHDLModel.Name                       import SimpleName

from tests.unit                             import _entitySymbol, _signal
from tests.unit.Analysis                    import _assign


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unitest <testcase module>'")
	exit(1)


class StateMachines(Testcase):
	def test_Required(self) -> None:
		declaration =  _signal("state", "T_STATE")
		architecture = Architecture("rtl", _entitySymbol("e"))
		machine =      VHDLStateMachine("state", declaration, architecture)

		self.assertEqual("state", machine.Name)
		self.assertEqual("state", machine.StateSignal)
		self.assertIs(declaration, machine.Declaration)
		self.assertIs(architecture, machine.Architecture)
		self.assertIsNone(machine.NextStateSignal)
		self.assertIsNone(machine.Clock)
		self.assertIsNone(machine.Reset)
		self.assertFalse(machine.IsAsyncReset)
		self.assertIsNone(machine.Marker)
		self.assertTupleEqual((), machine.Attributes)

	def test_Optional(self) -> None:
		architecture =  Architecture("rtl", _entitySymbol("e"))
		specification = AttributeSpecification(
			[SimpleName("state")], SimpleName("fsm_encoding"), EntityClass.Signal, StringLiteral("one_hot")
		)
		marker = AttributeValue(specification, specification.Identifiers[0], architecture, "\"one_hot\"")

		machine = VHDLStateMachine(
			"state", _signal("state", "T_STATE"), architecture, nextStateSignal="next_state", clock="rising_edge(clk)",
			reset="rst = '1'", isAsyncReset=True, marker=marker, attributes=[marker]
		)

		self.assertEqual("next_state", machine.NextStateSignal)
		self.assertEqual("rising_edge(clk)", machine.Clock)
		self.assertEqual("rst = '1'", machine.Reset)
		self.assertTrue(machine.IsAsyncReset)
		self.assertIs(marker, machine.Marker)
		self.assertTupleEqual((marker, ), machine.Attributes)


class Transitions(Testcase):
	def test_Transition(self) -> None:
		source =      State("S0")
		destination = State("S1")
		statement =   _assign("state", "S1")
		action =      AssignmentAction("y", "'1'")
		transition =  VHDLTransition(source, destination, "a = '1'", statements=[statement], actions=[action])
		hold =        VHDLTransition(source, source, implicit=True)

		self.assertIs(source, transition.Source)
		self.assertIs(destination, transition.Destination)
		self.assertEqual("a = '1'", transition.Condition)
		self.assertTupleEqual((statement, ), transition.Statements)
		self.assertTupleEqual((action, ), transition.Actions)
		self.assertFalse(transition.IsImplicit)

		self.assertIsNone(hold.Condition)
		self.assertTupleEqual((), hold.Statements)
		self.assertTrue(hold.IsImplicit)

	def test_Statements(self) -> None:
		with self.assertRaises(TypeError) as context:
			VHDLTransition(State("S0"), State("S1"), statements=1)

		self.assertEqual("Parameter 'statements' is not iterable.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)
