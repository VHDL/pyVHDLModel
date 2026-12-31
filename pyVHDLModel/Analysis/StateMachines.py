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
This module extracts state machines from the processes of an architecture.

A :class:`VHDLStateMachineExtractor` finds state registers by the case statements reading them. It returns a state
machine (:class:`~pyVHDLModel.Analysis.StateMachineModel.VHDLStateMachine`) per state register: states, transitions with
their conditions, Moore and Mealy actions, the clock and the reset. The execution paths of the processes
(:mod:`pyVHDLModel.Analysis.Paths`) are the source of the transitions.

.. hint::

   See :ref:`high-level help <ANALYZE/StateMachines>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.StateMachine`
      |rarr| The data structure for state machines.
"""
from __future__                               import annotations

from typing                                   import Callable, Iterable, Mapping, Optional as Nullable

from pyTooling.Common                         import getFullyQualifiedName
from pyTooling.Decorators                     import export
from pyTooling.MetaClasses                    import ExtendedType
from pyTooling.Warning                        import WarningCollector

from pyVHDLModel                              import Design, DesignUnitKind, Document
from pyVHDLModel.Analysis.Attributes          import AttributeIndex, AttributeValue
from pyVHDLModel.Analysis.Names               import NameResolver, enclosingRegionOf
from pyVHDLModel.Analysis.Paths               import ObjectKey, ProcessScan, iterateSequentialStatements
from pyVHDLModel.Analysis.StateMachineBuilder import StateMachineBuilder
from pyVHDLModel.Analysis.StateMachineModel   import VHDLStateMachine
from pyVHDLModel.Common                       import AssignmentMixin
from pyVHDLModel.Concurrent                   import ProcessStatement
from pyVHDLModel.Declaration                  import EntityClass
from pyVHDLModel.DesignUnit                   import Architecture
from pyVHDLModel.Interface                    import PortSignalInterfaceItem
from pyVHDLModel.Name                         import SelectedName, SimpleName
from pyVHDLModel.Object                       import Signal, Variable
from pyVHDLModel.Symbol                       import Symbol
from pyVHDLModel.Warning                      import StateMachineNotFoundWarning, UnsupportedStateMachineWarning


__all__ = ["MARKERS"]


@export
def decideByBoolean(value: str) -> Nullable[bool]:
	"""
	Decide by the value of a marker attribute of type ``boolean``, if a signal is a state register.

	:param value: The attribute's value as VHDL text, also as a string.
	:returns:     ``True`` or ``False``, or ``None`` for another value.
	"""
	normalizedValue = value.strip("\"").lower()
	if normalizedValue in ("true", "yes", "1"):
		return True
	elif normalizedValue in ("false", "no", "0"):
		return False

	return None


@export
def decideByEncoding(value: str) -> Nullable[bool]:
	"""
	Decide by the value of an encoding attribute of a synthesis tool, if a signal is a state register.

	:param value: The attribute's value as VHDL text.
	:returns:     ``False`` for ``"none"``, otherwise ``True``.
	"""
	return value.strip("\"").lower() != "none"


MARKERS: dict[str, Callable[[str], Nullable[bool]]] = {
	"fsm_state":    decideByBoolean,
	"fsm_encoding": decideByEncoding,
	"syn_encoding": decideByEncoding
}
"""
Attributes marking state registers, by their names in lower case. Each function decides by the attribute's value as VHDL
text: ``True`` for a state register, ``False`` for another signal, ``None`` for no decision.

``fsm_state`` is a user-defined attribute of type ``boolean``, ``fsm_encoding`` is read by Vivado and Yosys,
``syn_encoding`` by Synplify.
"""


@export
class VHDLStateMachineExtractor(metaclass=ExtendedType, slots=True):
	"""
	Finds state machines in the processes of architectures.

	.. rubric:: Algorithm

	For each architecture:

	1. Candidates for state registers are the signals and variables selecting the alternatives of a case statement. A
	   marker attribute (:data:`MARKERS`) makes a signal a state register, or excludes it.
	2. A candidate is a state register, if it's assigned under a clock edge, and if each assigned value is a state, the
	   candidate itself, or a next-state signal. States are the literals of an enumerated type, constants and literals.
	   Any other value, e.g. ``count + 1``, rejects the candidate, unless it's marked.
	3. Each execution path (:class:`~pyVHDLModel.Analysis.Paths.ExecutionPaths`) selecting a state is a transition. Its
	   other conditions are the condition of the transition. Paths with the same source, destination and actions are
	   merged.
	4. The first assignment of a state, which doesn't depend on the current state, but on another condition, is the
	   reset.
	5. Assignments in the alternative of a state are actions. If a combinational process assigns an output the same value
	   on all paths of a state, it's a Moore action of the state, otherwise it's a Mealy action of the transitions. The
	   outputs of a clocked process are registered, so they are actions of the transitions.

	What isn't supported is reported as a critical warning.
	"""

	_pathLimit:  int                                           #: Maximum number of execution paths of a process.
	_markers:    dict[str, Callable[[str], Nullable[bool]]]    #: Marker attributes by their normalized names.
	_heuristics: bool                                          #: ``False``, if only marked signals are examined.

	def __init__(
		self,
		*,
		pathLimit:  int = 20000,
		markers:    Nullable[Mapping[str, Callable[[str], Nullable[bool]]]] = None,
		heuristics: bool = True
	) -> None:
		"""
		Initializes an extractor for state machines.

		:param pathLimit:   Optional, maximum number of execution paths of a process. Default: ``20000``.
		:param markers:     Optional, marker attributes by name. Each function decides by the attribute's value as VHDL
		                    text: ``True`` for a state register, ``False`` for another signal, ``None`` for no decision.
		                    Default: ``None``, the attributes in :data:`MARKERS`.
		:param heuristics:  Optional, if ``False``, only marked signals are examined. Default: ``True``.
		:raises ValueError: If parameter 'pathLimit' is None.
		:raises TypeError:  If parameter 'pathLimit' is not of type :class:`int`.
		:raises ValueError: If parameter 'pathLimit' is less than 1.
		:raises TypeError:  If parameter 'markers' is not a mapping.
		:raises ValueError: If parameter 'heuristics' is None.
		:raises TypeError:  If parameter 'heuristics' is not of type :class:`bool`.
		"""
		super().__init__()

		if pathLimit is None:
			raise ValueError("Parameter 'pathLimit' is None.")
		elif not isinstance(pathLimit, int) or isinstance(pathLimit, bool):
			ex = TypeError("Parameter 'pathLimit' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(pathLimit)}'.")
			raise ex
		elif pathLimit < 1:
			ex = ValueError("Parameter 'pathLimit' is less than 1.")
			ex.add_note(f"Got value '{pathLimit}'.")
			raise ex

		if markers is None:
			markers = MARKERS
		elif not isinstance(markers, Mapping):
			ex = TypeError("Parameter 'markers' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(markers)}'.")
			raise ex

		if heuristics is None:
			raise ValueError("Parameter 'heuristics' is None.")
		elif not isinstance(heuristics, bool):
			ex = TypeError("Parameter 'heuristics' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(heuristics)}'.")
			raise ex

		self._pathLimit =  pathLimit
		self._markers =    {name.lower(): decide for name, decide in markers.items()}
		self._heuristics = heuristics

	def ExtractDesign(self, design: Design) -> tuple[VHDLStateMachine, ...]:
		"""
		Extract the state machines of all documents in a design.

		:param design:                         The design.
		:returns:                              A tuple containing the state machines, in the order of the documents.
		:raises ValueError:                    If parameter 'design' is None.
		:raises TypeError:                     If parameter 'design' is not of type :class:`~pyVHDLModel.Design`.
		:raises UnhandledCriticalWarningError: If a part of a state machine isn't supported (see :meth:`Extract`), and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the warning.
		"""
		if design is None:
			raise ValueError("Parameter 'design' is None.")
		elif not isinstance(design, Design):
			ex = TypeError("Parameter 'design' is not of type 'Design'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(design)}'.")
			raise ex

		attributes = AttributeIndex(design)
		return tuple(
			machine
			for document in design._documents
			for architecture in document.IterateDesignUnits(DesignUnitKind.Architecture)
			for machine in self.Extract(architecture, attributes)
		)

	def ExtractDocument(self, document: Document) -> tuple[VHDLStateMachine, ...]:
		"""
		Extract the state machines of all architectures in a document.

		:param document:                       The document.
		:returns:                              A tuple containing the state machines, in the order of the architectures.
		:raises ValueError:                    If parameter 'document' is None.
		:raises TypeError:                     If parameter 'document' is not of type :class:`~pyVHDLModel.Document`.
		:raises UnhandledCriticalWarningError: If a part of a state machine isn't supported (see :meth:`Extract`), and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the warning.
		"""
		if document is None:
			raise ValueError("Parameter 'document' is None.")
		elif not isinstance(document, Document):
			ex = TypeError("Parameter 'document' is not of type 'Document'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(document)}'.")
			raise ex

		attributes = AttributeIndex(document)
		return tuple(
			machine
			for architecture in document.IterateDesignUnits(DesignUnitKind.Architecture)
			for machine in self.Extract(architecture, attributes)
		)

	def Extract(
		self,
		architecture: Architecture,
		attributes:   Nullable[AttributeIndex] = None
	) -> tuple[VHDLStateMachine, ...]:
		"""
		Extract the state machines of an architecture, including its block and generate statements.

		:param architecture:                   The architecture.
		:param attributes:                     Optional, the attribute index to look up marker attributes. Default:
		                                       ``None``, no marker attributes are considered.
		:returns:                              A tuple containing the state machines, in the order of their case statements.
		:raises ValueError:                    If parameter 'architecture' is None.
		:raises TypeError:                     If parameter 'architecture' is not of type
		                                       :class:`~pyVHDLModel.DesignUnit.Architecture`.
		:raises TypeError:                     If parameter 'attributes' is not of type
		                                       :class:`~pyVHDLModel.Analysis.Attributes.AttributeIndex`.
		:raises UnhandledCriticalWarningError: If a signal is marked as a state register, but no state machine is found, and
		                                       no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.StateMachineNotFoundWarning`.
		:raises UnhandledCriticalWarningError: If a value assigned to a state register isn't a state, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.NotAStateValueWarning`.
		:raises UnhandledCriticalWarningError: If a part of a state machine isn't supported, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnsupportedStateMachineWarning`.
		:raises UnhandledCriticalWarningError: If a process has more paths than the limit, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.PathLimitWarning`.
		:raises UnhandledCriticalWarningError: If a statement in a process of a state machine can't be interpreted, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UninterpretedStatementWarning`.
		"""
		if architecture is None:
			raise ValueError("Parameter 'architecture' is None.")
		elif not isinstance(architecture, Architecture):
			ex = TypeError("Parameter 'architecture' is not of type 'Architecture'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(architecture)}'.")
			raise ex

		if attributes is not None and not isinstance(attributes, AttributeIndex):
			ex = TypeError("Parameter 'attributes' is not of type 'AttributeIndex'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(attributes)}'.")
			raise ex

		resolver = NameResolver()
		scans =    [
			ProcessScan(region, resolver)
			for region in architecture.IterateDeclarationRegions() if isinstance(region, ProcessStatement)
		]

		readers = {}
		writers = {}
		for scan in scans:
			for scansByObject, objects in (
				(readers, scan._selectors),
				(writers, scan._values)
			):
				for register in objects:
					if register in scansByObject:
						scansByObject[register].append(scan)
					else:
						scansByObject[register] = [scan]

		machines = []
		for register, marker in self._FindCandidates(architecture, scans, attributes, resolver).items():
			specified = []
			if attributes is not None:
				region =    enclosingRegionOf(register[0])
				specified = [
					value for value in attributes.Find(target=register[1])
					if value.IsExplicit and value._region in (region, architecture)
				]

			machine = StateMachineBuilder(
				architecture, register, marker, specified, readers, writers, self._pathLimit, resolver
			).Build()
			if machine is not None:
				machines.append(machine)
			elif marker is not None:
				name = register[0].GetIdentifier(register[1])
				WarningCollector.Raise(StateMachineNotFoundWarning(
					f"'{name}' is marked as a state register ({marker._specification._attribute!s} is {marker._value}), but no "
					"state machine is found.",
					marker=marker,
					architecture=architecture
				))

		self._ReportUnsupportedSelectors(architecture, scans, resolver)
		return tuple(machines)

	def _FindCandidates(
		self,
		architecture: Architecture,
		scans:        Iterable[ProcessScan],
		attributes:   Nullable[AttributeIndex],
		resolver:     NameResolver
	) -> dict[ObjectKey, Nullable[AttributeValue]]:
		"""
		Find the candidates for state registers: marked signals and variables, and the selectors of case statements.

		:param architecture: The architecture.
		:param scans:        The scans of its processes.
		:param attributes:   The attribute index, or ``None`` if there is none.
		:param resolver:     The resolver for names.
		:returns:            Dictionary of the attribute values marking the candidates, indexed by candidate. The value is
		                     ``None`` for a candidate, which isn't marked.
		"""
		candidates = {}
		for scan in scans:
			for selector in scan._selectors:
				if selector in candidates:
					continue

				isStateRegister = None
				marker =          None
				if attributes is not None:
					entityClass = EntityClass.Variable if isinstance(selector[0], Variable) else EntityClass.Signal
					for attribute, decide in self._markers.items():
						marker = attributes.ValueOf(selector[1], attribute, entityClass, scan._process)
						if marker is not None and (isStateRegister := decide(marker._value)) is not None:
							break

				if isStateRegister is True:
					candidates[selector] = marker
				elif isStateRegister is None and self._heuristics and not isinstance(selector[0], PortSignalInterfaceItem):
					candidates[selector] = None

		# Marked signals, which aren't the selector of a case statement
		if attributes is not None:
			regions = [*architecture.IterateDeclarationRegions(), enclosingRegionOf(architecture)]
			for attribute, decide in self._markers.items():
				for marker in attributes.Find(attribute):
					if marker.IsExplicit and marker._region in regions and decide(marker._value) is True:
						identifier =  marker._target._normalizedIdentifier
						declaration = resolver.FindName(identifier, marker._region)
						if isinstance(declaration, (Signal, Variable)):
							candidates.setdefault((declaration, identifier), marker)

		return candidates

	def _ReportUnsupportedSelectors(
		self,
		architecture: Architecture,
		scans:        Iterable[ProcessScan],
		resolver:     NameResolver
	) -> None:
		"""
		Report case statements, which look like those of a state machine, but aren't supported.

		These are a matching case statement on an object, and a case statement on a record element. The object or an element
		of the same name must be assigned an enumeration literal or a constant.

		:param architecture:                   The architecture.
		:param scans:                          The scans of its processes.
		:param resolver:                       The resolver for names.
		:raises UnhandledCriticalWarningError: If there is such a case statement, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnsupportedStateMachineWarning`.
		"""
		if not self._heuristics or all(len(scan._otherCaseStatements) == 0 for scan in scans):
			return

		assigned = set()
		for scan in scans:
			for statement in iterateSequentialStatements(scan._process._statements):
				if isinstance(statement, AssignmentMixin) and isinstance(statement._target._name, (SimpleName, SelectedName)):
					for value in scan.AssignedValuesOf(statement):
						if isinstance(value, Symbol) and resolver.ValueOf(value, scan._process)._isKnown:
							assigned.add(
								(isinstance(statement._target._name, SelectedName), statement._target._name._normalizedIdentifier)
							)

		for scan in scans:
			for statement in scan._otherCaseStatements:
				expression = statement._expression
				if isinstance(expression, Symbol) and (name := expression._name) is not None:
					isElement = isinstance(name, SelectedName)
					if (isElement or statement._isMatching) and (isElement, name._normalizedIdentifier) in assigned:
						kind = "a record element" if isElement else "a matching case statement"
						WarningCollector.Raise(UnsupportedStateMachineWarning(
							f"State machine on '{resolver.Format(expression)}' isn't extracted: {kind} isn't supported.",
							element=statement,
							architecture=architecture
						))
