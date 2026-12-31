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
"""
This module contains the data model of state machines extracted from VHDL.

.. seealso::

   :class:`~pyVHDLModel.Analysis.StateMachines.VHDLStateMachineExtractor`
      |rarr| Extract state machines from the processes of an architecture.
   :mod:`pyTooling.StateMachine`
      |rarr| The data structure for state machines.
"""
from __future__                      import annotations

from typing                          import Any, Hashable, Iterable, Mapping, Optional as Nullable

from pyTooling.Common                import getFullyQualifiedName
from pyTooling.Decorators            import export, readonly
from pyTooling.StateMachine          import Action, State, StateMachine, Transition

from pyVHDLModel.Analysis.Attributes import AttributeValue
from pyVHDLModel.DesignUnit          import Architecture
from pyVHDLModel.Object              import Signal, Variable
from pyVHDLModel.Sequential          import SequentialStatement


@export
class VHDLTransition(Transition):
	"""
	Represents a transition of a state machine extracted from VHDL.

	The condition is VHDL text. The assignments of the next state are the origin of the transition: if the parser stores
	positions, they have the position in the source file.
	"""

	_statements: tuple[SequentialStatement, ...]  #: The statements assigning the next state.

	def __init__(
		self,
		source:        State,
		destination:   State,
		condition:     Nullable[str] = None,
		*,
		statements:    Nullable[Iterable[SequentialStatement]] = None,
		actions:       Nullable[Iterable[Action]] = None,
		implicit:      bool = False,
		keyValuePairs: Nullable[Mapping[Hashable, Any]] = None,
		parent:        Nullable[StateMachine] = None
	) -> None:
		"""
		Initializes a transition.

		:param source:        Source state of the transition.
		:param destination:   Destination state of the transition.
		:param condition:     Optional, condition of the transition as VHDL text. ``None`` means always. Default: ``None``.
		:param statements:    Optional, the statements assigning the next state. Default: ``None``, no statements.
		:param actions:       Optional, Mealy actions of the transition. Default: ``None``.
		:param implicit:      Optional, ``True``, if the state is kept, because no other state is assigned. Default:
		                      ``False``.
		:param keyValuePairs: Optional, mapping (dictionary) of key-value-pairs. Default: ``None``.
		:param parent:        Optional, state machine the transition is added to. Default: the state machine of the source
		                      state.
		:raises TypeError:    If parameter 'statements' is not iterable.
		"""
		super().__init__(
			source, destination, condition, actions=actions, implicit=implicit, keyValuePairs=keyValuePairs, parent=parent
		)

		if statements is None:
			self._statements = ()
		elif not isinstance(statements, Iterable):
			ex = TypeError("Parameter 'statements' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(statements)}'.")
			raise ex
		else:
			self._statements = tuple(statements)

	@readonly
	def Statements(self) -> tuple[SequentialStatement, ...]:
		"""
		Read-only property to access the statements assigning the next state (:attr:`_statements`).

		:returns: A tuple containing the assignments, in source order; empty, if no statement assigns a next state.
		"""
		return self._statements


@export
class VHDLStateMachine(StateMachine):
	"""
	Represents a state machine extracted from VHDL.

	The ID of a state is the name of its enumeration literal or constant, or a literal as VHDL text. The state's value is
	the encoding, if a constant declares it. Conditions, targets and assigned values are VHDL text.
	"""

	_architecture:    Architecture                #: The architecture containing the state machine.
	_declaration:     Signal | Variable           #: The declaration of the state register.
	_stateSignal:     str                         #: Name of the state register.
	_nextStateSignal: Nullable[str]               #: Name of the next-state signal.
	_clock:           Nullable[str]               #: The clock edge as VHDL text.
	_reset:           Nullable[str]               #: The reset condition as VHDL text.
	_isAsyncReset:    bool                        #: ``True``, if the reset doesn't depend on the clock edge.
	_marker:          Nullable[AttributeValue]    #: The attribute marking the state register.
	_attributes:      tuple[AttributeValue, ...]  #: The attributes specified for the state register by name.

	def __init__(
		self,
		stateSignal:     str,
		declaration:     Signal | Variable,
		architecture:    Architecture,
		*,
		nextStateSignal: Nullable[str] = None,
		clock:           Nullable[str] = None,
		reset:           Nullable[str] = None,
		isAsyncReset:    bool = False,
		marker:          Nullable[AttributeValue] = None,
		attributes:      Nullable[Iterable[AttributeValue]] = None
	) -> None:
		"""
		Initializes a state machine, named like its state register.

		:param stateSignal:     Name of the state register.
		:param declaration:     The declaration of the state register.
		:param architecture:    The architecture containing the state machine.
		:param nextStateSignal: Optional, name of the next-state signal. Default: ``None``.
		:param clock:           Optional, the clock edge as VHDL text. Default: ``None``.
		:param reset:           Optional, the reset condition as VHDL text. Default: ``None``, no reset.
		:param isAsyncReset:    Optional, ``True``, if the reset doesn't depend on the clock edge. Default: ``False``.
		:param marker:          Optional, the attribute marking the state register. Default: ``None``.
		:param attributes:      Optional, the attributes specified for the state register by name. Default: ``None``.
		"""
		super().__init__(stateSignal)

		self._architecture =    architecture
		self._declaration =     declaration
		self._stateSignal =     stateSignal
		self._nextStateSignal = nextStateSignal
		self._clock =           clock
		self._reset =           reset
		self._isAsyncReset =    isAsyncReset
		self._marker =          marker
		self._attributes =      () if attributes is None else tuple(attributes)

	@readonly
	def Architecture(self) -> Architecture:
		"""
		Read-only property to access the architecture containing the state machine (:attr:`_architecture`).

		:returns: The architecture.
		"""
		return self._architecture

	@readonly
	def Declaration(self) -> Signal | Variable:
		"""
		Read-only property to access the declaration of the state register (:attr:`_declaration`).

		:returns: The declaration of the signal, port or variable. It may declare several names.
		"""
		return self._declaration

	@readonly
	def StateSignal(self) -> str:
		"""
		Read-only property to access the name of the state register (:attr:`_stateSignal`).

		:returns: The name of the signal, port or variable.
		"""
		return self._stateSignal

	@readonly
	def NextStateSignal(self) -> Nullable[str]:
		"""
		Read-only property to access the name of the next-state signal (:attr:`_nextStateSignal`).

		:returns: The name of the signal or variable, or ``None`` if the state register is assigned directly.
		"""
		return self._nextStateSignal

	@readonly
	def Clock(self) -> Nullable[str]:
		"""
		Read-only property to access the clock edge as VHDL text (:attr:`_clock`).

		:returns: The condition of the clock edge, or ``None`` if not set.
		"""
		return self._clock

	@readonly
	def Reset(self) -> Nullable[str]:
		"""
		Read-only property to access the reset condition as VHDL text (:attr:`_reset`).

		:returns: The reset condition, or ``None`` if the state machine has no reset.
		"""
		return self._reset

	@readonly
	def IsAsyncReset(self) -> bool:
		"""
		Check if the reset is asynchronous (:attr:`_isAsyncReset`).

		:returns: ``True``, if the reset doesn't depend on the clock edge.
		"""
		return self._isAsyncReset

	@readonly
	def Marker(self) -> Nullable[AttributeValue]:
		"""
		Read-only property to access the attribute marking the state register (:attr:`_marker`).

		:returns: The value of the marker attribute, or ``None`` if the state register was found by the heuristics.
		"""
		return self._marker

	@readonly
	def Attributes(self) -> tuple[AttributeValue, ...]:
		"""
		Read-only property to access the attributes of the state register (:attr:`_attributes`).

		:returns: A tuple containing the attribute values specified for the state register by name.
		"""
		return self._attributes
