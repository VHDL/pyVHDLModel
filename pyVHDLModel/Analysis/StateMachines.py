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
their conditions, the clock and the reset. The execution paths of the processes
(:mod:`pyVHDLModel.Analysis.Paths`) are the source of the transitions.

.. hint::

   See :ref:`high-level help <ANALYZE/StateMachines>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.StateMachine`
      |rarr| The data structure for state machines.
"""
from __future__                               import annotations

from pyTooling.Common                         import getFullyQualifiedName
from pyTooling.Decorators                     import export
from pyTooling.MetaClasses                    import ExtendedType

from pyVHDLModel                              import Design, DesignUnitKind, Document
from pyVHDLModel.Analysis.Names               import NameResolver
from pyVHDLModel.Analysis.Paths               import ProcessScan
from pyVHDLModel.Analysis.StateMachineBuilder import StateMachineBuilder
from pyVHDLModel.Analysis.StateMachineModel   import VHDLStateMachine
from pyVHDLModel.Concurrent                   import ProcessStatement
from pyVHDLModel.DesignUnit                   import Architecture
from pyVHDLModel.Interface                    import PortSignalInterfaceItem


@export
class VHDLStateMachineExtractor(metaclass=ExtendedType, slots=True):
	"""
	Finds state machines in the processes of architectures.

	.. rubric:: Algorithm

	For each architecture:

	1. Candidates for state registers are the signals and variables selecting the alternatives of a case statement.
	2. A candidate is a state register, if it's assigned under a clock edge, and if each assigned value is a state, the
	   candidate itself, or a next-state signal. States are the literals of an enumerated type. Any other value rejects
	   the candidate.
	3. Each execution path (:class:`~pyVHDLModel.Analysis.Paths.ExecutionPaths`) selecting a state is a transition. Its
	   other conditions are the condition of the transition. Paths with the same source and destination are merged.
	4. The first assignment of a state, which doesn't depend on the current state, but on another condition, is the
	   reset.

	What isn't supported is reported as a critical warning.
	"""

	_pathLimit: int  #: Maximum number of execution paths of a process.

	def __init__(self, *, pathLimit: int = 20000) -> None:
		"""
		Initializes an extractor for state machines.

		:param pathLimit:   Optional, maximum number of execution paths of a process. Default: ``20000``.
		:raises ValueError: If parameter 'pathLimit' is None.
		:raises TypeError:  If parameter 'pathLimit' is not of type :class:`int`.
		:raises ValueError: If parameter 'pathLimit' is less than 1.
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

		self._pathLimit = pathLimit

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

		return tuple(
			machine
			for document in design._documents
			for architecture in document.IterateDesignUnits(DesignUnitKind.Architecture)
			for machine in self.Extract(architecture)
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

		return tuple(
			machine
			for architecture in document.IterateDesignUnits(DesignUnitKind.Architecture)
			for machine in self.Extract(architecture)
		)

	def Extract(self, architecture: Architecture) -> tuple[VHDLStateMachine, ...]:
		"""
		Extract the state machines of an architecture, including its block and generate statements.

		:param architecture:                   The architecture.
		:returns:                              A tuple containing the state machines, in the order of their case statements.
		:raises ValueError:                    If parameter 'architecture' is None.
		:raises TypeError:                     If parameter 'architecture' is not of type
		                                       :class:`~pyVHDLModel.DesignUnit.Architecture`.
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

		resolver = NameResolver()
		scans =    [
			ProcessScan(region, resolver)
			for region in architecture.IterateDeclarationRegions() if isinstance(region, ProcessStatement)
		]

		writers = {}
		for scan in scans:
			for register in scan._values:
				if register in writers:
					writers[register].append(scan)
				else:
					writers[register] = [scan]

		candidates = dict.fromkeys(selector for scan in scans for selector in scan._selectors)
		machines =   [
			StateMachineBuilder(architecture, register, writers, self._pathLimit, resolver).Build()
			for register in candidates if not isinstance(register[0], PortSignalInterfaceItem)
		]

		return tuple(machine for machine in machines if machine is not None)
