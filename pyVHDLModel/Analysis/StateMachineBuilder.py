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
This module builds the state machine of a state register from the execution paths of the processes using it.
"""
from __future__                             import annotations

from typing                                 import Iterable, Mapping, Optional as Nullable

from pyTooling.Decorators                   import export, readonly
from pyTooling.MetaClasses                  import ExtendedType
from pyTooling.StateMachine                 import AssignmentAction, State
from pyTooling.Warning                      import WarningCollector

from pyVHDLModel.Analysis.Attributes        import AttributeValue
from pyVHDLModel.Analysis.Conditions        import ConditionLiteral, ConditionSplitter
from pyVHDLModel.Analysis.Names             import NameResolver, enclosingRegionOf
from pyVHDLModel.Analysis.Paths             import ChoiceCondition, ExecutionPath, ObjectKey, PathAssignment, \
                                                   PathCondition, ProcessScan, SimpleNameCollector
from pyVHDLModel.Analysis.StateMachineModel import VHDLStateMachine, VHDLTransition
from pyVHDLModel.Base                       import ExpressionUnion, ModelEntity
from pyVHDLModel.DesignUnit                 import Architecture
from pyVHDLModel.Expression                 import EqualExpression, InverseExpression, SubExpression, UnequalExpression
from pyVHDLModel.Interface                  import PortSignalInterfaceItem
from pyVHDLModel.Name                       import SimpleName
from pyVHDLModel.Object                     import BaseConstant, Signal, Variable, WithDefaultExpressionMixin
from pyVHDLModel.Sequential                 import CaseStatement, IndexedChoice, SequentialStatement, WaitStatement
from pyVHDLModel.Symbol                     import Symbol
from pyVHDLModel.Type                       import EnumeratedType
from pyVHDLModel.Warning                    import NotAStateValueWarning, StateMachineWarning, \
                                                   UnsupportedStateMachineWarning


_Reset = tuple[ExpressionUnion, str, tuple[ConditionLiteral, ...], bool]
"""
Reset of a state machine: a 4-tuple consisting of:

* The assigned value.
* The normalized value of the state.
* The reset conditions.
* ``True``, if the reset is asynchronous.
"""

_TransitionKey = tuple[str, str, bool, tuple[tuple[str, str], ...]]
"""
Properties of a transition: a 4-tuple consisting of:

* The normalized value of the source state.
* The normalized value of the destination state.
* ``True``, if the state is kept, because no other state is assigned.
* The Mealy actions, each a 2-tuple of target and value as VHDL text.
"""

_TransitionPath = tuple[ProcessScan, ExecutionPath, Nullable[PathAssignment]]
"""
Origin of a transition: a 3-tuple consisting of:

* The process.
* The execution path.
* The assignment of the next state, or ``None`` if the path assigns none.
"""


@export
class StateMachineBuilder(metaclass=ExtendedType, slots=True):
	"""
	Builds the state machine of a candidate for a state register.
	"""

	_architecture: Architecture                        #: The architecture.
	_register:     ObjectKey                           #: The candidate.
	_marker:       Nullable[AttributeValue]            #: The attribute marking the candidate.
	_attributes:   tuple[AttributeValue, ...]          #: The attributes specified for the candidate by name.
	_readers:      dict[ObjectKey, list[ProcessScan]]  #: Processes by selector of a case statement.
	_writers:      dict[ObjectKey, list[ProcessScan]]  #: Processes by assigned signal or variable.
	_pathLimit:    int                                 #: Maximum number of execution paths of a process.
	_resolver:     NameResolver                        #: Resolver for names in processes.
	_splitter:     ConditionSplitter                   #: Splits conditions into the clock edge and literals.
	_enumeration:  Nullable[EnumeratedType]            #: The candidate's enumerated type.
	_states:       dict[str, str]                      #: Names of the states by normalized value.
	_encodings:    dict[str, str]                      #: Encodings of the states by normalized value.
	_nextState:    Nullable[ObjectKey]                 #: The next-state signal.
	_warnings:     list[StateMachineWarning]           #: Warnings to raise for a found state machine.
	_reported:     set[int]                            #: Identities of model elements reported by a warning.

	def __init__(
		self,
		architecture: Architecture,
		register:     ObjectKey,
		marker:       Nullable[AttributeValue],
		attributes:   Iterable[AttributeValue],
		readers:      Mapping[ObjectKey, list[ProcessScan]],
		writers:      Mapping[ObjectKey, list[ProcessScan]],
		pathLimit:    int,
		resolver:     NameResolver
	) -> None:
		"""
		Initializes a builder.

		:param architecture: The architecture.
		:param register:     The candidate for a state register.
		:param marker:       The attribute marking the candidate, or ``None`` for the heuristics.
		:param attributes:   The attributes specified for the candidate by name.
		:param readers:      The scans of the processes, by selector of a case statement.
		:param writers:      The scans of the processes, by assigned signal or variable.
		:param pathLimit:    Maximum number of execution paths of a process.
		:param resolver:     The resolver for names in processes.
		"""
		super().__init__()

		self._architecture = architecture
		self._register =     register
		self._marker =       marker
		self._attributes =   tuple(attributes)
		self._readers =      dict(readers)
		self._writers =      dict(writers)
		self._pathLimit =    pathLimit
		self._resolver =     resolver
		self._splitter =     ConditionSplitter(resolver)
		self._enumeration =  resolver.EnumeratedTypeOf(register[0])
		self._states =       {}
		self._encodings =    {}
		self._nextState =    None
		self._warnings =     []
		self._reported =     set()

	def Build(self) -> Nullable[VHDLStateMachine]:
		"""
		Build the state machine.

		:returns: The state machine, or ``None`` if the candidate isn't a state register.
		"""
		if not self._AcceptValues():
			return None

		register =  self._register
		nextState = self._nextState
		target =    register if nextState is None else nextState

		registerScans =   self._writers[register]
		transitionScans = [scan for scan in self._writers[target] if nextState is None or self._Reads(scan)]
		outputScans =     [scan for scan in self._readers.get(register, ()) if scan not in transitionScans]

		allScans =        dict.fromkeys((*registerScans, *transitionScans, *outputScans))
		for scan in allScans:
			scan.EnumeratePaths(self._pathLimit, self._resolver)

		# The register: an assignment under a clock edge.
		clocks: dict[str, None] = {}
		for scan in registerScans:
			for path in scan.Paths:
				if (assignment := path._assignments.get(register[1])) is not None:
					if (clock := self._ClockOf(assignment, path)) is not None:
						clocks[clock] = None

		if len(clocks) == 0:
			return None
		elif len(clocks) > 1:
			self._WarnUnsupported(
				f"State register '{self._Name}' has several clocks: {', '.join(clocks)}. The first one is used."
			)

		self._CollectStates(allScans)

		resets = self._FindResets(registerScans, register)
		if len(resets) == 0 and nextState is not None:
			resets = self._FindResets(transitionScans, nextState)
		elif nextState is not None:
			for value, state, _, _ in resets[1:]:
				self._WarnUnsupported(
					f"State register '{self._Name}' is assigned '{self._states[state]}', which is neither the reset nor the "
					"next-state signal.",
					value
				)

		if len(resets) > 0:
			reset =         resets[0]
			resetLiterals = reset[2]
			resetText =     self._resolver.Format(self._splitter.JoinTerms((resetLiterals, )))
		else:
			reset =         None
			resetLiterals = ()
			resetText =     None

		machine = VHDLStateMachine(
			self._Name, register[0], self._architecture,
			nextStateSignal=None if nextState is None else nextState[0].GetIdentifier(nextState[1]),
			clock=next(iter(clocks)),
			reset=resetText,
			isAsyncReset=reset is not None and reset[3],
			marker=self._marker,
			attributes=self._attributes
		)
		for key, name in self._states.items():
			machine.AddState(State(name, value=self._encodings.get(key)))

		outputs = {}
		edges =   self._FindTransitions(machine, transitionScans, target, reset, outputs)
		if len(edges) == 0 or (self._marker is None and all(isKept for _, _, isKept, _ in edges)):
			return None

		enable = () if nextState is None else self._FindEnable(registerScans, resetLiterals)
		self._AddTransitions(machine, edges, resetLiterals, enable)
		self._AddOutputActions(machine, outputScans, outputs)
		for output in outputs:
			machine.AddOutput(output)

		initial = self._InitialState() if reset is None else reset[1]
		if initial is not None:
			machine.InitialState = machine.GetState(self._states[initial])

		for scan in allScans:
			scan.RaiseWarnings()

		for warning in self._warnings:
			WarningCollector.Raise(warning)

		return machine

	@readonly
	def _Name(self) -> str:
		"""
		Read-only property to return the name of the state register as declared.

		:returns: The name.
		"""
		return self._register[0].GetIdentifier(self._register[1])

	def _Warn(self, element: ModelEntity, warning: StateMachineWarning) -> None:
		"""
		Remember a warning, which is raised if a state machine is found. Each model element is reported once.

		:param element: The model element causing the warning.
		:param warning: The warning.
		"""
		if id(element) not in self._reported:
			self._reported.add(id(element))
			self._warnings.append(warning)

	def _WarnUnsupported(self, message: str, element: Nullable[ModelEntity] = None) -> None:
		"""
		Remember a warning about an unsupported part of the state machine.

		:param message: The warning's message.
		:param element: Optional, the unsupported model element. Default: ``None``, the declaration of the state register.
		"""
		element = self._register[0] if element is None else element
		self._Warn(element, UnsupportedStateMachineWarning(message, element=element, architecture=self._architecture))

	def _Reads(self, scan: ProcessScan) -> bool:
		"""
		Check if a process selects by the state register.

		For a marked state register, a condition of an if statement counts, too.

		:param scan: The scan of the process.
		:returns:    ``True``, if the process selects by the state register.
		"""
		if self._register in scan._selectors:
			return True

		return self._marker is not None and any(
			self._HasStateDecision(condition)
			for path in scan.EnumeratePaths(self._pathLimit, self._resolver)
			for condition in path._conditions
		)

	def _HasStateDecision(self, condition: PathCondition) -> bool:
		"""
		Check if a condition says something about the value of the state register.

		:param condition: The condition.
		:returns:         ``True``, if the condition selects states.
		"""
		return any(decision._subject == self._register[1] for decision in condition._decisions)

	def _IsStateCondition(self, condition: PathCondition) -> bool:
		"""
		Check if a condition does nothing but selecting states: it's no part of a transition's condition then.

		:param condition: The condition.
		:returns:         ``True``, if the condition selects states only.
		"""
		if not self._HasStateDecision(condition):
			return False
		elif isinstance(condition, ChoiceCondition):
			return True

		expression = condition._expression
		while isinstance(expression, (SubExpression, InverseExpression)):
			expression = expression._operand

		return isinstance(expression, (EqualExpression, UnequalExpression))

	def _StateOf(self, expression: Nullable[ExpressionUnion], place: ModelEntity) -> Nullable[str]:
		"""
		Return the state an expression denotes: an enumeration literal of the state register's type, otherwise a literal, a
		constant, or a name, which isn't declared in the design.

		:param expression: The expression, or ``None`` if it isn't known.
		:param place:      The process using the expression.
		:returns:          The normalized value of the state, or ``None`` if the expression isn't a state value.
		"""
		if expression is None:
			return None

		value = self._resolver.ValueOf(expression, place)
		if self._enumeration is not None:
			if any(literal.NormalizedDesignator == value._key for literal in self._enumeration._literals):
				return value._key

			return None
		elif value._isKnown:
			return value._key
		elif isinstance(expression, Symbol) and isinstance(expression._name, SimpleName):
			declaration = self._resolver.FindDeclaration(expression, place)
			if declaration is None or isinstance(declaration, BaseConstant):
				return value._key

		return None

	def _AcceptValues(self) -> bool:
		"""
		Check all values assigned to the candidate, and find the next-state signal.

		:returns: ``False``, if the candidate isn't a state register.
		"""
		nextStates: dict[ObjectKey, None] = {}
		isAssigned = False
		for scan in self._writers.get(self._register, ()):
			for value, statement in scan._values[self._register]:
				isAssigned = True
				if self._StateOf(value, scan._process) is not None:
					continue

				source = None if value is None else scan.ObjectOf(value, self._resolver)
				if source == self._register:
					continue
				elif source is not None and not isinstance(source[0], PortSignalInterfaceItem):
					if not self._IsInsideCase(statement, scan):
						nextStates[source] = None
						continue
					elif self._enumeration is not None:
						continue

				if self._marker is None:
					return False

		candidates = []
		for nextState in nextStates:
			values = [
				self._StateOf(value, scan._process)
				for scan in self._writers.get(nextState, ()) if self._Reads(scan)
				for value, _ in scan._values[nextState]
			]
			if any(value is not None for value in values):
				candidates.append(nextState)

		if len(candidates) > 0:
			self._nextState = candidates[0]
			if len(candidates) > 1:
				names = ", ".join(f"'{declaration.GetIdentifier(identifier)}'" for declaration, identifier in candidates)
				self._WarnUnsupported(
					f"State register '{self._Name}' has several next-state signals: {names}. The first one is used."
				)
		elif len(nextStates) > 0 and self._marker is None:
			return False

		return isAssigned

	def _IsInsideCase(self, statement: SequentialStatement, scan: ProcessScan) -> bool:
		"""
		Check if a statement is inside of a case statement selecting by the state register.

		:param statement: The statement.
		:param scan:      The scan of the process containing the statement.
		:returns:         ``True``, if the statement is inside of such a case statement.
		"""
		enclosing = statement._parent
		while enclosing is not None and enclosing is not scan._process:
			if isinstance(enclosing, CaseStatement):
				if scan.ObjectOf(enclosing._expression, self._resolver) == self._register:
					return True

			enclosing = enclosing._parent

		return False

	def _CollectStates(self, scans: Iterable[ProcessScan]) -> None:
		"""
		Collect the states: all literals of the enumerated type, otherwise the values used by the processes.

		States without an enumerated type are the choices of the case statements and the assigned values. Constants are
		sorted in the order of their declaration, followed by the other values in source order.

		:param scans: The scans of the processes reading or assigning the state.
		"""
		if self._enumeration is not None:
			self._states = {literal.NormalizedDesignator: literal._value for literal in self._enumeration._literals}
			return

		states: dict[str, tuple[int, int, str]] = {}

		def addState(expression: ExpressionUnion, place: ModelEntity) -> None:
			"""
			Nested function adding a state, if it isn't known yet. The name of a constant replaces the text of a literal.

			:param expression: The expression denoting the state.
			:param place:      The process using the expression.
			"""
			if (key := self._StateOf(expression, place)) is None:
				return

			declaration = self._resolver.FindDeclaration(expression, place) if isinstance(expression, Symbol) else None
			if isinstance(declaration, BaseConstant):
				region =       enclosingRegionOf(declaration)
				declarations = () if region is None else region._Declarations()
				position =     next((i for i, item in enumerate(declarations) if item is declaration), len(declarations))
				if key not in states or states[key][0] == 1:
					states[key] = (0, position, declaration.GetIdentifier(expression._name._normalizedIdentifier))
					value =       self._resolver.ValueOf(expression, place)
					if value._isKnown:
						self._encodings[key] = value._key
			elif key not in states:
				states[key] = (1, len(states), self._resolver.Format(expression))

		for scan in scans:
			for path in scan.Paths:
				for condition in path._conditions:
					if not self._HasStateDecision(condition):
						continue
					elif isinstance(condition, ChoiceCondition):
						for choice in condition._choices:
							if isinstance(choice, IndexedChoice):
								addState(choice._expression, scan._process)
							else:
								for value in self._resolver.ValuesOf(choice, scan._process):
									states.setdefault(value._key, (1, len(states), value._key))
					else:
						for operand in self._splitter.OperandsOf(condition._expression):
							if isinstance(operand, (EqualExpression, UnequalExpression)):
								for side in (operand._leftOperand, operand._rightOperand):
									if scan.ObjectOf(side, self._resolver) is None:
										addState(side, scan._process)

			for register in (self._register, self._nextState):
				if register is not None:
					for value, _ in scan._values.get(register, ()):
						if value is not None:
							addState(value, scan._process)

		self._states = {
			key: name for key, (_, _, name) in sorted(states.items(), key=lambda state: state[1][:2])
		}

	def _KnownPathsOf(self, scan: ProcessScan) -> list[ExecutionPath]:
		"""
		Return the execution paths of a process, whose source states are known.

		A choice of the state register, which is a range or a subtype of unknown values, is reported.

		:param scan: The scan of the process.
		:returns:    List of the execution paths.
		"""
		paths = []
		for path in scan.Paths:
			for condition in path._conditions:
				if (
					isinstance(condition, ChoiceCondition) and not self._HasStateDecision(condition)
					and scan.ObjectOf(condition._expression, self._resolver) == self._register
				):
					self._WarnUnsupported(
						f"A choice for '{self._Name}' in process '{self._ProcessName(scan)}' is a range or a subtype, whose "
						"values aren't known.",
						condition._statement
					)
					break
			else:
				paths.append(path)

		return paths

	@staticmethod
	def _ProcessName(scan: ProcessScan) -> str:
		"""
		Return the label of a process for messages.

		:param scan: The scan of the process.
		:returns:    The label, or ``?`` if the process has none.
		"""
		return "?" if scan._process._label is None else scan._process._label

	def _ClockOf(self, assignment: PathAssignment, path: ExecutionPath) -> Nullable[str]:
		"""
		Return the clock edge, under which a statement assigns a target.

		:param assignment: The assignment.
		:param path:       The execution path. A wait statement at the end of the process counts, too.
		:returns:          The clock edge as VHDL text, or ``None`` if there is none.
		"""
		for condition in assignment._conditions:
			if (clock := self._splitter.Split(condition)[0]) is not None:
				return clock

		for condition in path._conditions:
			if isinstance(condition._statement, WaitStatement):
				if (clock := self._splitter.Split(condition)[0]) is not None:
					return clock

		return None

	def _FindResets(
		self,
		scans:  Iterable[ProcessScan],
		target: ObjectKey
	) -> list[_Reset]:
		"""
		Find the assignments of a state, which don't depend on the current state, but on another condition.

		:param scans:  The scans of the processes assigning the target.
		:param target: The state register or the next-state signal.
		:returns:      List of resets, in source order.
		"""
		resets = {}
		for scan in scans:
			for path in self._KnownPathsOf(scan):
				if (assignment := path._assignments.get(target[1])) is None or assignment._value is None:
					continue
				elif id(assignment._value) in resets or not self._IsOutside(assignment, path):
					continue
				elif (state := self._StateOf(assignment._value, scan._process)) is None:
					continue

				literals = tuple(
					literal for condition in assignment._conditions for literal in self._splitter.Split(condition)[1]
				)
				if len(literals) > 0:
					isAsynchronous = target is self._register and self._ClockOf(assignment, path) is None

					resets[id(assignment._value)] = (assignment._value, state, literals, isAsynchronous)

		return list(resets.values())

	def _FindEnable(
		self,
		scans:         Iterable[ProcessScan],
		resetLiterals: tuple[ConditionLiteral, ...]
	) -> tuple[ConditionLiteral, ...]:
		"""
		Find the conditions, under which the state register takes over the next-state signal.

		An example is a clock enable.

		:param scans:         The scans of the processes assigning the state register.
		:param resetLiterals: The reset conditions.
		:returns:             A tuple containing the conditions; empty, if the next state is always taken over.
		"""
		terms = []
		for scan in scans:
			for path in scan.Paths:
				if (assignment := path._assignments.get(self._register[1])) is not None and assignment._value is not None:
					if scan.ObjectOf(assignment._value, self._resolver) == self._nextState:
						terms.append(self._TermOf(assignment._conditions, resetLiterals, ()))

		terms = self._splitter.Simplify(terms)
		if len(terms) > 1:
			self._WarnUnsupported(
				f"State register '{self._Name}' takes over the next state under several conditions, which are missing in the "
				"transitions."
			)
			return ()

		return terms[0] if len(terms) == 1 else ()

	def _IsOutside(self, assignment: PathAssignment, path: ExecutionPath) -> bool:
		"""
		Check if an assignment doesn't depend on the current state, and isn't a default value for the next state.

		A default value is assigned under the conditions, which also enclose the selection of the current state.

		:param assignment: The assignment.
		:param path:       The execution path.
		:returns:          ``True``, if the assignment is outside of the state selection.
		"""
		if any(self._HasStateDecision(condition) for condition in assignment._conditions):
			return False

		for condition in path._conditions:
			if self._HasStateDecision(condition):
				return any(
					all(enclosing is not other for other in condition._enclosing) for enclosing in assignment._conditions
				)

		return True

	def _FindTransitions(
		self,
		machine: VHDLStateMachine,
		scans:   Iterable[ProcessScan],
		target:  ObjectKey,
		reset:   Nullable[_Reset],
		outputs: dict[str, None]
	) -> dict[_TransitionKey, list[_TransitionPath]]:
		"""
		Find the transitions, and add the Moore actions of the processes assigning the next state.

		:param machine: The state machine.
		:param scans:   The scans of the processes assigning the next state.
		:param target:  The state register or the next-state signal.
		:param reset:   The reset, or ``None`` if there is none.
		:param outputs: The outputs of the state machine as keys. New ones are added.
		:returns:       Dictionary of the execution paths, indexed by the properties of the transition.
		"""
		edges = {}
		for scan in scans:
			perState:   dict[str, list[ExecutionPath]] = {}
			candidates: list[tuple[str, str, bool, ExecutionPath, Nullable[PathAssignment]]] = []
			isRegistered = False
			for path in self._KnownPathsOf(scan):
				assignment = path._assignments.get(target[1])
				isClocked =  any(self._splitter.Split(condition)[0] is not None for condition in path._conditions)
				if self._nextState is None and not isClocked:
					continue
				elif assignment is not None and reset is not None and assignment._value is reset[0]:
					continue

				isRegistered = isRegistered or isClocked
				isSelected =   any(self._HasStateDecision(condition) for condition in path._conditions)
				destination =  None
				if assignment is not None:
					source = None if assignment._value is None else scan.ObjectOf(assignment._value, self._resolver)
					if source is None or source not in (self._register, target):
						if (destination := self._StateOf(assignment._value, scan._process)) is None:
							self._WarnNoState(assignment, scan)
							continue

				if destination is None and not isSelected:
					continue

				for state in self._SourcesOf(path):
					perState.setdefault(state, []).append(path)
					candidates.append((state, destination or state, destination is None, path, assignment))

			mooreOutputs = {} if isRegistered else self._AddMooreActions(machine, perState, outputs)
			for state, destination, isKept, path, assignment in candidates:
				actions = tuple(
					(self._resolver.Format(output._target), self._resolver.Format(output._value))
					for key, output in path._assignments.items()
					if self._IsAction(key, output) and key not in mooreOutputs.get(state, ())
				)
				for output, _ in actions:
					outputs[output] = None

				key = (state, destination, isKept, actions)
				edges.setdefault(key, []).append((scan, path, assignment))

		return edges

	def _WarnNoState(self, assignment: PathAssignment, scan: ProcessScan) -> None:
		"""
		Report a value assigned to the state register or the next-state signal, which isn't a state.

		:param assignment: The assignment.
		:param scan:       The scan of the process.
		"""
		value = "?" if assignment._value is None else self._resolver.Format(assignment._value)
		self._Warn(
			assignment._statement if assignment._value is None else assignment._value,
			NotAStateValueWarning(
				f"State register '{self._Name}': value '{value}' assigned to '{self._resolver.Format(assignment._target)}' in "
				f"process '{self._ProcessName(scan)}' isn't a state.",
				assignment=assignment,
				architecture=self._architecture
			)
		)

	def _SourcesOf(self, path: ExecutionPath) -> list[str]:
		"""
		Return the states, in which an execution path is taken.

		:param path: The execution path.
		:returns:    List of the states; all states, if the path doesn't depend on the state.
		"""
		decisions = [
			decision for condition in path._conditions for decision in condition._decisions
			if decision._subject == self._register[1]
		]
		return [
			state for state in self._states
			if all(
				any(value._key == state for value in decision._values) is not decision._isNegated for decision in decisions
			)
		]

	def _IsAction(self, key: str, assignment: PathAssignment) -> bool:
		"""
		Check if an assignment is an action of a state or transition: it depends on the state and assigns an output.

		:param key:        The normalized target.
		:param assignment: The assignment.
		:returns:          ``True``, if the assignment is an action.
		"""
		return (
			key != self._register[1] and (self._nextState is None or key != self._nextState[1])
			and assignment._value is not None
			and any(self._HasStateDecision(condition) for condition in assignment._conditions)
		)

	def _AddMooreActions(
		self,
		machine:  VHDLStateMachine,
		perState: Mapping[str, list[ExecutionPath]],
		outputs:  dict[str, None]
	) -> dict[str, dict[str, None]]:
		"""
		Add an action to each state, in which an output has the same value on all execution paths.

		:param machine:  The state machine.
		:param perState: The execution paths by state.
		:param outputs:  The outputs of the state machine as keys. New ones are added.
		:returns:        Dictionary of the normalized targets, which have a Moore action, by state.
		"""
		mooreOutputs = {}
		for state, paths in perState.items():
			for key, assignment in paths[0]._assignments.items():
				if self._IsAction(key, assignment):
					value = self._resolver.Format(assignment._value)
					if all(
						(other := path._assignments.get(key)) is not None and self._IsAction(key, other)
						and self._resolver.Format(other._value) == value
						for path in paths
					):
						output = self._resolver.Format(assignment._target)
						AssignmentAction(output, value, parent=machine.GetState(self._states[state]))
						outputs[output] = None
						mooreOutputs.setdefault(state, {})[key] = None

		return mooreOutputs

	def _AddOutputActions(
		self,
		machine: VHDLStateMachine,
		scans:   Iterable[ProcessScan],
		outputs: dict[str, None]
	) -> None:
		"""
		Add the Moore actions of the processes, which select by the state, but don't assign the next state.

		An output of such a process, which also depends on another condition, is reported: it isn't an action of a single
		transition.

		:param machine: The state machine.
		:param scans:   The scans of the processes.
		:param outputs: The outputs of the state machine as keys. New ones are added.
		"""
		for scan in scans:
			perState: dict[str, list[ExecutionPath]] = {}
			for path in self._KnownPathsOf(scan):
				if any(self._HasStateDecision(condition) for condition in path._conditions):
					for state in self._SourcesOf(path):
						perState.setdefault(state, []).append(path)

			mooreOutputs = self._AddMooreActions(machine, perState, outputs)
			for state, statePaths in perState.items():
				for path in statePaths:
					for key, assignment in path._assignments.items():
						if self._IsAction(key, assignment) and key not in mooreOutputs.get(state, ()):
							self._WarnUnsupported(
								f"State register '{self._Name}': output '{self._resolver.Format(assignment._target)}' in process "
								f"'{self._ProcessName(scan)}' depends on more than the state '{self._states[state]}'.",
								assignment._statement
							)

	def _AddTransitions(
		self,
		machine:       VHDLStateMachine,
		edges:         Mapping[_TransitionKey, list[_TransitionPath]],
		resetLiterals: tuple[ConditionLiteral, ...],
		enable:        tuple[ConditionLiteral, ...]
	) -> None:
		"""
		Add the transitions and the inputs of the state machine.

		:param machine:       The state machine.
		:param edges:         The execution paths by transition (:meth:`_FindTransitions`).
		:param resetLiterals: The reset conditions. They are false in every transition.
		:param enable:        The conditions of every transition.
		"""
		order =  list(self._states)
		inputs = {}
		for transition, paths in sorted(edges.items(), key=lambda edge: order.index(edge[0][0])):
			source, destination, isKept, actions = transition

			terms =      []
			statements = {}
			for scan, path, assignment in paths:
				terms.append(self._TermOf(path._conditions, resetLiterals, enable))
				if assignment is not None:
					statements[id(assignment._statement)] = assignment._statement

			terms =     self._splitter.Simplify(terms)
			condition = None
			if all(len(term) > 0 for term in terms):
				expression = self._splitter.JoinTerms(terms)
				condition =  self._resolver.Format(expression)
				collector =  SimpleNameCollector()
				expression.Visit(collector)
				for identifier in collector.Identifiers:
					declaration = self._resolver.FindName(identifier, paths[0][0]._process)
					if isinstance(declaration, (Signal, Variable)):
						key = (declaration, identifier)
						if key != self._register and key != self._nextState:
							inputs[declaration.GetIdentifier(identifier)] = None

			VHDLTransition(
				machine.GetState(self._states[source]),
				machine.GetState(self._states[destination]),
				condition,
				statements=statements.values(),
				actions=[AssignmentAction(output, value) for output, value in actions],
				implicit=isKept and len(actions) == 0
			)

		for input in inputs:
			machine.AddInput(input)

	def _TermOf(
		self,
		conditions:    Iterable[PathCondition],
		resetLiterals: tuple[ConditionLiteral, ...],
		enable:        tuple[ConditionLiteral, ...]
	) -> tuple[ConditionLiteral, ...]:
		"""
		Return the conditions of a path without the clock edge, the current state and the implied negation of the reset.

		The negation of a reset condition is implied, if all other reset conditions hold on the path.

		:param conditions:    The conditions of the path.
		:param resetLiterals: The reset conditions.
		:param enable:        Conditions to start with.
		:returns:             A tuple containing the conditions, each once.
		"""
		literals = {(literal._key, literal._isNegated): literal for literal in enable}
		for condition in conditions:
			if not self._IsStateCondition(condition):
				for literal in self._splitter.Split(condition)[1]:
					literals.setdefault((literal._key, literal._isNegated), literal)

		for literal in resetLiterals:
			if all(
				(other._key, other._isNegated) in literals for other in resetLiterals if other is not literal
			):
				literals.pop((literal._key, not literal._isNegated), None)

		return tuple(literals.values())

	def _InitialState(self) -> Nullable[str]:
		"""
		Return the initial state of a state machine without reset: the default value of the state register.

		Without a default value, it's the first literal of the enumerated type (IEEE Std 1076-2008, 6.4.2.3).

		:returns: The normalized value of the state, or ``None`` if it isn't known.
		"""
		declaration = self._register[0]
		if isinstance(declaration, WithDefaultExpressionMixin) and declaration._defaultExpression is not None:
			state = self._StateOf(declaration._defaultExpression, declaration)
			return state if state in self._states else None
		elif self._enumeration is not None:
			return next(iter(self._states))

		return None
