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

Instantiations of packages, procedures, functions and protected types.
"""
from __future__              import annotations

from typing                  import TYPE_CHECKING, Generator, Iterable, Optional as Nullable, Self

from pyTooling.Common        import getFullyQualifiedName
from pyTooling.Decorators    import export, readonly
from pyTooling.MetaClasses   import ExtendedType
from pyTooling.Warning       import WarningCollector

from pyVHDLModel.Exception   import PackageInstantiationNotLinkedError, GenericMapWarning, NotImplementedWarning, \
                                    UnresolvedNameWarning
from pyVHDLModel.Base        import ModelEntity
from pyVHDLModel.Name        import OpenName, SimpleName
from pyVHDLModel.DesignUnit  import DesignUnit, Package, ContextUnion
from pyVHDLModel.Association import GenericAssociationItem, GenericMapAspectMixin
from pyVHDLModel.Interface   import GenericInterfaceItemMixin, GenericSubprogramInterfaceItemMixin, \
                                    GenericConstantInterfaceItem, GenericTypeInterfaceItem, \
                                    GenericPackageInterfaceItem, SingleGenericConstantDeclaration, ConverseModeView
from pyVHDLModel.Type        import FullType
from pyVHDLModel.Subprogram  import Procedure, Function, Subprogram, SubprogramWithoutBodyMixin, PredefinedOperation
from pyVHDLModel.Regions     import DeclarativePartMixin, DeclarativeRegionMixin
from pyVHDLModel.Symbol      import Symbol, PackageReferenceSymbol, SubprogramReferenceSymbol, SubtypeSymbol

if TYPE_CHECKING:
	from pyVHDLModel.Visitor   import Visitor


@export
class GenericInstantiationMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin-class for instantiations passing generic actuals.

	.. seealso::

	   * :class:`Generic entity instantiation mixin <pyVHDLModel.Instantiation.GenericEntityInstantiationMixin>`
	   * :class:`Subprogram instantiation mixin <pyVHDLModel.Instantiation.SubprogramInstantiationMixin>`
	   * :class:`Package instantiation <pyVHDLModel.Instantiation.PackageInstantiation>`
	"""
	def __init__(self) -> None:
		"""
		Initializes a generic instantiation.
		"""
		pass


@export
class GenericEntityInstantiationMixin(GenericInstantiationMixin, mixin=True):
	"""
	A mixin-class for instantiations of a design entity.
	"""
	def __init__(self) -> None:
		"""
		Initializes a generic entity instantiation.
		"""
		pass


@export
class SubprogramInstantiationMixin(GenericInstantiationMixin, GenericMapAspectMixin, mixin=True):
	"""
	A mixin-class for instantiations of a generic subprogram.

	.. seealso::

	   * :class:`Procedure instantiation <pyVHDLModel.Instantiation.ProcedureInstantiation>`
	   * :class:`Function instantiation <pyVHDLModel.Instantiation.FunctionInstantiation>`
	"""
	_subprogramReference: SubprogramReferenceSymbol  #: Reference to the instantiated generic subprogram.

	def __init__(
		self,
		subprogramReference: SubprogramReferenceSymbol,
		genericAssociationItems: Nullable[Iterable[GenericAssociationItem]] = None
	) -> None:
		"""
		Initializes a subprogram instantiation.

		:param subprogramReference:     Reference to the instantiated generic subprogram.
		:param genericAssociationItems: Optional, list of all generic associations in the generic map aspect.
		                                Default: ``None``, no generic associations.
		"""
		super().__init__()
		GenericMapAspectMixin.__init__(self, genericAssociationItems)

		self._subprogramReference = subprogramReference
		subprogramReference.Parent = self

	@readonly
	def SubprogramReference(self) -> SubprogramReferenceSymbol:
		"""
		Read-only property to access the subprogram reference (:attr:`_subprogramReference`).

		:returns: The subprogram reference.
		"""
		return self._subprogramReference



@export
class ProcedureInstantiation(Procedure, SubprogramWithoutBodyMixin, SubprogramInstantiationMixin):
	"""
	Represents the instantiation of a generic procedure.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure p is new gp generic map (N => 1);
	      --        ^                                   <- Identifier
	      --                 ^^                         <- GenericProcedure
	"""

	def __init__(
		self,
		identifier: str,
		subprogramReference: SubprogramReferenceSymbol,
		genericAssociationItems: Nullable[Iterable[GenericAssociationItem]] = None,
		genericItems: Nullable[Iterable] = None,
		parameterItems: Nullable[Iterable] = None,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None,
		genericGroups: Nullable[Iterable] = None,
		parameterGroups: Nullable[Iterable] = None
	) -> None:
		"""
		Initializes a procedure instantiation.

		:param identifier:              The identifier of a model entity.
		:param subprogramReference:     Reference to the instantiated generic subprogram.
		:param genericAssociationItems: Optional, list of all generic associations in the generic map aspect.
		                                Default: ``None``, no generic associations.
		:param genericItems:            Optional, list of all generics, in declaration order.
		                                Default: ``None``, no generics.
		:param parameterItems:          Optional, list of all parameters, in declaration order.
		                                Default: ``None``, no parameters.
		:param documentation:           Optional, the documentation comment associated with this declaration.
		                                Default: ``None``, no documentation.
		:param parent:                  Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param genericGroups:           Optional, list of generic groups partitioning the generics, in declaration
		                                order. Default: ``None``, one unnamed generic group.
		:param parameterGroups:         Optional, list of parameter groups partitioning the parameters, in declaration
		                                order. Default: ``None``, one unnamed parameter group.
		"""
		super().__init__(identifier, documentation, parent)
		SubprogramWithoutBodyMixin.__init__(self, genericItems, parameterItems, genericGroups, parameterGroups)
		SubprogramInstantiationMixin.__init__(self, subprogramReference, genericAssociationItems)

	def Copy(self) -> Self:
		"""
		Create a copy of this procedure instantiation.

		The copy has no parent. Its generic procedure and its generic associations are copies of this instantiation's.

		:returns: The new procedure instantiation.
		"""
		return self._ModelClass()(
			self._identifier,
			self._subprogramReference.Copy(),
			[association.Copy() for association in self._genericAssociationItems],
			documentation=self._documentation
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this procedure instantiation, its generic procedure and its generic map aspect with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitProcedureInstantiation(self)
		self._subprogramReference.Visit(visitor)
		self._VisitGenericMapAspect(visitor)
		visitor.VisitTerminator(self)
		visitor.DepartProcedureInstantiation(self)


@export
class FunctionInstantiation(Function, SubprogramWithoutBodyMixin, SubprogramInstantiationMixin):
	"""
	Represents the instantiation of a generic function.

	.. admonition:: Example

	   .. code-block:: VHDL

	      function f is new gf generic map (N => 1);
	      --       ^                                   <- Identifier
	      --                ^^                         <- GenericFunction
	"""

	def __init__(
		self,
		identifier: str,
		subprogramReference: SubprogramReferenceSymbol,
		isPure: bool = True,
		genericAssociationItems: Nullable[Iterable[GenericAssociationItem]] = None,
		genericItems: Nullable[Iterable] = None,
		parameterItems: Nullable[Iterable] = None,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None,
		genericGroups: Nullable[Iterable] = None,
		parameterGroups: Nullable[Iterable] = None
	) -> None:
		# NOTE: deliberately calls Subprogram.__init__ directly, not super().__init__() (which would
		# resolve to Function.__init__ and require a returnType that can never be known here - see
		# the class docstring above).
		"""
		Initializes a function instantiation.

		:param identifier:              The identifier of a model entity.
		:param subprogramReference:     Reference to the instantiated generic subprogram.
		:param isPure:                  Optional, ``True`` if the subprogram was declared pure. Default: ``True``.
		:param genericAssociationItems: Optional, list of all generic associations in the generic map aspect.
		                                Default: ``None``, no generic associations.
		:param genericItems:            Optional, list of all generics, in declaration order.
		                                Default: ``None``, no generics.
		:param parameterItems:          Optional, list of all parameters, in declaration order.
		                                Default: ``None``, no parameters.
		:param documentation:           Optional, the documentation comment associated with this declaration.
		                                Default: ``None``, no documentation.
		:param parent:                  Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param genericGroups:           Optional, list of generic groups partitioning the generics, in declaration
		                                order. Default: ``None``, one unnamed generic group.
		:param parameterGroups:         Optional, list of parameter groups partitioning the parameters, in declaration
		                                order. Default: ``None``, one unnamed parameter group.
		"""
		Subprogram.__init__(self, identifier, isPure, documentation, parent)
		SubprogramWithoutBodyMixin.__init__(self, genericItems, parameterItems, genericGroups, parameterGroups)
		SubprogramInstantiationMixin.__init__(self, subprogramReference, genericAssociationItems)

		self._returnType = None

	def Copy(self) -> Self:
		"""
		Create a copy of this function instantiation.

		The copy has no parent. Its generic function and its generic associations are copies of this instantiation's.

		:returns: The new function instantiation.
		"""
		return self._ModelClass()(
			self._identifier,
			self._subprogramReference.Copy(),
			self._isPure,
			[association.Copy() for association in self._genericAssociationItems],
			documentation=self._documentation
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this function instantiation, its generic function and its generic map aspect with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitFunctionInstantiation(self)
		self._subprogramReference.Visit(visitor)
		self._VisitGenericMapAspect(visitor)
		visitor.VisitTerminator(self)
		visitor.DepartFunctionInstantiation(self)

	@readonly
	def ReturnType(self) -> Nullable[SubtypeSymbol]:
		"""
		Read-only property to access the return type (:attr:`_returnType`).

		:returns: The return type, or ``None`` if not set.
		"""
		return self._returnType


@export
# TODO: maybe a PackageBase class is needed to share members.
class PackageInstantiation(Package, GenericInstantiationMixin, GenericMapAspectMixin):
	"""
	Represents the instantiation of a generic package.

	.. admonition:: Example

	   .. code-block:: VHDL

	      package p is new gp generic map (N => 1);
	      --      ^                                   <- Identifier
	      --               ^^                         <- PackageReference
	"""
	_packageReference:   PackageReferenceSymbol                #: Reference to the instantiated generic package.
	_actuals:            dict[str, ModelEntity]                #: Actuals of generics, by normalized formal identifier.
	_copies:             dict[ModelEntity, ModelEntity]        #: Copies of generic package declarations, by original.
	_implicitOperations: dict[str, list[PredefinedOperation]]  #: Implicit operations of the types, by designator.

	def __init__(
		self,
		identifier:              str,
		genericPackage:          PackageReferenceSymbol,
		contextItems:            Nullable[Iterable[ContextUnion]] =           None,
		genericAssociationItems: Nullable[Iterable[GenericAssociationItem]] = None,
		documentation:           Nullable[str] =                              None,
		parent:                  Nullable[ModelEntity] =                      None
	) -> None:
		"""
		Initializes a package instantiation.

		:param identifier:              The identifier of a model entity.
		:param genericPackage:          Reference to the instantiated generic package.
		:param contextItems:            Optional, list of all context items (library, use and context clauses).
		                                Default: ``None``, no context items.
		:param genericAssociationItems: Optional, list of all generic associations in the generic map aspect.
		                                Default: ``None``, no generic associations.
		:param documentation:           Optional, the documentation comment associated with this declaration.
		                                Default: ``None``, no documentation.
		:param parent:                  Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifier, contextItems, documentation=documentation, parent=parent)
		GenericEntityInstantiationMixin.__init__(self)
		GenericMapAspectMixin.__init__(self, genericAssociationItems)

		self._packageReference =        genericPackage
		self._packageReference.Parent = self
		self._actuals =                 {}
		self._copies =                  {}
		self._implicitOperations =      {}

	def Copy(self) -> Self:
		"""
		Create a copy of this package instantiation.

		The copy has no parent, no actuals and no copies: it isn't instantiated. Its package reference, context items and
		generic associations are copies of this package instantiation's package reference, context items and generic
		associations.

		:returns: The new package instantiation.
		"""
		return self._ModelClass()(
			self._identifier,
			self._packageReference.Copy(),
			[item.Copy() for item in self._contextItems],
			[item.Copy() for item in self._genericAssociationItems],
			self._documentation
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this package instantiation, its context clause, its generic package and its generic map aspect with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		self._VisitContextClause(visitor)
		visitor.VisitPackageInstantiation(self)
		self._packageReference.Visit(visitor)
		self._VisitGenericMapAspect(visitor)
		visitor.VisitTerminator(self)
		visitor.DepartPackageInstantiation(self)

	@readonly
	def PackageReference(self) -> PackageReferenceSymbol:
		"""
		Read-only property to access the package reference (:attr:`_packageReference`).

		:returns: The package reference.
		"""
		return self._packageReference

	@readonly
	def Actuals(self) -> dict[str, ModelEntity]:
		"""
		Read-only property to access the actuals of the generics of the uninstantiated package (:attr:`_actuals`).

		The analysis associates them (:meth:`ResolveReferences`): a generic constant has the associated expression or its
		default expression, a generic type the type or subtype its actual denotes, a generic package the package
		instantiation its actual denotes. A generic without actual has no entry.

		:returns: Dictionary of actuals, indexed by the normalized identifier of the formal generic.
		"""
		return self._actuals

	@readonly
	def Copies(self) -> dict[ModelEntity, ModelEntity]:
		"""
		Read-only property to access the copies of declarations of the uninstantiated package and its package body
		(:attr:`_copies`).

		The analysis copies the generics and the declared items of the uninstantiated package and its package body
		depending on a generic (:meth:`Instantiate`); the other declared items are shared. A copy's parent is this
		package instantiation, its original is the copied declaration (:attr:`~pyVHDLModel.Base.CopyMixin.Original`). The
		declared items of a copied declarative part, e.g. of a subprogram body or a local package, are copies too: their
		parent is the copied declarative part.

		:returns: Dictionary of copies, indexed by the copied declaration.
		"""
		return self._copies

	def IterateDeclarations(self) -> Generator[ModelEntity, None, None]:
		"""
		Iterate the declarations of this package instantiation a use clause can make potentially visible.

		These are the copies of the generics of the uninstantiated package, then the declarations of the uninstantiated
		package (:meth:`Package.IterateDeclarations <pyVHDLModel.DesignUnit.Package.IterateDeclarations>`), each
		replaced by its copy, if it's copied (:attr:`Copies`). So ``use work.p.all;`` makes the generic type ``T`` of
		``p`` visible, which denotes the actual (IEEE Std 1076-2008, 4.9).

		:returns:                                   A generator to iterate the declarations, in declaration order.
		:raises PackageInstantiationNotLinkedError: If this package instantiation isn't linked to its generic package. |br|
		                                            Call :meth:`~pyVHDLModel.Design.LinkPackageInstances` before linking use
		                                            clauses.
		"""
		if (genericPackage := self._packageReference._reference) is None:
			ex = PackageInstantiationNotLinkedError(
				f"Package instantiation '{self._identifier}' isn't linked to its generic package "
				f"'{self._packageReference._name}'.",
				instantiationName=self._identifier,
				genericPackageName=str(self._packageReference._name)
			)
			ex.add_note("Call 'LinkPackageInstances()' before linking use clauses.")
			raise ex

		copies = self._copies
		for genericItem in genericPackage._genericItems:
			if (copy := copies.get(genericItem)) is not None:
				yield copy

		for declaration in genericPackage.IterateDeclarations():
			yield copies.get(declaration, declaration)

	def FindMemberDeclarations(self, normalizedIdentifier: str) -> tuple[ModelEntity, ...]:
		"""
		Return the declarations of this package instantiation an expanded name ``p.item`` denotes.

		These are the declarations of :meth:`IterateDeclarations` of the identifier, e.g. the copy of a generic type, and
		the enumeration literals, physical units and implicit operations of the designator, which their types declare
		(:meth:`IndexImplicitOperations`).

		:param normalizedIdentifier:                The normalized (lower case) identifier or designator of the suffix
		                                            ``item``.
		:returns:                                   A tuple containing the declarations in declaration order, then the
		                                            enumeration literals and physical units, then the implicit operations;
		                                            empty, if there is none.
		:raises PackageInstantiationNotLinkedError: If this package instantiation isn't linked to its generic package.
		"""
		declarations =         []
		implicitDeclarations = []
		for declaration in self.IterateDeclarations():
			if normalizedIdentifier in declaration.NormalizedIdentifiers:
				declarations.append(declaration)

			for implicitDeclaration in declaration.IterateImplicitDeclarations():
				if implicitDeclaration.NormalizedDesignator == normalizedIdentifier:
					implicitDeclarations.append(implicitDeclaration)

		return (*declarations, *implicitDeclarations, *self._implicitOperations.get(normalizedIdentifier, ()))

	def IndexImplicitOperations(self) -> None:
		"""
		Index the implicit operations of the full types declared in this package instantiation by their designator, so
		:meth:`FindMemberDeclarations` finds them.

		The full types are those of :meth:`IterateDeclarations`. An implicit operation is hidden by an explicitly declared
		homograph (IEEE Std 1076-2008, 12.3) like in a package
		(:meth:`~pyVHDLModel.Namespace.Namespace.AddImplicitOperations`): it isn't indexed, and it's added to the hidden
		operations of this package instantiation's namespace, so no use clause imports it.

		The analysis calls it, after the implicit operations of all types are created and their type marks are resolved
		(:meth:`~pyVHDLModel.Design.IndexImplicitOperations`).
		"""
		self._implicitOperations.clear()
		if self._packageReference._reference is None:
			return

		homographs: dict[str, list[ModelEntity]] = {}
		fullTypes =  []
		for declaration in self.IterateDeclarations():
			for normalizedIdentifier in declaration.NormalizedIdentifiers:
				homographs.setdefault(normalizedIdentifier, []).append(declaration)

			if isinstance(declaration, FullType):
				fullTypes.append(declaration)

		for fullType in fullTypes:
			for operation in fullType.IterateImplicitOperations():
				normalizedDesignator = operation.NormalizedDesignator
				for declaration in homographs.get(normalizedDesignator, ()):
					if not declaration.IsOverloadable or (
						isinstance(declaration, Subprogram) and declaration.Signature.HasSameTypeProfile(operation.Signature)
					):
						self._namespace._hiddenOperations.add(operation)
						break
				else:
					self._implicitOperations.setdefault(normalizedDesignator, []).append(operation)

	def Instantiate(self) -> None:
		"""
		Copy the generics and the declarations depending on a generic of the generic package and its package body into
		this package instantiation (IEEE Std 1076-2008, 4.9).

		The analysis calls it, when it links the package instantiation to its generic package
		(:meth:`~pyVHDLModel.Library.LinkPackageInstances`), after it linked the package bodies and before it links the
		use clauses. The references of the copies are set, when the generic map aspect is resolved
		(:meth:`ResolveCopies`). An example is in :ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericCopies`.

		.. rubric:: Algorithm

		1. Clear the copies (:attr:`Copies`). Link the package body of the generic package as the package body of this
		   package instantiation (:attr:`~pyVHDLModel.DesignUnit.Package.PackageBody`).
		2. Copy each generic of the generic package: a package instantiation owns copies of its generics.
		3. Copy each declared item of the generic package and its package body depending on a generic
		   (:meth:`Package.FindDependentDeclarations <pyVHDLModel.DesignUnit.Package.FindDependentDeclarations>`) by its
		   ``Copy()``; the other declared items are shared. A declarative part is copied with its declared items, e.g. a
		   subprogram body with its declared items and statements, a local package with its generics and declared items.
		4. A copy's parent is this package instantiation, its original the copied declaration
		   (:attr:`~pyVHDLModel.Base.CopyMixin.Original`). The declared items of a copied declarative part are copies of
		   the original's declared items, at every nesting level: their originals are set and they are added to the copies
		   too.
		5. The components of this package instantiation (:attr:`~pyVHDLModel.DesignUnit.Package.Components`) are the
		   components of the generic package, each replaced by its copy, if it's copied.

		:raises PackageInstantiationNotLinkedError: If this package instantiation isn't linked to its generic package.
		"""
		def addNestedCopies(original: DeclarativePartMixin, copy: DeclarativePartMixin) -> None:
			"""
			Nested function for recursion: add the copies of the declared items of a copied declarative part.

			:param original: The copied declaration.
			:param copy:     Its copy.
			"""
			for originalItem, copiedItem in zip(original._declaredItems, copy._declaredItems):
				copiedItem._original = originalItem
				copies[originalItem] = copiedItem
				if isinstance(originalItem, DeclarativePartMixin):
					addNestedCopies(originalItem, copiedItem)

		genericPackage: Package = self._packageReference.Package
		if genericPackage is None:
			raise PackageInstantiationNotLinkedError(
				f"Package instantiation '{self._identifier}' isn't linked to its generic package "
				f"'{self._packageReference._name}'.",
				instantiationName=self._identifier,
				genericPackageName=str(self._packageReference._name)
			)

		self._packageBody = genericPackage._packageBody
		copies =            self._copies
		copies.clear()
		self._implicitOperations.clear()
		for item in (*genericPackage._genericItems, *genericPackage.FindDependentDeclarations()):
			copy =           item.Copy()
			copy._parent =   self
			copy._original = item
			copies[item] =   copy
			if isinstance(item, DeclarativePartMixin):
				addNestedCopies(item, copy)

		for componentName, component in genericPackage._components.items():
			self._components[componentName] = copies.get(component, component)

	def ResolveReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Resolve the generic map aspect: associate each generic of the uninstantiated package with its actual.

		The associations follow IEEE Std 1076-2008, 6.5.7.2, the defaults 6.5.6.2. A package instantiation, which isn't
		linked to its generic package (:meth:`~pyVHDLModel.Library.LinkPackageInstances`), has no actuals.

		.. rubric:: Algorithm

		1. Clear the actuals (:attr:`Actuals`).
		2. Associate the generic associations with the generics of the uninstantiated package: a positional association
		   with the generic at its position (each identifier of a generic constant is a position), a named association with
		   the generic its formal names.
		3. Iterate the generics in declaration order and record the actual of each:

		   * Generic constant: the associated expression; if the generic isn't associated or the actual is ``open``, its
		     default expression.
		   * Generic type: the type or subtype the associated subtype indication denotes. It's resolved as a type mark at
		     the association (:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveTypeMark`): the actual's symbol
		     references the type.
		   * Generic package: the package instantiation the associated name denotes (``lib.pkg`` or a visible package), an
		     instance of the uninstantiated package of the generic package. The actual's symbol references it.
		   * Generic subprogram: not resolved yet, reported as :exc:`~pyVHDLModel.Exception.NotImplementedWarning`.

		4. Resolve the references of the copies (:meth:`ResolveCopies`).

		The analysis calls it, when it resolves the type marks of the design unit
		(:meth:`~pyVHDLModel.Design.ResolveTypeMarks`). An example is in
		:ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericMaps`.

		:param designUnit:                     The design unit containing this package instantiation.
		:param region:                         The declarative region declaring this package instantiation.
		:raises UnhandledCriticalWarningError: If a formal isn't a generic of the uninstantiated package, is associated
		                                       twice, there are more positional associations than generics, an actual
		                                       doesn't fit the kind of its generic, or a generic without default has no
		                                       actual, and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.GenericMapWarning`.
		:raises UnhandledCriticalWarningError: If the actual of a generic type can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the actual of a generic package isn't a visible package, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		"""
		self._actuals.clear()
		if (genericPackage := self._packageReference._reference) is None:
			return

		formals =     {}
		identifiers = {}
		for genericItem in genericPackage._genericItems:
			for identifier, normalizedIdentifier in zip(genericItem.Identifiers, genericItem.NormalizedIdentifiers):
				formals[normalizedIdentifier] =     genericItem
				identifiers[normalizedIdentifier] = identifier

		positions =           tuple(formals)
		associations =        {}
		partiallyAssociated = set()
		for position, association in enumerate(self._genericAssociationItems):
			if (formal := association._formal) is None:
				if position >= len(positions):
					WarningCollector.Raise(GenericMapWarning(
						f"Package instantiation '{self._identifier}' has more positional associations than package "
						f"'{genericPackage._identifier}' has generics.",
						instantiation=self,
						association=association
					))
					continue

				normalizedIdentifier = positions[position]
			else:
				name = formal._name if isinstance(formal, Symbol) else formal
				if not isinstance(name, SimpleName):
					WarningCollector.Raise(NotImplementedWarning(
						f"Formal '{name!s}' of package instantiation '{self._identifier}' names a member of a generic: member "
						"associations aren't resolved yet.",
						item=association
					))
					while name._prefix is not None:
						name = name._prefix

					partiallyAssociated.add(name._normalizedIdentifier)
					continue

				normalizedIdentifier = name._normalizedIdentifier
				if normalizedIdentifier not in formals:
					WarningCollector.Raise(GenericMapWarning(
						f"Package '{genericPackage._identifier}' has no generic '{name._identifier}' for package instantiation "
						f"'{self._identifier}'.",
						instantiation=self,
						association=association
					))
					continue

			if normalizedIdentifier in associations:
				WarningCollector.Raise(GenericMapWarning(
					f"Generic '{identifiers[normalizedIdentifier]}' of package instantiation '{self._identifier}' is "
					"associated twice.",
					instantiation=self,
					formal=formals[normalizedIdentifier],
					association=association
				))
				continue

			associations[normalizedIdentifier] = association

		for genericItem in genericPackage._genericItems:
			if isinstance(genericItem, GenericConstantInterfaceItem):
				for identifier, normalizedIdentifier in zip(genericItem._identifiers, genericItem._normalizedIdentifiers):
					association = associations.get(normalizedIdentifier)
					if normalizedIdentifier in partiallyAssociated:
						continue
					elif association is not None and not isinstance(association._actual, OpenName):
						self._actuals[normalizedIdentifier] = association._actual
					elif genericItem._defaultExpression is not None:
						self._actuals[normalizedIdentifier] = genericItem._defaultExpression
					else:
						WarningCollector.Raise(GenericMapWarning(
							f"Generic constant '{identifier}' of package instantiation '{self._identifier}' has no actual and no "
							"default value.",
							instantiation=self,
							formal=genericItem
						))

				continue
			elif isinstance(genericItem, GenericSubprogramInterfaceItemMixin):
				WarningCollector.Raise(NotImplementedWarning(
					f"Actual of generic subprogram '{genericItem._identifier}' of package instantiation '{self._identifier}' "
					"isn't resolved yet.",
					item=genericItem
				))
				continue

			normalizedIdentifier = genericItem._normalizedIdentifier
			association =          associations.get(normalizedIdentifier)
			if normalizedIdentifier in partiallyAssociated:
				continue
			elif association is None or isinstance(association._actual, OpenName):
				WarningCollector.Raise(GenericMapWarning(
					f"Generic '{genericItem._identifier}' of package instantiation '{self._identifier}' has no actual.",
					instantiation=self,
					formal=genericItem,
					association=association
				))
				continue
			elif not isinstance(actual := association._actual, Symbol) or actual._name is None:
				WarningCollector.Raise(GenericMapWarning(
					f"Actual '{actual!s}' of generic '{genericItem._identifier}' of package instantiation '{self._identifier}' "
					"isn't a name.",
					instantiation=self,
					formal=genericItem,
					association=association
				))
				continue

			if isinstance(genericItem, GenericTypeInterfaceItem):
				self.ResolveTypeMark(association, actual)
				if actual._reference is not None:
					self._actuals[normalizedIdentifier] = actual._reference

			elif isinstance(genericItem, GenericPackageInterfaceItem):
				name =    actual._name
				package = None
				if (prefix := name._prefix) is None:
					for declaration in self._namespace.Lookup(name._normalizedIdentifier, association)._declarations:
						if isinstance(declaration, Package):
							package = declaration
							break
				elif prefix._prefix is None:
					libraryIdentifier = prefix._normalizedIdentifier
					if libraryIdentifier == "work":
						library = self._parent
					elif self.IsLibraryVisible(libraryIdentifier):
						library = self._parent._parent._libraries.get(libraryIdentifier)
					else:
						library = None

					if library is not None:
						package = library._packages.get(name._normalizedIdentifier)

				if genericItem._packageReference is None:
					uninstantiatedPackage = None
				else:
					uninstantiatedPackage = genericItem._packageReference._reference

				if package is None:
					WarningCollector.Raise(UnresolvedNameWarning(
						f"Actual '{name!s}' of generic package '{genericItem._identifier}' of package instantiation "
						f"'{self._identifier}' isn't a visible package.",
						symbol=actual,
						place=association,
						namespaces=(self._namespace, )
					))
				elif not isinstance(package, PackageInstantiation):
					WarningCollector.Raise(GenericMapWarning(
						f"Actual '{name!s}' of generic package '{genericItem._identifier}' of package instantiation "
						f"'{self._identifier}' isn't a package instantiation.",
						instantiation=self,
						formal=genericItem,
						association=association
					))
				elif uninstantiatedPackage is not None and package._packageReference._reference is not uninstantiatedPackage:
					WarningCollector.Raise(GenericMapWarning(
						f"Actual '{name!s}' of generic package '{genericItem._identifier}' of package instantiation "
						f"'{self._identifier}' isn't an instance of package '{uninstantiatedPackage._identifier}'.",
						instantiation=self,
						formal=genericItem,
						association=association
					))
				else:
					actual._reference =                   package
					self._actuals[normalizedIdentifier] = package

		self.ResolveCopies()

	def ResetReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Reset the references :meth:`ResolveReferences` derived: the actuals, the references of the actuals' symbols and the
		kinds of their attribute names (:meth:`Name.ResetKinds <pyVHDLModel.Name.Name.ResetKinds>`).

		:param designUnit: The design unit containing this package instantiation.
		:param region:     The declarative region declaring this package instantiation.
		"""
		super().ResetReferences(designUnit, region)

		self._actuals.clear()
		for association in self._genericAssociationItems:
			if isinstance(actual := association._actual, Symbol):
				actual._reference = None
				if actual._name is not None:
					actual._name.ResetKinds()

	def MapToInstance(self, entity: ModelEntity) -> ModelEntity:
		"""
		Return the model entity a referenced entity denotes in this package instantiation.

		The referenced entity is referenced by a declaration of the uninstantiated package, e.g. by a type mark. A name in
		the generic-mapped package means what it means in the uninstantiated package (IEEE Std 1076-2008, 4.9),
		except:

		* The uninstantiated package denotes this package instantiation.
		* A generic of the uninstantiated package denotes its actual (:attr:`Actuals`, 6.5.6.2), e.g. a generic type the
		  actual type. A generic without actual, e.g. before the analysis, denotes itself.
		* A declaration of the uninstantiated package or of its package body, which this package instantiation copied,
		  denotes its copy (:attr:`Copies`), and so does a declared item of a copied subprogram, e.g. a type declared in a
		  subprogram body.
		* A generic or a declaration of the uninstantiated package of a generic package denotes, what it denotes in the
		  actual package instantiation, e.g. a generic of ``fixed_generic_pkg`` in ``float_pkg`` denotes its actual in
		  ``fixed_pkg``.
		* A copy of this package instantiation denotes, what its original denotes, e.g. the copy of a generic type the
		  actual type.
		* A converse of a mode view (:class:`~pyVHDLModel.Interface.ConverseModeView`) denotes a new converse of what its
		  parent mode view denotes, e.g. a converse of the copy of its mode view declaration: the same depth below it.

		Any other entity denotes itself, e.g. a shared declaration of the uninstantiated package. Examples are in
		:ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericMaps` and
		:ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericCopies`.

		:param entity:                              The referenced entity, e.g. the reference of a type mark
		                                            (:attr:`Symbol.Reference <pyVHDLModel.Symbol.Symbol.Reference>`). A
		                                            generic constant of several identifiers is given by one of its single
		                                            declarations
		                                            (:class:`~pyVHDLModel.Interface.SingleGenericConstantDeclaration`).
		:returns:                                   The entity, which the referenced entity denotes in this package
		                                            instantiation.
		:raises ValueError:                         If parameter 'entity' is None.
		:raises TypeError:                          If parameter 'entity' is not of type
		                                            :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises ValueError:                         If parameter 'entity' is a generic constant of several identifiers.
		:raises PackageInstantiationNotLinkedError: If this package instantiation isn't linked to its generic package. |br|
		                                            Call :meth:`~pyVHDLModel.Design.Analyze` before.
		"""
		if entity is None:
			raise ValueError("Parameter 'entity' is None.")
		elif not isinstance(entity, ModelEntity):
			ex = TypeError("Parameter 'entity' is not of type 'ModelEntity'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(entity)}'.")
			raise ex
		elif isinstance(entity, GenericConstantInterfaceItem) and len(entity._identifiers) > 1:
			ex = ValueError("Parameter 'entity' is a generic constant of several identifiers.")
			ex.add_note(f"Got identifiers '{', '.join(entity._identifiers)}'.")
			ex.add_note("Use one of its single declarations.")
			raise ex

		if (genericPackage := self._packageReference._reference) is None:
			ex = PackageInstantiationNotLinkedError(
				f"Package instantiation '{self._identifier}' isn't linked to its generic package "
				f"'{self._packageReference._name}'.",
				instantiationName=self._identifier,
				genericPackageName=str(self._packageReference._name)
			)
			ex.add_note("Call 'Analyze()' before.")
			raise ex

		if entity is genericPackage:
			return self
		elif isinstance(entity, ConverseModeView):
			return self.MapToInstance(entity._parent).Converse()
		elif isinstance(entity, SingleGenericConstantDeclaration):
			owner =                entity._parent._parent
			normalizedIdentifier = entity._normalizedIdentifier
		elif isinstance(entity, GenericInterfaceItemMixin):
			owner =                entity._parent
			normalizedIdentifier = entity.NormalizedIdentifiers[0]
		else:
			owner =                entity._parent
			normalizedIdentifier = None

		if owner is self:
			if normalizedIdentifier is not None:
				return self._actuals.get(normalizedIdentifier, entity)

			return entity
		elif owner is genericPackage:
			if normalizedIdentifier is None:
				return self._copies.get(entity, entity)

			return self._actuals.get(normalizedIdentifier, entity)
		elif (copy := self._copies.get(entity)) is not None:
			return copy

		for genericItem in genericPackage._genericItems:
			if (
				isinstance(genericItem, GenericPackageInterfaceItem)
				and isinstance(instance := self._actuals.get(genericItem._normalizedIdentifier), PackageInstantiation)
				and instance._packageReference._reference is owner
			):
				return instance.MapToInstance(entity)

		return entity

	def ResolveCopies(self) -> None:
		"""
		Resolve the references of the copies (:attr:`Copies`): a reference of a copy is what the reference of its original
		denotes in this package instantiation (:meth:`MapToInstance`).

		So a type mark naming a generic type references its actual, a type mark naming a copied declaration the copy, and
		a type mark naming a shared declaration the shared declaration
		(:meth:`ModelEntity.MapReferences <pyVHDLModel.Base.ModelEntity.MapReferences>`). The analysis calls it, when it
		resolves the generic map aspect (:meth:`ResolveReferences`), after the type marks of the uninstantiated package are
		resolved, and again, after the names of the aliases with a signature are resolved
		(:meth:`~pyVHDLModel.Design.ResolveAliasSignatures`). Resolving them again yields the same references.
		"""
		for original, copy in self._copies.items():
			copy.MapReferences(original, self)
