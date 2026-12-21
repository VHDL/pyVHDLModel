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
# Copyright 2017-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
# Copyright 2016-2017 Patrick Lehmann - Dresden, Germany                                                               #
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

A helper class to implement namespaces and scopes.
"""
from __future__            import annotations

from typing                import TYPE_CHECKING, Generic, Iterable, TypeVar, Optional as Nullable

from pyTooling.Common      import getFullyQualifiedName
from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Warning     import WarningCollector

from pyVHDLModel.Base      import ModelEntity
from pyVHDLModel.Object    import Obj, Signal, Constant, Variable
from pyVHDLModel.Symbol    import ComponentInstantiationSymbol, Symbol, PossibleReference
from pyVHDLModel.Exception import DuplicateDeclarationWarning, NotInNamespaceError
if TYPE_CHECKING:
	from pyVHDLModel.DesignUnit import Component, UseClause as _UseClause
	from pyVHDLModel.Subprogram import PredefinedOperation
	from pyVHDLModel.Type       import BaseType, FullType

K = TypeVar("K")
O = TypeVar("O")


class ExtendedKeyError(KeyError):
	"""
	A :exc:`KeyError` reporting which namespaces were searched.

	Raised when a name cannot be resolved. Besides the key (:data:`key`), it carries every namespace
	visited while walking outwards (:data:`searchedNamespaces`).
	"""
	key: str                                   #: The key that was not found.
	searchedNamespaces: tuple[Namespace, ...]  #: The namespaces that were searched for the key.

	def __init__(self, key: str, searchedNamespaces: tuple[Namespace, ...], message: str) -> None:
		"""
		Initializes an extended key error.

		:param key:                The key that was not found.
		:param searchedNamespaces: The namespaces that were searched for the key.
		:param message:            The error message.
		"""
		super().__init__(message)

		self.key = key
		self.searchedNamespaces = searchedNamespaces


@export
class Import(metaclass=ExtendedType, slots=True):
	"""
	Represents a declaration imported into a namespace by a use clause.

	Besides the imported declaration (:data:`Element`), it records its origin (:data:`UseClause`), so a conflict between
	two use clauses can be reported with both use clauses.

	.. admonition:: Example

	   .. code-block:: VHDL

	      use ieee.numeric_std.all;
	      --  ^^^^^^^^^^^^^^^^^^^^^    <- UseClause, importing e.g. 'unsigned' as Element
	"""
	_element:   ModelEntity           #: The imported declaration.
	_useClause: Nullable[_UseClause]  #: The use clause importing the declaration, ``None`` for the implicit use clause.

	def __init__(self, element: ModelEntity, useClause: Nullable[_UseClause]) -> None:
		"""
		Initializes an imported declaration.

		:param element:   The imported declaration.
		:param useClause: The use clause importing the declaration, or ``None`` for the implicit ``use std.standard.all;``
		                  preceding every design unit.
		"""
		self._element =   element
		self._useClause = useClause

	@readonly
	def Element(self) -> ModelEntity:
		"""
		Read-only property to access the imported declaration (:attr:`_element`).

		:returns: The imported declaration.
		"""
		return self._element

	@readonly
	def UseClause(self) -> Nullable[_UseClause]:
		"""
		Read-only property to access the use clause importing the declaration (:attr:`_useClause`).

		:returns: The use clause, or ``None`` for the implicit ``use std.standard.all;``.
		"""
		return self._useClause

	def __repr__(self) -> str:
		"""
		Formats a representation of the imported declaration.

		**Format:** ``Import: <declaration> by <use clause>``, or ``... by implicit use clause``

		:returns: String representation of the imported declaration.
		"""
		origin = "implicit use clause" if self._useClause is None else str(self._useClause)
		return f"Import: {self._element!s} by {origin}"


@export
class LookupResult(metaclass=ExtendedType, slots=True):
	"""
	Represents the result of looking up an identifier at a place (:meth:`Namespace.Lookup`).

	The directly visible declarations (:data:`Declarations`) are either one declaration, which isn't overloadable, or one
	or more overloadable declarations (subprograms and enumeration literals). Use clauses importing conflicting
	declarations make none of them directly visible: they are listed as conflicts (:data:`Conflicts`) instead.
	"""
	_normalizedIdentifier: str                      #: The normalized (lower case) identifier looked up.
	_declarations:         tuple[ModelEntity, ...]  #: The directly visible declarations.
	_imports:              tuple[Import, ...]       #: The imported declarations among the directly visible ones.
	_conflicts:            tuple[Import, ...]       #: The imported declarations conflicting with each other.
	_searchedNamespaces:   tuple[Namespace, ...]    #: The namespaces searched, innermost first.

	def __init__(
		self,
		normalizedIdentifier: str,
		declarations:         tuple[ModelEntity, ...],
		imports:              tuple[Import, ...],
		conflicts:            tuple[Import, ...],
		searchedNamespaces:   tuple[Namespace, ...]
	) -> None:
		"""
		Initializes a lookup result.

		:param normalizedIdentifier: The normalized (lower case) identifier looked up.
		:param declarations:         The directly visible declarations, innermost first.
		:param imports:              The imported declarations among the directly visible ones.
		:param conflicts:            The imported declarations conflicting with each other.
		:param searchedNamespaces:   The namespaces searched, innermost first.
		"""
		self._normalizedIdentifier = normalizedIdentifier
		self._declarations =         declarations
		self._imports =              imports
		self._conflicts =            conflicts
		self._searchedNamespaces =   searchedNamespaces

	@readonly
	def NormalizedIdentifier(self) -> str:
		"""
		Read-only property to access the normalized (lower case) identifier looked up (:attr:`_normalizedIdentifier`).

		.. seealso::

		   * :term:`Normalized`

		:returns: The normalized identifier.
		"""
		return self._normalizedIdentifier

	@readonly
	def Declarations(self) -> tuple[ModelEntity, ...]:
		"""
		Read-only property to access the directly visible declarations (:attr:`_declarations`).

		Declarations of the innermost declarative region come first, then those of enclosing regions, then imported
		declarations.

		:returns: Tuple of directly visible declarations.
		"""
		return self._declarations

	@readonly
	def Imports(self) -> tuple[Import, ...]:
		"""
		Read-only property to access the imported declarations among the directly visible ones (:attr:`_imports`).

		:returns: Tuple of imported declarations with their use clauses.
		"""
		return self._imports

	@readonly
	def Conflicts(self) -> tuple[Import, ...]:
		"""
		Read-only property to access the imported declarations conflicting with each other (:attr:`_conflicts`).

		:returns: Tuple of imported declarations with their use clauses, empty if there is no conflict.
		"""
		return self._conflicts

	@readonly
	def SearchedNamespaces(self) -> tuple[Namespace, ...]:
		"""
		Read-only property to access the namespaces searched (:attr:`_searchedNamespaces`).

		:returns: Tuple of namespaces, innermost first.
		"""
		return self._searchedNamespaces

	@readonly
	def IsVisible(self) -> bool:
		"""
		Check if at least one declaration is directly visible (:attr:`_declarations`).

		:returns: ``True``, if at least one declaration is directly visible.
		"""
		return len(self._declarations) > 0

	@readonly
	def HasConflicts(self) -> bool:
		"""
		Check if use clauses imported conflicting declarations (:attr:`_conflicts`).

		:returns: ``True``, if conflicting declarations made none of them directly visible.
		"""
		return len(self._conflicts) > 0

	def __repr__(self) -> str:
		"""
		Formats a representation of the lookup result.

		**Format:** ``LookupResult: 'x' -> 1 declaration(s), 0 conflict(s)``

		:returns: String representation of the lookup result.
		"""
		return (
			f"LookupResult: '{self._normalizedIdentifier}' -> {len(self._declarations)} declaration(s), "
			f"{len(self._conflicts)} conflict(s)"
		)


@export
class Namespace(Generic[K, O]):
	"""
	Represents a namespace: the declared items visible in one declarative region.

	Namespaces nest, so a lookup that misses locally continues in the parent namespace
	(:data:`ParentNamespace`). That is what makes an entity's ports visible inside its architecture,
	and lets a process variable hide an outer signal.

	A namespace keeps three kinds of entries per normalized identifier:

	* the declarations of its region (:data:`Elements`), one entry per identifier,
	* the enumeration literals and physical units declared by the types among them (:data:`ImplicitDeclarations`), and
	* the declarations imported by use clauses (:data:`Imports`), each with its use clause.

	:meth:`Lookup` applies VHDL's visibility rules (IEEE Std 1076-2008, clause 12) to these entries.

	.. seealso::

	   * :class:`Concurrent declaration region <pyVHDLModel.Regions.ConcurrentDeclarationRegionMixin>`
	   * :class:`Sequential declaration region <pyVHDLModel.Regions.SequentialDeclarationRegionMixin>`
	"""
	_name:                   str                    #: The namespace's name.
	_parentNamespace:        Nullable[Namespace]    #: Reference to the enclosing namespace, ``None`` if outermost.
	_subNamespaces:          list[Namespace]        #: List of all nested namespaces, in the order they were linked.
	_elements:               dict[K, O]             #: All elements declared in this namespace, indexed by name.
	_implicitDeclarations:   dict[K, list[O]]       #: Enumeration literals and physical units of the declared types.
	_implicitOperations:     dict[K, list[O]]       #: Implicit operations of the declared types, indexed by the analysis.
	_hiddenOperations:       set[O]                 #: Implicit operations hidden by an explicit homograph (12.3).
	_imports:                dict[K, list[Import]]  #: All elements imported into this namespace, indexed by name.
	_sharesRegionWithParent: bool                   #: ``True`` if the parent namespace is the same declarative region.

	def __init__(
		self,
		name: str,
		parentNamespace: Nullable[Namespace] = None,
		sharesRegionWithParent: bool = False
	) -> None:
		"""
		Initializes a namespace.

		:param name:                   The namespace's name.
		:param parentNamespace:        Optional, reference to the enclosing namespace, or ``None`` for the outermost one.
		                               Default: ``None``. |br|
		                               This namespace is appended to the parent namespace's sub-namespaces.
		:param sharesRegionWithParent: Optional, ``True`` if the parent namespace is the same declarative region.
		                               Default: ``False``.
		:raises TypeError:             If parameter 'parentNamespace' is not of type :class:`Namespace`.
		"""
		self._name =                   name
		self._parentNamespace =        None
		self._subNamespaces =          []
		self._elements =               {}
		self._implicitDeclarations =   {}
		self._implicitOperations =     {}
		self._hiddenOperations =       set()
		self._imports =                {}
		self._sharesRegionWithParent = sharesRegionWithParent

		if parentNamespace is not None:
			self.ParentNamespace = parentNamespace

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@property
	def ParentNamespace(self) -> Nullable[Namespace]:
		"""
		Property to access the parent namespace (:attr:`_parentNamespace`).

		Assigning a namespace links both sides: this namespace leaves the sub-namespaces (:attr:`SubNamespaces`) of its
		previous parent namespace and is appended to the sub-namespaces of the new one. Assigning ``None`` unlinks this
		namespace from its parent namespace. Assigning the current parent namespace changes nothing.

		:returns:          The parent namespace, or ``None`` if this namespace is the outermost one.
		:raises TypeError: If the assigned value is not of type :class:`Namespace`.
		"""
		return self._parentNamespace

	@ParentNamespace.setter
	def ParentNamespace(self, parentNamespace: Nullable[Namespace]) -> None:
		if parentNamespace is not None and not isinstance(parentNamespace, Namespace):
			ex = TypeError("Parameter 'parentNamespace' is not of type 'Namespace'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parentNamespace)}'.")
			raise ex

		if parentNamespace is self._parentNamespace:
			return

		if self._parentNamespace is not None:
			self._parentNamespace._subNamespaces.remove(self)

		self._parentNamespace = parentNamespace
		if parentNamespace is not None:
			parentNamespace._subNamespaces.append(self)

	@readonly
	def SharesRegionWithParent(self) -> bool:
		"""
		Read-only property to access whether this namespace continues its parent's declarative region
		(:attr:`_sharesRegionWithParent`).

		.. hint::

		   An entity and its architecture form one VHDL declarative region, as do a package and its body,
		   even though each owns a namespace. A duplicate declaration is reported across such a link, while
		   a genuinely nested region - a process, a block - hides instead.

		:returns: ``True`` if the parent namespace is the same declarative region.
		"""
		return self._sharesRegionWithParent

	@readonly
	def SubNamespaces(self) -> list[Namespace]:
		"""
		Read-only property to access the sub namespaces (:attr:`_subNamespaces`).

		A sub-namespace is linked by assigning this namespace to its :attr:`ParentNamespace`. Several sub-namespaces may
		share a name, e.g. ``None`` for unlabeled processes.

		:returns: List of sub namespaces, in the order they were linked.
		"""
		return self._subNamespaces

	def AddElement(self, normalizedIdentifier: K, element: O, overloadable: bool = False) -> None:
		"""
		Add a declared item to this namespace, reporting a duplicate declaration.

		VHDL rejects two declarations sharing an identifier in one declarative region. A region can span
		more than one namespace - an entity and its architecture form one, as do a package and its body -
		so enclosing namespaces are searched too, but only while they share this one's region.

		Overloadable declarations (:attr:`~pyVHDLModel.Base.ModelEntity.IsOverloadable`) are exempt: several subprograms
		may share a name as long as their signatures differ. Signatures are not compared yet, so two subprograms sharing a
		name are always accepted.

		An item imported into a namespace (e.g. by a use clause) is no declaration of that namespace's region: it's kept
		apart (:meth:`AddImport`), so it never clashes with a declaration, and a lookup finds the declaration first.

		The enumeration literals of an enumerated type, the units of a physical type and the range record of a scalar type
		are added as implicit declarations (:meth:`AddImplicitDeclarations`). They are declarations of the region too
		(IEEE Std 1076-2008, 12.3): an enumeration literal or a physical unit of the identifier is reported as well,
		unless both declarations are overloadable. A range record has no name in VHDL (IEEE Std 1076-2019, 5.3.3.2), so it
		isn't reported.

		:param normalizedIdentifier:           The normalized (lower case) identifier being declared.
		:param element:                        The declared item.
		:param overloadable:                   Optional, ``True`` if this declaration may legally share its name.
		                                       Default: ``False``.
		:raises UnhandledCriticalWarningError: If the identifier is already declared in the declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.DuplicateDeclarationWarning`.
		"""
		from pyVHDLModel.Type import RecordType

		namespace = self
		while namespace is not None:
			existing = namespace._elements.get(normalizedIdentifier)
			# `existing is element` means the region is being re-indexed, not that the name is declared twice.
			isReindex =  existing is element
			isOverload = overloadable and existing is not None and existing.IsOverloadable
			if existing is None or isReindex or isOverload:
				existing = None
				for declaration in namespace._implicitDeclarations.get(normalizedIdentifier, ()):
					if declaration._parent is not element and not isinstance(declaration, RecordType) and not (
						overloadable and declaration.IsOverloadable
					):
						existing = declaration
						break

			if existing is not None:
				WarningCollector.Raise(DuplicateDeclarationWarning(
					f"Identifier '{normalizedIdentifier}' is already used for a declaration in '{namespace._name}'.",
					identifier=element.GetIdentifier(normalizedIdentifier),
					namespace=namespace,
					element=element,
					existing=existing
				))
				break

			namespace = namespace._parentNamespace if namespace._sharesRegionWithParent else None

		self._elements[normalizedIdentifier] = element
		self.AddImplicitDeclarations(element)

	def AddImplicitDeclarations(self, element: ModelEntity) -> None:
		"""
		Add the declarations an element of this namespace's region implies (:data:`ImplicitDeclarations`).

		These are the declarations of :meth:`~pyVHDLModel.Base.ModelEntity.IterateImplicitDeclarations`, e.g. the
		enumeration literals of an enumerated type. :meth:`AddElement` adds those of a declared item; an element, which
		isn't declared, adds its own, e.g. an anonymous type of ``std.standard`` its range record. Adding them again
		changes nothing.

		An enumeration literal or a physical unit, whose designator is already used for a declaration of the declarative
		region (:meth:`AddElement`), also for an enumeration literal or a physical unit of another type, is reported,
		unless both declarations are overloadable (IEEE Std 1076-2008, 12.3).

		:param element:                        The element implying the declarations.
		:raises UnhandledCriticalWarningError: If the designator of an implied declaration is already used for a
		                                       declaration in the declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.DuplicateDeclarationWarning`.
		"""
		from pyVHDLModel.Type import RecordType

		for declaration in element.IterateImplicitDeclarations():
			normalizedDesignator = declaration.NormalizedDesignator
			if (declarations := self._implicitDeclarations.get(normalizedDesignator)) is None:
				self._implicitDeclarations[normalizedDesignator] = [declaration]
			elif not any(existing is declaration for existing in declarations):
				declarations.append(declaration)
			else:
				continue

			# A range record has no name in VHDL (IEEE Std 1076-2019, 5.3.3.2).
			if isinstance(declaration, RecordType):
				continue

			isOverloadable = declaration.IsOverloadable
			namespace =      self
			while namespace is not None:
				existing = namespace._elements.get(normalizedDesignator)
				if existing is None or (isOverloadable and existing.IsOverloadable):
					existing = None
					for other in namespace._implicitDeclarations.get(normalizedDesignator, ()):
						if other is not declaration and not isinstance(other, RecordType) and not (
							isOverloadable and other.IsOverloadable
						):
							existing = other
							break

				if existing is not None:
					WarningCollector.Raise(DuplicateDeclarationWarning(
						f"Identifier '{normalizedDesignator}' is already used for a declaration in '{namespace._name}'.",
						identifier=declaration.GetIdentifier(normalizedDesignator),
						namespace=namespace,
						element=declaration,
						existing=existing
					))
					break

				namespace = namespace._parentNamespace if namespace._sharesRegionWithParent else None

	def RemoveElement(self, normalizedIdentifier: K, element: O) -> None:
		"""
		Remove a declared item from this namespace.

		The enumeration literals, physical units and the range record declared by the item, which this namespace holds, are
		removed too, as are the implicit operations of the item and of its range record.

		:param normalizedIdentifier: The normalized (lower case) identifier of the declared item.
		:param element:              The declared item.
		:raises NotInNamespaceError: If the identifier isn't declared in this namespace.
		:raises NotInNamespaceError: If the identifier refers to another element, e.g. a duplicate declaration.
		"""
		if (existing := self._elements.get(normalizedIdentifier)) is None:
			raise NotInNamespaceError(
				f"Namespace '{self._name}' has no element '{normalizedIdentifier}'.",
				identifier=element.GetIdentifier(normalizedIdentifier),
				namespace=self
			)
		elif existing is not element:
			ex = NotInNamespaceError(
				f"Namespace '{self._name}' has another element for '{normalizedIdentifier}'.",
				identifier=element.GetIdentifier(normalizedIdentifier),
				namespace=self
			)
			ex.add_note(f"Found element of type '{getFullyQualifiedName(existing)}'.")
			raise ex

		del self._elements[normalizedIdentifier]

		# The declarations the item implied when it was added, e.g. no range record before its VHDL version became 2019.
		declaringTypes = {id(element)}
		for normalizedDesignator, declarations in list(self._implicitDeclarations.items()):
			keptDeclarations = []
			for declaration in declarations:
				if declaration._parent is element:
					declaringTypes.add(id(declaration))
				else:
					keptDeclarations.append(declaration)

			if len(keptDeclarations) == 0:
				del self._implicitDeclarations[normalizedDesignator]
			else:
				declarations[:] = keptDeclarations

		# The analysis indexed the implicit operations of a full type and of its range record, if it ran.
		for normalizedDesignator, operations in list(self._implicitOperations.items()):
			operations[:] = [operation for operation in operations if id(operation._parent) not in declaringTypes]
			if len(operations) == 0:
				del self._implicitOperations[normalizedDesignator]

		self._hiddenOperations = {
			operation for operation in self._hiddenOperations if id(operation._parent) not in declaringTypes
		}

	def AddImport(self, normalizedIdentifier: K, element: O, useClause: Nullable[_UseClause]) -> None:
		"""
		Add an item imported by a use clause to this namespace.

		An imported item is declared elsewhere, so it's kept apart from the declarations (:meth:`AddElement`): it never
		clashes with a declaration, and a declaration of the same identifier hides it (:meth:`Lookup`). Several items can
		be imported for the same identifier, e.g. overloaded subprograms, or conflicting declarations of two packages. The
		same item imported by several use clauses is kept once per use clause, because their positions differ; importing
		it again by the same use clause changes nothing.

		Imports are computed by the analysis (:meth:`~pyVHDLModel.Design.Analyze`): adding, removing or moving a declaration
		of a package or a use clause doesn't update them, a later analysis does. Until then, :meth:`Lookup` ignores an
		import by a removed use clause; a declaration removed from its package stays imported.

		:param normalizedIdentifier: The normalized (lower case) identifier of the imported item.
		:param element:              The imported item, e.g. a package, a type or a subprogram.
		:param useClause:            The use clause importing the item, or ``None`` for the implicit
		                             ``use std.standard.all;``.
		"""
		if (imports := self._imports.get(normalizedIdentifier)) is None:
			self._imports[normalizedIdentifier] = [Import(element, useClause)]
		elif not any(existing._element is element and existing._useClause is useClause for existing in imports):
			imports.append(Import(element, useClause))

	def AddImports(self, declarations: Iterable[ModelEntity], useClause: Nullable[_UseClause]) -> None:
		"""
		Add declarations imported by a use clause to this namespace, each with the declarations it implies.

		A declaration is imported by each of its normalized identifiers (``NormalizedIdentifiers``),
		an implied declaration (:meth:`~pyVHDLModel.Base.ModelEntity.IterateImplicitDeclarations`), e.g. an enumeration
		literal, by its normalized designator.

		:param declarations: The imported declarations, e.g. of a package
		                     (:meth:`~pyVHDLModel.DesignUnit.Package.IterateDeclarations`).
		:param useClause:    The use clause importing the declarations, or ``None`` for the implicit
		                     ``use std.standard.all;``.
		"""
		for declaration in declarations:
			for normalizedIdentifier in declaration.NormalizedIdentifiers:
				self.AddImport(normalizedIdentifier, declaration, useClause)

			for implicitDeclaration in declaration.IterateImplicitDeclarations():
				self.AddImport(implicitDeclaration.NormalizedDesignator, implicitDeclaration, useClause)

	def RemoveImport(self, normalizedIdentifier: K, element: O) -> None:
		"""
		Remove an imported item from this namespace.

		Declarations of the same identifier and other items imported for it are kept.

		:param normalizedIdentifier: The normalized (lower case) identifier of the imported item.
		:param element:              The imported item.
		:raises NotInNamespaceError: If the identifier isn't imported into this namespace.
		:raises NotInNamespaceError: If the identifier refers to other imported items only.
		"""
		if (imports := self._imports.get(normalizedIdentifier)) is None:
			raise NotInNamespaceError(
				f"Namespace '{self._name}' has no import '{normalizedIdentifier}'.",
				identifier=element.GetIdentifier(normalizedIdentifier),
				namespace=self
			)

		for index, existing in enumerate(imports):
			if existing._element is element:
				break
		else:
			ex = NotInNamespaceError(
				f"Namespace '{self._name}' has another import for '{normalizedIdentifier}'.",
				identifier=element.GetIdentifier(normalizedIdentifier),
				namespace=self
			)
			for existing in imports:
				ex.add_note(f"Found element of type '{getFullyQualifiedName(existing._element)}'.")
			raise ex

		del imports[index]
		if len(imports) == 0:
			del self._imports[normalizedIdentifier]

	def ClearImports(self) -> None:
		"""
		Remove all imported items from this namespace.

		The declarations (:data:`Elements`) are kept.
		"""
		self._imports.clear()

	def AddImplicitOperations(self, fullType: FullType) -> None:
		"""
		Add the implicit operations of a full type declared in this namespace's region (:data:`ImplicitOperations`), with
		those of its range record (:meth:`~pyVHDLModel.Type.FullType.IterateImplicitOperations`).

		The analysis adds them after the type marks are resolved (:meth:`~pyVHDLModel.Design.IndexImplicitOperations`):
		the operations of an array type depend on its element type. Adding them again changes nothing.

		An implicit operation, whose homograph - a declaration of the same designator, which isn't overloadable, or a
		subprogram of the same designator and the same parameter and result type profile
		(:meth:`~pyVHDLModel.Subprogram.SubprogramSignature.HasSameTypeProfile`) - is declared explicitly in the type's
		region, is hidden by it (IEEE Std 1076-2008, 12.3): it's kept apart (:data:`HiddenOperations`), neither found in
		this namespace nor imported by a use clause (:meth:`ImportImplicitOperations`).

		A homograph, which isn't overloadable, is reported too, once per designator and type.

		:param fullType:                       The full type declaring the operations
		                                       (:attr:`~pyVHDLModel.Type.FullType.ImplicitOperations`).
		:raises UnhandledCriticalWarningError: If a declaration, which isn't overloadable, uses the designator of an
		                                       implicit operation and no :class:`~pyTooling.Warning.WarningCollector`
		                                       collects the :exc:`~pyVHDLModel.Exception.DuplicateDeclarationWarning`.
		"""
		from pyVHDLModel.Subprogram import Subprogram

		region =              fullType._parent
		reportedDesignators = set()
		for operation in fullType.IterateImplicitOperations():
			normalizedDesignator = operation.NormalizedDesignator
			hidingDeclaration =    None
			if normalizedDesignator in self._elements:
				for declaration in region._DeclarationsNamed({normalizedDesignator}):
					if not declaration.IsOverloadable or (
						isinstance(declaration, Subprogram) and declaration.Signature.HasSameTypeProfile(operation.Signature)
					):
						hidingDeclaration = declaration
						break

			if hidingDeclaration is not None:
				# Deviation from IEEE Std 1076-2008, 12.3: the LRM lets a homograph, which isn't overloadable, hide the
				# implicit operation silently; GHDL and nvc reject it ("already used for a declaration" / "already declared in
				# this region"). It's hidden as the LRM says, and reported as the tools do.
				if (
					not hidingDeclaration.IsOverloadable
					and operation not in self._hiddenOperations
					and normalizedDesignator not in reportedDesignators
				):
					reportedDesignators.add(normalizedDesignator)
					WarningCollector.Raise(DuplicateDeclarationWarning(
						f"Identifier '{normalizedDesignator}' is already used for a declaration in '{self._name}'.",
						identifier=hidingDeclaration.GetIdentifier(normalizedDesignator),
						namespace=self,
						element=hidingDeclaration,
						existing=operation
					))

				self._hiddenOperations.add(operation)
			elif (operations := self._implicitOperations.get(normalizedDesignator)) is None:
				self._implicitOperations[normalizedDesignator] = [operation]
			elif not any(existing is operation for existing in operations):
				operations.append(operation)

	def ImportImplicitOperations(self) -> None:
		"""
		Import the implicit operations of the full types imported into this namespace (IEEE Std 1076-2008, 12.4).

		An imported full type brings its implicit operations along, with the same use clause, a scalar type also those of
		its range record (:meth:`~pyVHDLModel.Type.FullType.IterateImplicitOperations`); so does a subtype a use clause
		names as package member (``use work.p.S;``), the operations of its base type. The analysis imports them after the
		implicit operations are created (:meth:`~pyVHDLModel.Design.IndexImplicitOperations`). An operation hidden by an
		explicit homograph in the type's region (:data:`HiddenOperations`) isn't imported. Importing them again changes
		nothing.
		"""
		from pyVHDLModel.Regions import DeclarativeRegionMixin
		from pyVHDLModel.Symbol  import PackageMemberReferenceSymbol
		from pyVHDLModel.Type    import FullType, Subtype

		for normalizedIdentifier, imports in list(self._imports.items()):
			for imported in imports:
				element =   imported._element
				useClause = imported._useClause
				if isinstance(element, FullType):
					fullType = element
				elif (
					isinstance(element, Subtype)
					and isinstance(element._baseType, FullType)
					and useClause is not None
					and any(
						isinstance(symbol, PackageMemberReferenceSymbol)
						and symbol._name._normalizedIdentifier == normalizedIdentifier
						for symbol in useClause._symbols
					)
				):
					fullType = element._baseType
				else:
					continue

				# The region declaring the type; the parent of a range record is its scalar type.
				hiddenOperations = fullType.GetAncestor(DeclarativeRegionMixin)._namespace._hiddenOperations
				for operation in fullType.IterateImplicitOperations():
					if operation not in hiddenOperations:
						self.AddImport(operation.NormalizedDesignator, operation, useClause)

	def ClearImplicitOperations(self) -> None:
		"""
		Remove the implicit operations of the declared full types from this namespace (:data:`ImplicitOperations`), also
		the hidden ones (:data:`HiddenOperations`).

		The declarations (:data:`Elements`) and their enumeration literals and physical units are kept.
		"""
		self._implicitOperations.clear()
		self._hiddenOperations.clear()

	@readonly
	def Elements(self) -> dict[K, O]:
		"""
		Read-only property to access the elements declared in this namespace (:attr:`_elements`).

		:returns: Dictionary of declared elements, indexed by normalized identifier.
		"""
		return self._elements

	@readonly
	def ImplicitDeclarations(self) -> dict[K, list[O]]:
		"""
		Read-only property to access the enumeration literals, physical units and range records declared by the types of
		this namespace (:attr:`_implicitDeclarations`).

		:returns: Dictionary of lists of enumeration literals, physical units and range records, indexed by normalized
		          designator (:attr:`~pyVHDLModel.Expression.EnumerationLiteral.NormalizedDesignator`).
		"""
		return self._implicitDeclarations

	@readonly
	def ImplicitOperations(self) -> dict[K, list[PredefinedOperation]]:
		"""
		Read-only property to access the implicit operations of the full types declared in this namespace's region
		(:attr:`_implicitOperations`).

		The analysis indexes them (:meth:`AddImplicitOperations`), after the type marks are resolved.

		:returns: Dictionary of lists of predefined operators, functions and procedures, indexed by normalized designator
		          (:attr:`~pyVHDLModel.Subprogram.Subprogram.NormalizedDesignator`).
		"""
		return self._implicitOperations

	@readonly
	def HiddenOperations(self) -> set[PredefinedOperation]:
		"""
		Read-only property to access the implicit operations of the full types declared in this namespace's region, which
		an explicitly declared homograph hides (:attr:`_hiddenOperations`, IEEE Std 1076-2008, 12.3).

		The analysis collects them (:meth:`AddImplicitOperations`).

		:returns: Set of predefined operators, functions and procedures.
		"""
		return self._hiddenOperations

	@readonly
	def Imports(self) -> dict[K, list[Import]]:
		"""
		Read-only property to access the elements imported into this namespace (:attr:`_imports`).

		:returns: Dictionary of lists of imported elements with their use clauses, indexed by normalized identifier.
		"""
		return self._imports

	def FindDeclarations(self, normalizedIdentifier: K) -> tuple[ModelEntity, ...]:
		"""
		Return the declarations of an identifier in this namespace's own declarative region.

		Neither imported items nor enclosing namespaces are searched; this is the lookup of the suffix of an expanded name
		like ``pkg.T``. All overloads of a subprogram are returned, as are enumeration literals and physical units.

		:param normalizedIdentifier: The normalized (lower case) identifier or designator
		                             (:attr:`~pyVHDLModel.Expression.EnumerationLiteral.NormalizedDesignator`).
		:returns:                    Tuple of declarations in declaration order, enumeration literals and physical units
		                             last.
		"""
		return tuple(declaration for declaration, _ in self._GetDeclarationsOf(normalizedIdentifier))

	def _GetDeclarationsOf(self, normalizedIdentifier: K) -> list[tuple[ModelEntity, ModelEntity]]:
		"""
		Return the declarations of an identifier in this namespace, each with the item deciding its declaration order.

		An overloadable declaration (:attr:`~pyVHDLModel.Base.ModelEntity.IsOverloadable`) is expanded to all overloads of
		its declarative region. An enumeration literal, a physical unit, a range record or an implicit operation is ordered
		by its type, an implicit operation of a range record by the record's scalar type.

		:param normalizedIdentifier: The normalized (lower case) identifier or designator.
		:returns:                    List of (declaration, item in declaration order) pairs.
		"""
		from pyVHDLModel.Regions import DeclarativeRegionMixin

		declarations = []
		if (element := self._elements.get(normalizedIdentifier)) is not None:
			region = element._parent
			if element.IsOverloadable and isinstance(region, DeclarativeRegionMixin):
				for declaration in region._Declarations():
					if (
						declaration.IsOverloadable
						and normalizedIdentifier in declaration.NormalizedIdentifiers
					):
						declarations.append((declaration, declaration))
			else:
				declarations.append((element, element))

		for declaration in self._implicitDeclarations.get(normalizedIdentifier, ()):
			declarations.append((declaration, declaration._parent))

		for operation in self._implicitOperations.get(normalizedIdentifier, ()):
			declarations.append((operation, self._GetAnchorOf(operation._parent)))

		return declarations

	def _GetAnchorOf(self, place: Nullable[ModelEntity]) -> Nullable[ModelEntity]:
		"""
		Return the item of this namespace's declarative region containing a place.

		:param place: The model entity, at which an identifier is looked up, or ``None``.
		:returns:     The place itself or its ancestor, whose parent is the declarative region of this namespace, or
		              ``None``, if the place isn't inside the region, e.g. inside an architecture of an entity.
		"""
		from pyVHDLModel.Regions import DeclarativeRegionMixin

		item = place
		while item is not None:
			parent = item._parent
			if isinstance(parent, DeclarativeRegionMixin) and parent._namespace is self:
				return item

			item = parent

		return None

	def Lookup(self, normalizedIdentifier: K, place: Nullable[ModelEntity] = None) -> LookupResult:
		"""
		Look up the declarations of an identifier directly visible at a place inside this namespace's region.

		.. rubric:: Rules (IEEE Std 1076-2008, clause 12)

		* Namespaces are searched from this one outwards (:attr:`ParentNamespace`).
		* Declaration order: a declaration or a use clause is visible after its own place in its declarative region. The
		  place is the model entity at which the identifier is used, e.g. the declaration containing a type mark; with
		  ``None``, every declaration is visible, as from the statements of a region. A full type is visible from its
		  incomplete type declaration on.
		* A declaration hides the declarations of the same identifier in enclosing regions. Overloadable declarations
		  (:attr:`~pyVHDLModel.Base.ModelEntity.IsOverloadable`: subprograms, enumeration literals, subprogram aliases) of
		  all regions coexist, until a region declares the identifier as something not overloadable.
		* A declaration of the identifier in the region or in an enclosing region hides every imported declaration of the
		  same identifier, unless both are overloadable.
		* Imported declarations of all use clauses visible at the place are potentially visible: overloadable ones coexist;
		  if one of two different ones isn't overloadable, neither is directly visible, and both are reported as conflicts
		  (IEEE Std 1076-2008, 12.4 c)). An alias and the declaration its name denotes are two declarations, so they
		  conflict too, as do two aliases, unless they are overloadable. The same declaration imported twice is no conflict.
		* An imported implicit operation isn't directly visible, if an imported explicit declaration is its homograph: a
		  declaration of the same designator, which isn't overloadable, or a subprogram of the same parameter and result
		  type profile (:meth:`~pyVHDLModel.Subprogram.SubprogramSignature.HasSameTypeProfile`), e.g. an explicit ``"="``
		  of another package for the type (IEEE Std 1076-2008, 12.4 b)).
		* Imports are those of the last analysis; an import by a removed use clause is ignored.

		Otherwise, overloadable declarations aren't compared by their parameter and result type profiles, so a homograph
		doesn't hide an overloadable declaration.

		:param normalizedIdentifier: The normalized (lower case) identifier or designator
		                             (:attr:`~pyVHDLModel.Expression.EnumerationLiteral.NormalizedDesignator`).
		:param place:                Optional, the model entity at which the identifier is used. Default: ``None``.
		:returns:                    The directly visible declarations, or the conflicts, and the searched namespaces.
		"""
		from pyVHDLModel.Subprogram import PredefinedSubprogramMixin, Subprogram
		from pyVHDLModel.Type       import FullType, AnonymousType

		declarations =       []
		imports =            []
		searchedNamespaces = []
		isHidden =           False

		namespace = self
		while namespace is not None:
			searchedNamespaces.append(namespace)
			anchor =    namespace._GetAnchorOf(place)
			inclusive = anchor is not place

			for declaration, item in namespace._GetDeclarationsOf(normalizedIdentifier):
				if anchor is not None and not anchor._parent.Precedes(item, anchor, inclusive):
					# A full type is visible from its incomplete type declaration on.
					if not isinstance(declaration, FullType) or not any(
						isinstance(incompleteType, AnonymousType)
						and incompleteType._normalizedIdentifier == normalizedIdentifier
						and anchor._parent.Precedes(incompleteType, anchor, inclusive)
						for incompleteType in anchor._parent._Declarations()
					):
						continue

				if declaration.IsOverloadable:
					declarations.append(declaration)
				else:
					# Not overloadable: it hides every declaration further out and every import, unless an inner overloadable
					# declaration hides it.
					if len(declarations) == 0:
						declarations.append(declaration)

					isHidden = True
					break

			if isHidden:
				break

			for imported in namespace._imports.get(normalizedIdentifier, ()):
				# An import by a removed use clause waits for the next analysis to vanish.
				useClause = imported._useClause
				if useClause is not None and useClause._parent is None:
					continue
				elif anchor is None or anchor._parent.Precedes(useClause, anchor, inclusive):
					imports.append(imported)

			namespace = namespace._parentNamespace

		if isHidden or len(imports) == 0:
			return LookupResult(normalizedIdentifier, tuple(declarations), (), (), tuple(searchedNamespaces))

		distinctImports = []
		for imported in imports:
			if not any(existing._element is imported._element for existing in distinctImports):
				distinctImports.append(imported)

		# An implicit operation isn't made directly visible beside an explicit homograph (IEEE Std 1076-2008, 12.4 b)).
		explicitImports = [
			imported for imported in distinctImports if not isinstance(imported._element, PredefinedSubprogramMixin)
		]
		if 0 < len(explicitImports) < len(distinctImports):
			if any(not imported._element.IsOverloadable for imported in explicitImports):
				distinctImports = explicitImports
			else:
				typeProfiles = set()
				for imported in explicitImports:
					explicit = imported._element
					if isinstance(explicit, Subprogram) and (typeProfile := explicit.Signature._TypeProfile()) is not None:
						typeProfiles.add(typeProfile)

				if len(typeProfiles) > 0:
					distinctImports = [
						imported for imported in distinctImports
						if not isinstance(imported._element, PredefinedSubprogramMixin)
						or imported._element.Signature._TypeProfile() not in typeProfiles
					]

		if len(declarations) > 0:
			# Declared overloadable declarations hide imported declarations, which aren't overloadable.
			visibleImports = tuple(imported for imported in distinctImports if imported._element.IsOverloadable)
		elif len(distinctImports) == 1 or all(imported._element.IsOverloadable for imported in distinctImports):
			visibleImports = tuple(distinctImports)
		else:
			return LookupResult(normalizedIdentifier, (), (), tuple(distinctImports), tuple(searchedNamespaces))

		return LookupResult(
			normalizedIdentifier,
			(*declarations, *(imported._element for imported in visibleImports)),
			visibleImports,
			(),
			tuple(searchedNamespaces)
		)

	def FindComponent(self, componentSymbol: ComponentInstantiationSymbol) -> Component:
		"""
		Find the component directly visible for a component symbol (:meth:`Lookup`).

		:param componentSymbol:   The symbol of a component instantiation.
		:returns:                 The component.
		:raises ExtendedKeyError: If no declaration of the symbol's identifier is directly visible.
		:raises TypeError:        If the directly visible declaration isn't a component.
		"""
		from pyVHDLModel.DesignUnit import Component

		key =    componentSymbol._name._identifier
		result = self.Lookup(componentSymbol._name._normalizedIdentifier)
		if not result.IsVisible:
			names = ", ".join(namespace._name for namespace in result._searchedNamespaces)
			ex =    ExtendedKeyError(key, result._searchedNamespaces, f"Component '{key}' not found in: {names}.")
			for imported in result._conflicts:
				ex.add_note(f"Conflicting import: {imported!r}")
			raise ex

		element = result._declarations[0]
		if isinstance(element, Component):
			return element

		ex = TypeError(f"Found element '{key}', but it is not a component.")
		ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
		raise ex

	def FindSubtype(self, subtypeSymbol: Symbol) -> BaseType:
		"""
		Find the type or subtype directly visible for a subtype symbol (:meth:`Lookup`).

		:param subtypeSymbol:     The symbol of a type mark.
		:returns:                 The type or subtype.
		:raises ExtendedKeyError: If no declaration of the symbol's identifier is directly visible.
		:raises TypeError:        If the directly visible declaration is a subtype, but the symbol expects none.
		:raises TypeError:        If the directly visible declaration is a type, but the symbol expects none.
		:raises TypeError:        If the directly visible declaration is neither a type nor a subtype.
		"""
		from pyVHDLModel.Type import Subtype, FullType

		key =    subtypeSymbol._name._identifier
		result = self.Lookup(subtypeSymbol._name._normalizedIdentifier)
		if not result.IsVisible:
			names = ", ".join(namespace._name for namespace in result._searchedNamespaces)
			ex =    ExtendedKeyError(key, result._searchedNamespaces, f"Subtype '{key}' not found in: {names}.")
			for imported in result._conflicts:
				ex.add_note(f"Conflicting import: {imported!r}")
			raise ex

		element = result._declarations[0]
		if isinstance(element, Subtype):
			if PossibleReference.Subtype in subtypeSymbol._possibleReferences:
				return element

			ex = TypeError(f"Found subtype '{key}', but it was not expected.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			ex.add_note(f"Expected one of: {subtypeSymbol._possibleReferences}.")
			raise ex
		elif isinstance(element, FullType):
			if PossibleReference.Type in subtypeSymbol._possibleReferences:
				return element

			ex = TypeError(f"Found type '{key}', but it was not expected.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			ex.add_note(f"Expected one of: {subtypeSymbol._possibleReferences}.")
			raise ex

		ex = TypeError(f"Found element '{key}', but it is not a type or subtype.")
		ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
		raise ex

	def FindObject(self, objectSymbol: Symbol) -> Obj:
		"""
		Find the object directly visible for an object symbol (:meth:`Lookup`).

		:param objectSymbol:      The symbol of an object.
		:returns:                 The signal, constant or variable.
		:raises ExtendedKeyError: If no declaration of the symbol's identifier is directly visible.
		:raises TypeError:        If the directly visible declaration is a signal, but the symbol expects none.
		:raises TypeError:        If the directly visible declaration is a constant, but the symbol expects none.
		:raises TypeError:        If the directly visible declaration is a variable, but the symbol expects none.
		:raises TypeError:        If the directly visible declaration is no object.
		"""
		key =    objectSymbol._name._identifier
		result = self.Lookup(objectSymbol._name._normalizedIdentifier)
		if not result.IsVisible:
			names = ", ".join(namespace._name for namespace in result._searchedNamespaces)
			ex =    ExtendedKeyError(key, result._searchedNamespaces, f"Object '{key}' not found in: {names}.")
			for imported in result._conflicts:
				ex.add_note(f"Conflicting import: {imported!r}")
			raise ex

		element =            result._declarations[0]
		possibleReferences = objectSymbol._possibleReferences
		if isinstance(element, Signal):
			if PossibleReference.Signal in possibleReferences or PossibleReference.SignalAttribute in possibleReferences:
				return element

			ex = TypeError(f"Found signal '{key}', but it was not expected.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			ex.add_note(f"Expected one of: {possibleReferences}.")
			raise ex
		elif isinstance(element, Constant):
			if PossibleReference.Constant in possibleReferences:
				return element

			ex = TypeError(f"Found constant '{key}', but it was not expected.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			ex.add_note(f"Expected one of: {possibleReferences}.")
			raise ex
		elif isinstance(element, Variable):
			if PossibleReference.Variable in possibleReferences:
				return element

			ex = TypeError(f"Found variable '{key}', but it was not expected.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			ex.add_note(f"Expected one of: {possibleReferences}.")
			raise ex

		ex = TypeError(f"Found element '{key}', but it is not an object.")
		ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
		raise ex
