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
# Copyright 2025-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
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
This module contains parts of an abstract document language model for VHDL.

The module ``Warning`` contains all structured warnings that are reported by pyVHDLModel. Besides a default warning
message in english, each warning object contains one or multiple references to the warning's context.

.. seealso::

   :mod:`pyVHDLModel.Exception`
      |rarr| The errors raised by pyVHDLModel.
"""
from __future__                        import annotations

from typing                            import TYPE_CHECKING, ClassVar, Optional as Nullable

from pyTooling.Decorators              import export, readonly
from pyTooling.Warning                 import Warning, CriticalWarning

from pyVHDLModel.Symbol                import Symbol

if TYPE_CHECKING:  # pragma: no cover
	from pyVHDLModel                     import Document, Library
	from pyVHDLModel.Analysis.Attributes import AttributeValue
	from pyVHDLModel.Analysis.Paths      import PathAssignment
	from pyVHDLModel.Association         import GenericAssociationItem
	from pyVHDLModel.Base                import ModelEntity
	from pyVHDLModel.Concurrent          import ComponentInstantiation, ProcessStatement
	from pyVHDLModel.DesignUnit          import Architecture, Component as _Component, DesignUnit as _DesignUnit, \
	                                             PrimaryUnit as _PrimaryUnit
	from pyVHDLModel.Instantiation       import PackageInstantiation as _PackageInstantiation
	from pyVHDLModel.Namespace           import Namespace as _Namespace, Import as _Import
	from pyVHDLModel.Object              import DeferredConstant as _DeferredConstant
	from pyVHDLModel.Sequential          import LoopControlStatement, SequentialStatement


_Symbol = Symbol  # A field annotation of class Symbol, where the class has a property 'Symbol'.


@export
class VHDLModelWarning(Warning):
	"""
	Base-class for the non-critical warnings raised by pyVHDLModel.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.

	.. seealso::

	   * :class:`Not implemented warning <pyVHDLModel.Warning.NotImplementedWarning>`
	   * :class:`Blackbox warning <pyVHDLModel.Warning.BlackboxWarning>`
	"""


@export
class NotImplementedWarning(VHDLModelWarning):
	"""
	Raised when a language construct is recognised but not yet modelled.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.
	"""

	_item: Nullable[ModelEntity]  #: The model element of the construct.

	def __init__(self, message: str, /, *, item: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes the warning with the construct that isn't modelled yet.

		:param message: The warning's message.
		:param item:    Optional, the model element of the construct - a declared item, an expression, a symbol or an
		                instantiation. Default: ``None``.
		"""
		super().__init__(message)
		self._item = item

	@readonly
	def Item(self) -> Nullable[ModelEntity]:
		"""
		Read-only property to access the model element of the construct (:attr:`_item`).

		:returns: The model element, or ``None`` if the construct has none or it wasn't recorded.
		"""
		return self._item


@export
class VHDLModelCriticalWarning(CriticalWarning):
	"""
	Base-class for critical warnings that likely indicate a defect in the model or its input.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.

	.. seealso::

	   * :class:`Duplicate declaration warning <pyVHDLModel.Warning.DuplicateDeclarationWarning>`
	   * :class:`Unresolved name warning <pyVHDLModel.Warning.UnresolvedNameWarning>`
	   * :class:`Unresolved type mark warning <pyVHDLModel.Warning.UnresolvedTypeMarkWarning>`
	   * :class:`Incomplete type warning <pyVHDLModel.Warning.IncompleteTypeWarning>`
	   * :class:`Generic map warning <pyVHDLModel.Warning.GenericMapWarning>`
	   * :class:`Path limit warning <pyVHDLModel.Warning.PathLimitWarning>`
	   * :class:`Uninterpreted statement warning <pyVHDLModel.Warning.UninterpretedStatementWarning>`
	   * :class:`State machine warning <pyVHDLModel.Warning.StateMachineWarning>`
	"""


@export
class DuplicateDeclarationWarning(VHDLModelCriticalWarning):
	"""
	Raised when two declarations in one declarative region share an identifier.

	VHDL rejects this as *identifier already used for a declaration*. Overloadable declarations -
	subprograms differing in signature - are not reported. Afterwards, the namespace refers to the later declaration.

	It's also raised, when a package linked to a package body is linked to another one
	(:meth:`Library.LinkPackageBodies() <pyVHDLModel.Library.LinkPackageBodies>`). Afterwards, the package refers to the
	later package body.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_identifier:           Nullable[str]          #: The identifier declared twice.
	_normalizedIdentifier: Nullable[str]          #: The normalized (lower case) identifier.
	_namespace:            Nullable[_Namespace]   #: The namespace of the declarative region declaring it.
	_element:              Nullable[ModelEntity]  #: The new declaration.
	_existing:             Nullable[ModelEntity]  #: The earlier declaration.

	def __init__(
		self,
		message: str,
		/, *,
		identifier: Nullable[str] = None,
		namespace: Nullable[_Namespace] = None,
		element: Nullable[ModelEntity] = None,
		existing: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes the warning with the identifier, the namespace and both declarations.

		:param message:    The warning's message.
		:param identifier: Optional, the identifier declared twice. Default: ``None``.
		:param namespace:  Optional, the namespace of the declarative region declaring it. Default: ``None``.
		:param element:    Optional, the new declaration. Default: ``None``.
		:param existing:   Optional, the earlier declaration. Default: ``None``.
		"""
		super().__init__(message)
		self._identifier =           identifier
		self._normalizedIdentifier = identifier.lower() if identifier is not None else None
		self._namespace =            namespace
		self._element =              element
		self._existing =             existing

	@readonly
	def Identifier(self) -> Nullable[str]:
		"""
		Read-only property to access the identifier declared twice (:attr:`_identifier`).

		:returns: The identifier, or ``None`` if it wasn't recorded.
		"""
		return self._identifier

	@readonly
	def NormalizedIdentifier(self) -> Nullable[str]:
		"""
		Read-only property to access the normalized (lower case) identifier (:attr:`_normalizedIdentifier`).

		.. seealso::

		   * :term:`Normalized`

		:returns: The normalized identifier, or ``None`` if it wasn't recorded.
		"""
		return self._normalizedIdentifier

	@readonly
	def Namespace(self) -> Nullable[_Namespace]:
		"""
		Read-only property to access the namespace of the declarative region declaring it (:attr:`_namespace`).

		:returns: The namespace, or ``None`` if it wasn't recorded.
		"""
		return self._namespace

	@readonly
	def Element(self) -> Nullable[ModelEntity]:
		"""
		Read-only property to access the new declaration (:attr:`_element`).

		:returns: The declaration, or ``None`` if it wasn't recorded.
		"""
		return self._element

	@readonly
	def Existing(self) -> Nullable[ModelEntity]:
		"""
		Read-only property to access the earlier declaration (:attr:`_existing`).

		:returns: The declaration, or ``None`` if it wasn't recorded.
		"""
		return self._existing


@export
class UnresolvedNameWarning(VHDLModelCriticalWarning):
	"""
	Raised when a name can't be resolved: no declaration of it is visible, or use clauses made conflicting declarations
	potentially visible.

	Also a use clause naming something it can't use is reported, e.g. an uninstantiated generic package. The model stays
	usable, but the symbol of the name stays unresolved or imports nothing.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_LABEL:      ClassVar[str] = "Name"  #: The kind of name, which starts the messages of a name lookup.

	_symbol:     _Symbol                  #: The unresolved symbol.
	_place:      ModelEntity              #: The model entity containing the name, e.g. a use clause.
	_namespaces: tuple[_Namespace, ...]   #: The namespaces searched for the name, innermost first.
	_conflicts:  tuple[_Import, ...]      #: The imported declarations conflicting with each other.

	def __init__(
		self,
		message:    str,
		/, *,
		symbol:     _Symbol,
		place:      ModelEntity,
		namespaces: tuple[_Namespace, ...],
		conflicts:  tuple[_Import, ...] = ()
	) -> None:
		"""
		Initializes the warning with the unresolved symbol, its place, the searched namespaces and the conflicts.

		:param message:    The warning's message.
		:param symbol:     The unresolved symbol.
		:param place:      The model entity containing the name, e.g. a use clause or a declaration.
		:param namespaces: The namespaces searched for the name, innermost first.
		:param conflicts:  Optional, the imported declarations conflicting with each other. Default: ``()``.
		"""
		super().__init__(message)
		self._symbol =     symbol
		self._place =      place
		self._namespaces = namespaces
		self._conflicts =  conflicts

	@readonly
	def Symbol(self) -> _Symbol:
		"""
		Read-only property to access the unresolved symbol (:attr:`_symbol`).

		:returns: The symbol.
		"""
		return self._symbol

	@readonly
	def Place(self) -> ModelEntity:
		"""
		Read-only property to access the model entity containing the name (:attr:`_place`).

		:returns: The model entity, e.g. a use clause or a declaration.
		"""
		return self._place

	@readonly
	def Namespaces(self) -> tuple[_Namespace, ...]:
		"""
		Read-only property to access the namespaces searched for the name (:attr:`_namespaces`).

		:returns: A tuple containing the namespaces, innermost first.
		"""
		return self._namespaces

	@readonly
	def Conflicts(self) -> tuple[_Import, ...]:
		"""
		Read-only property to access the imported declarations conflicting with each other (:attr:`_conflicts`).

		:returns: A tuple containing the imported declarations, each with its use clause; empty, if there is no conflict.
		"""
		return self._conflicts


@export
class UnresolvedTypeMarkWarning(UnresolvedNameWarning):
	"""
	Raised when a type mark can't be resolved (:meth:`~pyVHDLModel.Design.ResolveTypeMarks`): no declaration of it is
	visible, use clauses made conflicting declarations potentially visible, the prefix of an expanded name isn't a visible
	package, or it denotes something else than a type or subtype.

	Its place (:attr:`~UnresolvedNameWarning.Place`) is the declaration containing the type mark.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_LABEL: ClassVar[str] = "Type mark"  #: The kind of name, which starts the messages of a type mark lookup.


@export
class UnresolvedModeViewWarning(UnresolvedNameWarning):
	"""
	Raised when the name of a mode view can't be resolved (VHDL-2019, :meth:`~pyVHDLModel.Design.ResolveTypeMarks`): no
	declaration of it is visible, use clauses made conflicting declarations potentially visible, the prefix of an
	expanded name isn't a visible package, or it denotes something else than a mode view or an alias of one.

	Its place (:attr:`~UnresolvedNameWarning.Place`) is the declaration containing the name: a port, a parameter or a mode
	view declaration.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_LABEL: ClassVar[str] = "Mode view"  #: The kind of name, which starts the messages of a mode view lookup.


@export
class IncompleteTypeWarning(VHDLModelCriticalWarning):
	"""
	Raised when an incomplete type declaration has no full type declaration later in the same declarative region.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_incompleteType: ModelEntity  #: The incomplete type declaration.

	def __init__(self, message: str, /, *, incompleteType: ModelEntity) -> None:
		"""
		Initializes the warning with the incomplete type declaration.

		:param message:        The warning's message.
		:param incompleteType: The incomplete type declaration.
		"""
		super().__init__(message)
		self._incompleteType = incompleteType

	@readonly
	def IncompleteType(self) -> ModelEntity:
		"""
		Read-only property to access the incomplete type declaration (:attr:`_incompleteType`).

		:returns: The incomplete type declaration.
		"""
		return self._incompleteType


@export
class GenericMapWarning(VHDLModelCriticalWarning):
	"""
	Raised when the generic map aspect of a package instantiation doesn't fit the generics of its uninstantiated package.

	The analysis reports it
	(:meth:`PackageInstantiation.ResolveReferences <pyVHDLModel.Instantiation.PackageInstantiation.ResolveReferences>`),
	e.g. for a formal, which isn't a generic of the package, a formal associated twice, more positional associations than
	generics, an actual of the wrong kind or a generic without actual. The generic has no actual then
	(:attr:`PackageInstantiation.Actuals <pyVHDLModel.Instantiation.PackageInstantiation.Actuals>`).

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_instantiation: _PackageInstantiation             #: The package instantiation.
	_formal:        Nullable[ModelEntity]             #: The formal generic, or ``None``.
	_association:   Nullable[GenericAssociationItem]  #: The generic association, or ``None``.

	def __init__(
		self,
		message:       str,
		/, *,
		instantiation: _PackageInstantiation,
		formal:        Nullable[ModelEntity] =            None,
		association:   Nullable[GenericAssociationItem] = None
	) -> None:
		"""
		Initializes the warning with the package instantiation, the formal generic and the generic association.

		:param message:       The warning's message.
		:param instantiation: The package instantiation.
		:param formal:        Optional, the formal generic. Default: ``None``, not a generic of the package.
		:param association:   Optional, the generic association. Default: ``None``, the generic isn't associated.
		"""
		super().__init__(message)
		self._instantiation = instantiation
		self._formal =        formal
		self._association =   association

	@readonly
	def Instantiation(self) -> _PackageInstantiation:
		"""
		Read-only property to access the package instantiation (:attr:`_instantiation`).

		:returns: The package instantiation.
		"""
		return self._instantiation

	@readonly
	def Formal(self) -> Nullable[ModelEntity]:
		"""
		Read-only property to access the formal generic (:attr:`_formal`).

		:returns: The formal generic, or ``None`` if the formal isn't a generic of the package.
		"""
		return self._formal

	@readonly
	def Association(self) -> Nullable[GenericAssociationItem]:
		"""
		Read-only property to access the generic association (:attr:`_association`).

		:returns: The generic association, or ``None`` if the generic isn't associated.
		"""
		return self._association


@export
class DeferredConstantWarning(VHDLModelCriticalWarning):
	"""
	Raised when a deferred constant has no full declaration (IEEE Std 1076-2008, 4.8).

	The analysis reports it (:meth:`Design.LinkDeferredConstants <pyVHDLModel.Design.LinkDeferredConstants>`), e.g. for
	a package without package body or a package body without a constant declaration of the deferred constant's
	identifier. The deferred constant isn't linked then
	(:data:`DeferredConstant.ConstantReference <pyVHDLModel.Object.DeferredConstant.ConstantReference>`).

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_deferredConstant: _DeferredConstant  #: The deferred constant.
	_identifier:       str                #: The identifier without full declaration.

	def __init__(self, message: str, /, *, deferredConstant: _DeferredConstant, identifier: str) -> None:
		"""
		Initializes the warning with the deferred constant and its identifier without full declaration.

		:param message:          The warning's message.
		:param deferredConstant: The deferred constant.
		:param identifier:       The identifier without full declaration.
		"""
		super().__init__(message)
		self._deferredConstant = deferredConstant
		self._identifier =       identifier

	@readonly
	def DeferredConstant(self) -> _DeferredConstant:
		"""
		Read-only property to access the deferred constant (:attr:`_deferredConstant`).

		:returns: The deferred constant.
		"""
		return self._deferredConstant

	@readonly
	def Identifier(self) -> str:
		"""
		Read-only property to access the identifier without full declaration (:attr:`_identifier`).

		:returns: The identifier, as written in the deferred constant declaration.
		"""
		return self._identifier


@export
class VHDLVersionWarning(VHDLModelCriticalWarning):
	"""
	Raised when a document's VHDL version differs from the VHDL version of the predefined library ``std``.

	The analysis reports it once per document (:meth:`Design.CheckVHDLVersions <pyVHDLModel.Design.CheckVHDLVersions>`):
	documents of different VHDL versions aren't analyzed together, e.g. a VHDL-2019 document with the VHDL-2008 library
	``std`` lacks declarations its implicit operations use.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_document: Document  #: The document.
	_library:  Library   #: The predefined library ``std``.

	def __init__(self, message: str, /, *, document: Document, library: Library) -> None:
		"""
		Initializes the warning with the document and the predefined library ``std``.

		:param message:  The warning's message.
		:param document: The document.
		:param library:  The predefined library ``std``.
		"""
		super().__init__(message)
		self._document = document
		self._library =  library

	@readonly
	def Document(self) -> Document:
		"""
		Read-only property to access the document (:attr:`_document`).

		:returns: The document.
		"""
		return self._document

	@readonly
	def Library(self) -> Library:
		"""
		Read-only property to access the predefined library ``std`` (:attr:`_library`).

		:returns: The predefined library.
		"""
		return self._library


@export
class LoopControlWarning(VHDLModelCriticalWarning):
	"""
	Raised when a next or exit statement isn't inside the loop statement it controls (IEEE Std 1076-2008, 10.11 and
	10.12).

	The analysis reports it (:meth:`Design.LinkLoopControlStatements <pyVHDLModel.Design.LinkLoopControlStatements>`)
	for a loop label, which doesn't denote an enclosing loop statement, and for a statement without loop label outside of
	every loop statement. The statement isn't linked then
	(:data:`LoopControlStatement.Loop <pyVHDLModel.Sequential.LoopControlStatement.Loop>`).

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_statement: LoopControlStatement  #: The next or exit statement.

	def __init__(self, message: str, /, *, statement: LoopControlStatement) -> None:
		"""
		Initializes the warning with the next or exit statement.

		:param message:   The warning's message.
		:param statement: The next or exit statement.
		"""
		super().__init__(message)
		self._statement = statement

	@readonly
	def Statement(self) -> LoopControlStatement:
		"""
		Read-only property to access the next or exit statement (:attr:`_statement`).

		:returns: The next or exit statement.
		"""
		return self._statement


@export
class CompileOrderCycleWarning(VHDLModelCriticalWarning):
	"""
	Raised when documents depend on each other in a cycle, so they have no compile order.

	The analysis reports it once per cycle (:meth:`Design.ComputeCompileOrder <pyVHDLModel.Design.ComputeCompileOrder>`),
	e.g. for a document declaring package ``P`` and an entity using package ``Q``, and a document declaring package ``Q``
	and an entity using package ``P``. The design units may still have an order: the object analysis visits them in
	their own order (:meth:`Design.AnalyzeObjects <pyVHDLModel.Design.AnalyzeObjects>`), but
	:meth:`Design.IterateDocumentsInCompileOrder <pyVHDLModel.Design.IterateDocumentsInCompileOrder>` raises
	:exc:`~pyVHDLModel.Exception.CompileOrderCycleError`.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_documents: tuple[Document, ...]  #: The documents depending on each other.

	def __init__(self, message: str, /, *, documents: tuple[Document, ...]) -> None:
		"""
		Initializes the warning with the documents depending on each other.

		:param message:   The warning's message.
		:param documents: The documents depending on each other, in the order of the design.
		"""
		super().__init__(message)
		self._documents = documents

	@readonly
	def Documents(self) -> tuple[Document, ...]:
		"""
		Read-only property to access the documents depending on each other (:attr:`_documents`).

		:returns: A tuple containing the documents, in the order of the design (:attr:`~pyVHDLModel.Design.Documents`).
		"""
		return self._documents


@export
class DesignUnitCycleWarning(VHDLModelCriticalWarning):
	"""
	Raised when design units depend on each other in a cycle, so they have no order of analysis (IEEE Std 1076-2008,
	13.5).

	The analysis reports it once per cycle (:meth:`Design.ComputeCompileOrder <pyVHDLModel.Design.ComputeCompileOrder>`),
	e.g. for a package ``P`` using package ``Q``, which uses package ``P``. The object analysis visits the design units
	of a cycle in the order of their documents (:meth:`Design.AnalyzeObjects <pyVHDLModel.Design.AnalyzeObjects>`).

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_designUnits: tuple[_DesignUnit, ...]  #: The design units depending on each other.

	def __init__(self, message: str, /, *, designUnits: tuple[_DesignUnit, ...]) -> None:
		"""
		Initializes the warning with the design units depending on each other.

		:param message:     The warning's message.
		:param designUnits: The design units depending on each other, in the order of their documents.
		"""
		super().__init__(message)
		self._designUnits = designUnits

	@readonly
	def DesignUnits(self) -> tuple[_DesignUnit, ...]:
		"""
		Read-only property to access the design units depending on each other (:attr:`_designUnits`).

		:returns: A tuple containing the design units, in the order of their documents.
		"""
		return self._designUnits


@export
class DesignUnitOrderWarning(VHDLModelCriticalWarning):
	"""
	Raised when a design unit references primary units declared after it in the same document.

	The design units of a document are analyzed in textual order (IEEE Std 1076-2008, 13.1), and a primary unit is
	analyzed before the design units referencing it (IEEE Std 1076-2008, 13.5): a tool analyzing the document as it is
	written fails, e.g. ``ghdl -a``. The analysis reports it once per design unit
	(:meth:`Design.ComputeCompileOrder <pyVHDLModel.Design.ComputeCompileOrder>`), e.g. for an entity using a package
	declared below the entity. The object analysis visits the design units in their order of analysis, so the model is
	complete.

	Design units depending on each other in a cycle are reported as
	:exc:`~pyVHDLModel.Warning.DesignUnitCycleWarning` instead.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_designUnit:   _DesignUnit               #: The design unit declared too early.
	_primaryUnits: tuple[_PrimaryUnit, ...]  #: The referenced primary units declared after the design unit.

	def __init__(self, message: str, /, *, designUnit: _DesignUnit, primaryUnits: tuple[_PrimaryUnit, ...]) -> None:
		"""
		Initializes the warning with the design unit and the primary units declared after it.

		:param message:      The warning's message.
		:param designUnit:   The design unit declared too early.
		:param primaryUnits: The referenced primary units declared after the design unit, in the order of the document.
		"""
		super().__init__(message)
		self._designUnit =   designUnit
		self._primaryUnits = primaryUnits

	@readonly
	def DesignUnit(self) -> _DesignUnit:
		"""
		Read-only property to access the design unit declared too early (:attr:`_designUnit`).

		:returns: The design unit.
		"""
		return self._designUnit

	@readonly
	def PrimaryUnits(self) -> tuple[_PrimaryUnit, ...]:
		"""
		Read-only property to access the primary units declared after the design unit (:attr:`_primaryUnits`).

		:returns: A tuple containing the primary units, in the order of the document.
		"""
		return self._primaryUnits


@export
class PathLimitWarning(VHDLModelCriticalWarning):
	"""
	Raised when a process has more execution paths than allowed (:class:`~pyVHDLModel.Analysis.Paths.ExecutionPaths`).

	The process has no execution paths then, so an analysis based on them doesn't know this process.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_process:   ProcessStatement  #: The process.
	_pathLimit: int               #: The maximum number of execution paths.

	def __init__(self, message: str, /, *, process: ProcessStatement, pathLimit: int) -> None:
		"""
		Initializes the warning with the process and the path limit.

		:param message:   The warning's message.
		:param process:   The process.
		:param pathLimit: The maximum number of execution paths.
		"""
		super().__init__(message)
		self._process =   process
		self._pathLimit = pathLimit

	@readonly
	def Process(self) -> ProcessStatement:
		"""
		Read-only property to access the process (:attr:`_process`).

		:returns: The process.
		"""
		return self._process

	@readonly
	def PathLimit(self) -> int:
		"""
		Read-only property to access the maximum number of execution paths (:attr:`_pathLimit`).

		:returns: The maximum number of execution paths.
		"""
		return self._pathLimit


@export
class UninterpretedStatementWarning(VHDLModelCriticalWarning):
	"""
	Raised when the enumeration of execution paths (:class:`~pyVHDLModel.Analysis.Paths.ExecutionPaths`) skips a
	statement, which can't be interpreted.

	The values, which a skipped assignment or an assignment in a skipped loop assigns, aren't known. Other effects of the
	statement, e.g. the signals a procedure call assigns, are missing.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_statement: SequentialStatement  #: The skipped statement.

	def __init__(self, message: str, /, *, statement: SequentialStatement) -> None:
		"""
		Initializes the warning with the skipped statement.

		:param message:   The warning's message.
		:param statement: The skipped statement.
		"""
		super().__init__(message)
		self._statement = statement

	@readonly
	def Statement(self) -> SequentialStatement:
		"""
		Read-only property to access the skipped statement (:attr:`_statement`).

		:returns: The statement.
		"""
		return self._statement


@export
class StateMachineWarning(VHDLModelCriticalWarning):
	"""
	Base-class for the warnings raised by the extraction of state machines
	(:class:`~pyVHDLModel.Analysis.StateMachines.VHDLStateMachineExtractor`).

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.

	.. seealso::

	   * :class:`State machine not found warning <pyVHDLModel.Warning.StateMachineNotFoundWarning>`
	   * :class:`Not a state value warning <pyVHDLModel.Warning.NotAStateValueWarning>`
	   * :class:`Unsupported state machine warning <pyVHDLModel.Warning.UnsupportedStateMachineWarning>`
	"""

	_architecture: Architecture  #: The architecture containing the state machine.

	def __init__(self, message: str, /, *, architecture: Architecture) -> None:
		"""
		Initializes the warning with the architecture.

		:param message:      The warning's message.
		:param architecture: The architecture containing the state machine.
		"""
		super().__init__(message)
		self._architecture = architecture

	@readonly
	def Architecture(self) -> Architecture:
		"""
		Read-only property to access the architecture containing the state machine (:attr:`_architecture`).

		:returns: The architecture.
		"""
		return self._architecture


@export
class StateMachineNotFoundWarning(StateMachineWarning):
	"""
	Raised when an attribute marks a signal as a state register, but no state machine is found for the signal.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_marker: AttributeValue  #: The attribute value marking the signal.

	def __init__(self, message: str, /, *, marker: AttributeValue, architecture: Architecture) -> None:
		"""
		Initializes the warning with the attribute value marking the signal.

		:param message:      The warning's message.
		:param marker:       The attribute value marking the signal.
		:param architecture: The architecture searched for the state machine.
		"""
		super().__init__(message, architecture=architecture)
		self._marker = marker

	@readonly
	def Marker(self) -> AttributeValue:
		"""
		Read-only property to access the attribute value marking the signal (:attr:`_marker`).

		:returns: The attribute value.
		"""
		return self._marker


@export
class NotAStateValueWarning(StateMachineWarning):
	"""
	Raised when a value, which isn't a state, is assigned to a state register or its next-state signal.

	The state machine has no transition for this assignment.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_assignment: PathAssignment  #: The assignment.

	def __init__(self, message: str, /, *, assignment: PathAssignment, architecture: Architecture) -> None:
		"""
		Initializes the warning with the assignment.

		:param message:      The warning's message.
		:param assignment:   The assignment.
		:param architecture: The architecture containing the state machine.
		"""
		super().__init__(message, architecture=architecture)
		self._assignment = assignment

	@readonly
	def Assignment(self) -> PathAssignment:
		"""
		Read-only property to access the assignment (:attr:`_assignment`).

		:returns: The assignment on an execution path.
		"""
		return self._assignment


@export
class UnsupportedStateMachineWarning(StateMachineWarning):
	"""
	Raised when a state machine, or a part of it, isn't supported by the extraction.

	The message says what is missing in the state machine.

	.. important::

	   As a critical warning, it must be collected by a :class:`~pyTooling.Warning.WarningCollector` up the
	   call-hierarchy, otherwise :exc:`~pyTooling.Warning.UnhandledCriticalWarningError` is raised.
	"""

	_element: ModelEntity  #: The unsupported model element.

	def __init__(self, message: str, /, *, element: ModelEntity, architecture: Architecture) -> None:
		"""
		Initializes the warning with the unsupported model element.

		:param message:      The warning's message.
		:param element:      The unsupported statement or declaration.
		:param architecture: The architecture containing the state machine.
		"""
		super().__init__(message, architecture=architecture)
		self._element = element

	@readonly
	def Element(self) -> ModelEntity:
		"""
		Read-only property to access the unsupported model element (:attr:`_element`).

		:returns: The statement or declaration.
		"""
		return self._element


@export
class BlackboxWarning(VHDLModelWarning):
	"""
	Raised when a component could not be bound and is treated as a blackbox.

	Only a component allowing blackboxes - set on it or inherited, e.g. from its library or design
	(:attr:`~pyVHDLModel.Common.AllowBlackboxMixin.AllowBlackbox`) - becomes a blackbox, recorded in
	:attr:`Component.IsBlackbox <pyVHDLModel.DesignUnit.Component.IsBlackbox>`. For any other component without an
	entity, analysis raises a :exc:`~pyVHDLModel.Exception.VHDLModelException`.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.
	"""

	_instance:  Nullable[ComponentInstantiation]  #: The component instantiation treated as a blackbox.
	_component: Nullable[_Component]              #: The component that couldn't be bound.

	def __init__(
		self,
		message: str,
		/, *,
		instance: Nullable[ComponentInstantiation] = None,
		component: Nullable[_Component] = None
	) -> None:
		"""
		Initializes the warning with the instantiation and the component that couldn't be bound.

		:param message:   The warning's message.
		:param instance:  Optional, the component instantiation treated as a blackbox. Default: ``None``.
		:param component: Optional, the component that couldn't be bound. Default: ``None``.
		"""
		super().__init__(message)
		self._instance =  instance
		self._component = component

	@readonly
	def Instance(self) -> Nullable[ComponentInstantiation]:
		"""
		Read-only property to access the component instantiation treated as a blackbox (:attr:`_instance`).

		:returns: The instantiation, or ``None`` if it wasn't recorded.
		"""
		return self._instance

	@readonly
	def Component(self) -> Nullable[_Component]:
		"""
		Read-only property to access the component that couldn't be bound (:attr:`_component`).

		:returns: The component, or ``None`` if it wasn't recorded.
		"""
		return self._component
