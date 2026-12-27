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

Interface items are used in generic, port and parameter declarations.
"""
from __future__              import annotations

from enum                    import Enum, unique
from typing                  import TYPE_CHECKING, Any, ClassVar, Generator, Iterable, Optional as Nullable, Iterator, \
                                    Self

from pyTooling.Common        import getFullyQualifiedName, getTypeName
from pyTooling.Decorators    import export, readonly
from pyTooling.MetaClasses   import ExtendedType, abstractclass, abstractmethod, expects
from pyTooling.Warning       import WarningCollector

from pyVHDLModel.Symbol      import Symbol, SubtypeSymbol, ModeViewSymbol, PackageReferenceSymbol, \
                                    SubprogramReferenceSymbol, SubprogramBoxSymbol, InterfaceSubprogramDefaultSymbols
from pyVHDLModel.Base        import ModelEntity, DocumentedEntityMixin, NamedEntityMixin, OptionallyNamedEntityMixin, \
                                    MultipleNamedEntityMixin, CopyMixin, ExpressionUnion, Mode, ReservedWord
from pyVHDLModel.Exception   import NotAChildError
from pyVHDLModel.Warning     import UnresolvedTypeMarkWarning
from pyVHDLModel.Object      import Constant, Signal, Variable, File
from pyVHDLModel.Subprogram  import Procedure, Function, SubprogramWithoutBodyMixin
from pyVHDLModel.Type        import Type
from pyVHDLModel.Association import GenericAssociationItem, GenericMapAspectMixin

if TYPE_CHECKING:
	from pyVHDLModel.DesignUnit    import DesignUnit
	from pyVHDLModel.Instantiation import PackageInstantiation
	from pyVHDLModel.Name          import Name
	from pyVHDLModel.Regions       import DeclarativeRegionMixin
	from pyVHDLModel.Visitor       import Visitor


@export
@abstractclass
class ModeViewElement(ModelEntity, MultipleNamedEntityMixin, DocumentedEntityMixin):
	"""
	Base-class for one element definition inside a mode view declaration (VHDL-2019).

	An element may name several fields sharing the same specification (e.g. ``a, b : out;``), hence
	:class:`~pyVHDLModel.Base.MultipleNamedEntityMixin` is inherited.

	.. seealso::

	   * :class:`Simple mode view element <pyVHDLModel.Interface.SimpleModeViewElement>`
	   * :class:`Composite mode view element <pyVHDLModel.Interface.CompositeModeViewElement>`
	"""

	def __init__(
		self,
		identifiers: Iterable[str],
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a mode view element.

		:param identifiers:   A list of identifiers.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(parent)
		MultipleNamedEntityMixin.__init__(self, identifiers)
		DocumentedEntityMixin.__init__(self, documentation)

	def _SplitInParent(self) -> tuple[Self, ...]:
		"""
		Split this mode view element by the mutator of its parent (``SplitElement()``).

		:returns: A tuple containing the mode view elements, one per identifier in list order, starting with this mode view
		          element.
		"""
		return self._parent.SplitElement(self)

	@abstractmethod
	def _CreateConverse(self) -> Self:
		"""
		Create the element of the converse mode view, which corresponds to this element.

		The converse element has no parent.

		:returns: The new converse element.
		"""

	def __str__(self) -> str:
		"""
		Formats the mode view element as its identifiers.

		**Format:** ``a, b``

		:returns: The element's identifiers, comma-separated.
		"""
		return ", ".join(self._identifiers)


@export
class SimpleModeViewElement(ModeViewElement):
	"""
	A mode view element with a plain (simple) mode.

	.. admonition:: Example

	   .. code-block:: VHDL

	      view MyView of RecordType is
	        a, b : out;
	        --     ^^^
	      end view;
	"""

	_mode: Mode  #: The element's mode.

	def __init__(
		self,
		identifiers: Iterable[str],
		mode: Mode,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a simple mode view element.

		:param identifiers:   A list of identifiers.
		:param mode:          The element's mode.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError:   If parameter 'mode' is ``None``.
		:raises TypeError:    If parameter 'mode' is not of type :class:`~pyVHDLModel.Base.Mode`.
		:raises ValueError:   If parameter 'mode' is ``Mode.Default`` or ``Mode.Linkage``. |br|
		                      Allowed modes: In, Out, InOut, Buffer (IEEE Std 1076-2019, 6.5.2).
		"""
		super().__init__(identifiers, documentation, parent)

		if mode is None:
			raise ValueError("Parameter 'mode' is None.")
		elif not isinstance(mode, Mode):
			ex = TypeError("Parameter 'mode' is not of type 'Mode'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(mode)}'.")
			raise ex
		elif mode is Mode.Default or mode is Mode.Linkage:
			ex = ValueError("Parameter 'mode' is no mode of a mode view element.")
			ex.add_note(f"Got value '{mode.name}'.")
			ex.add_note("Allowed modes: In, Out, InOut, Buffer (IEEE Std 1076-2019, 6.5.2).")
			raise ex

		self._mode = mode

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this simple mode view element with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitSimpleModeViewElement(self)
		visitor.VisitTerminator(self)
		visitor.DepartSimpleModeViewElement(self)

	@readonly
	def Mode(self) -> Mode:
		"""
		Read-only property to access the mode (:attr:`_mode`).

		:returns: The mode.
		"""
		return self._mode

	def Copy(self) -> Self:
		"""
		Create a copy of this simple mode view element.

		The copy has no parent.

		:returns: The new simple mode view element.
		"""
		return self._ModelClass()(self._identifiers, self._mode, self._documentation)

	def _CreateConverse(self) -> Self:
		"""
		Create the element of the converse mode view, which corresponds to this element: it has the converse mode.

		The converse element has no parent.

		:returns: The new simple mode view element with the converse mode (:attr:`Mode.Converse
		          <pyVHDLModel.Base.Mode.Converse>`).
		"""
		return self._ModelClass()(self._identifiers, self._mode.Converse, self._documentation)


@export
@abstractclass
class CompositeModeViewElement(ModeViewElement):
	"""
	Base-class for a mode view element that refers to another (named) mode view for a record or an array element.

	.. seealso::

	   * :class:`Record mode view element <pyVHDLModel.Interface.RecordModeViewElement>`
	   * :class:`Array mode view element <pyVHDLModel.Interface.ArrayModeViewElement>`
	"""

	_modeViewName: ModeViewSymbol  #: Reference to the mode view applied to this element.

	def __init__(
		self,
		identifiers: Iterable[str],
		modeViewName: ModeViewSymbol,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a composite mode view element.

		:param identifiers:   A list of identifiers.
		:param modeViewName:  Reference to the mode view applied to this element.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifiers, documentation, parent)

		self._modeViewName = modeViewName
		modeViewName.Parent = self

	@readonly
	def ModeViewName(self) -> ModeViewSymbol:
		"""
		Read-only property to access the mode view name (:attr:`_modeViewName`).

		:returns: The mode view name.
		"""
		return self._modeViewName

	def Copy(self) -> Self:
		"""
		Create a copy of this composite mode view element.

		The copy has no parent. Its mode view name is a copy of this element's mode view name.

		:returns: The new composite mode view element.
		"""
		return self._ModelClass()(self._identifiers, self._modeViewName.Copy(), self._documentation)

	def _CreateConverse(self) -> Self:
		"""
		Create the element of the converse mode view, which corresponds to this element: it references a new converse of
		this element's mode view (:meth:`ModeViewMixin.Converse`), if resolved.

		The converse element has no parent. Its mode view name is a copy of this element's mode view name.

		:returns: The new composite mode view element.
		"""
		symbol = self._modeViewName.Copy()
		if (reference := symbol._reference) is not None:
			symbol._reference = reference.Converse()

		return self._ModelClass()(self._identifiers, symbol, self._documentation)


@export
class RecordModeViewElement(CompositeModeViewElement):
	"""
	A mode view element with an element record mode view indication: the mode view applies to a record element (IEEE Std
	1076-2019, 6.5.2).

	.. admonition:: Example

	   .. code-block:: VHDL

	      view OuterView of OuterRecord is
	        b : view InnerView;
	      --         ^^^^^^^^^     <- ModeViewName
	      end view;
	"""

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this record mode view element and its mode view name with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitRecordModeViewElement(self)
		self._modeViewName.Visit(visitor)
		visitor.VisitTerminator(self)
		visitor.DepartRecordModeViewElement(self)


@export
class ArrayModeViewElement(CompositeModeViewElement):
	"""
	A mode view element with an element array mode view indication: the mode view applies to each element of an array
	element (IEEE Std 1076-2019, 6.5.2).

	.. admonition:: Example

	   .. code-block:: VHDL

	      view OuterView of OuterRecord is
	        c : view (InnerView);
	      --          ^^^^^^^^^     <- ModeViewName
	      end view;
	"""

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this array mode view element and its mode view name, enclosed in parentheses, with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitArrayModeViewElement(self)
		visitor.VisitLeftParenthesis(self)
		self._modeViewName.Visit(visitor)
		visitor.VisitRightParenthesis(self)
		visitor.VisitTerminator(self)
		visitor.DepartArrayModeViewElement(self)


@export
class ModeViewMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin-class for the common interface of mode views (VHDL-2019): a mode view declaration and the converse of a mode
	view.

	A mode view has elements (:data:`Elements`) and applies to a subtype (:data:`Subtype`). A converse of a mode view
	(``V'converse``, :meth:`Converse`) is below the mode view declaration behind it (:data:`Declaration`), at the depth of
	the applications of ``'converse`` (:data:`Depth`). Mode views are equal, if they have the same mode view declaration
	and the same direction, the parity of the depth: ``V'converse'converse`` equals ``V``. The mixin keeps these fields
	itself, so it expects nothing from its host.

	.. seealso::

	   * :class:`Mode view declaration <pyVHDLModel.Interface.ModeViewDeclaration>`
	   * :class:`Converse of a mode view <pyVHDLModel.Interface.ConverseModeView>`
	   * :class:`Reference to a mode view <pyVHDLModel.Symbol.ModeViewSymbol>`
	"""

	_declaration: ModeViewDeclaration    #: The mode view declaration behind this mode view.
	_depth:       int                    #: Number of applications of ``'converse`` below the mode view declaration.
	_elements:    list[ModeViewElement]  #: List of all mode view elements, in declaration order.

	def __init__(
		self,
		declaration: ModeViewDeclaration,
		depth:       int,
		elements:    Nullable[Iterable[ModeViewElement]]
	) -> None:
		"""
		Initializes the elements of a mode view, the mode view declaration behind it and its depth below it.

		:param declaration: The mode view declaration behind this mode view; a mode view declaration passes itself.
		:param depth:       Number of applications of ``'converse`` below the mode view declaration, ``0`` for the mode
		                    view declaration.
		:param elements:    List of all mode view elements, in declaration order, or ``None`` for no elements.
		"""
		self._declaration = declaration
		self._depth =       depth

		self._elements = elementList = []
		if elements is not None:
			for element in elements:
				elementList.append(element)
				element.Parent = self

	@readonly
	def Declaration(self) -> ModeViewDeclaration:
		"""
		Read-only property to access the mode view declaration behind this mode view (:attr:`_declaration`).

		:returns: The mode view declaration.
		"""
		return self._declaration

	@readonly
	def Depth(self) -> int:
		"""
		Read-only property to access the number of applications of ``'converse`` below the mode view declaration
		(:attr:`_depth`).

		:returns: The depth below the mode view declaration, ``0`` for the mode view declaration.
		"""
		return self._depth

	@readonly
	def Subtype(self) -> SubtypeSymbol:
		"""
		Read-only property to access the subtype this mode view applies to: the subtype of the mode view declaration
		(:attr:`ModeViewDeclaration._subtype <pyVHDLModel.Interface.ModeViewDeclaration._subtype>`).

		:returns: The subtype.
		"""
		return self._declaration._subtype

	@readonly
	def Elements(self) -> list[ModeViewElement]:
		"""
		Read-only property to access the elements (:attr:`_elements`).

		:returns: List of elements.
		"""
		return self._elements

	def Converse(self) -> ConverseModeView:
		"""
		Create the converse of this mode view, which ``V'converse`` denotes (IEEE Std 1076-2019, 16.2.8).

		Every call creates a new converse mode view: its parent is this mode view, its depth (:data:`Depth`) is one more
		than this mode view's depth. It builds its elements from the elements of this mode view, when it is created.

		:returns: The new converse mode view.
		"""
		return ConverseModeView(parent=self)

	def __eq__(self, other: Any) -> bool:
		"""
		Compare two mode views, if they are equal: same mode view declaration and same direction.

		The direction is the parity of the depth (:data:`Depth`), e.g. ``V'converse'converse`` equals ``V`` and two
		converses of ``V`` are equal. The converse of ``buffer`` is ``in``, so an element of ``V'converse'converse`` has
		the mode ``out``, where the element of ``V`` has the mode ``buffer``.

		Another model entity, e.g. a signal in the same list of declared items, is never equal to a mode view, so
		``signal in package.DeclaredItems`` works.

		:param other:      Operand to compare against.
		:returns:          ``True``, if both mode views have the same mode view declaration and depths of the same parity;
		                   ``False`` for another model entity.
		:raises TypeError: If parameter ``other`` is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		"""
		if isinstance(other, ModeViewMixin):
			return self._declaration is other._declaration and self._depth % 2 == other._depth % 2
		elif isinstance(other, ModelEntity):
			return False

		ex = TypeError("Second operand is not supported by == operator.")
		ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
		ex.add_note("Supported types for second operand: ModelEntity")
		raise ex

	def __ne__(self, other: Any) -> bool:
		"""
		Compare two mode views, if they are unequal: different mode view declarations or different directions.

		The direction is the parity of the depth (:data:`Depth`), e.g. ``V'converse`` differs from ``V``.

		Another model entity is always unequal to a mode view.

		:param other:      Operand to compare against.
		:returns:          ``True``, if the mode views have different mode view declarations or depths of different parity,
		                   or for another model entity.
		:raises TypeError: If parameter ``other`` is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		"""
		if isinstance(other, ModeViewMixin):
			return self._declaration is not other._declaration or self._depth % 2 != other._depth % 2
		elif isinstance(other, ModelEntity):
			return True

		ex = TypeError("Second operand is not supported by != operator.")
		ex.add_note(f"Got type '{getFullyQualifiedName(other)}'.")
		ex.add_note("Supported types for second operand: ModelEntity")
		raise ex

	def __hash__(self) -> int:
		"""
		Return the hash of the mode view from the identity of its mode view declaration and its direction.

		The direction is the parity of the depth (:data:`Depth`), so equal mode views have the same hash.

		:returns: The hash value.
		"""
		return hash((id(self._declaration), self._depth % 2))


@export
class ModeViewDeclaration(ModelEntity, NamedEntityMixin, DocumentedEntityMixin, ModeViewMixin, CopyMixin):
	"""
	Represents a mode view declaration (VHDL-2019).

	.. admonition:: Example

	   .. code-block:: VHDL

	      view MyView of RecordType is
	        a : out;
	        b : in;
	      end view;

	.. seealso::

	   * :class:`Port declared with a mode view <pyVHDLModel.Interface.PortViewSignalInterfaceItem>`
	   * :class:`Parameter declared with a mode view <pyVHDLModel.Interface.ParameterViewSignalInterfaceItem>`
	   * :class:`Reference to a mode view <pyVHDLModel.Symbol.ModeViewSymbol>`
	"""

	_END_KEYWORDS:          ClassVar[tuple[ReservedWord, ...]] = (ReservedWord.View,)  #: Reserved words after ``end``.
	_END_KEYWORDS_OPTIONAL: ClassVar[bool] =                     False                 #: The reserved words after ``end`` are optional.

	_subtype: SubtypeSymbol  #: Reference to the subtype this mode view applies to.

	def __init__(
		self,
		identifier:    str,
		subtype:       SubtypeSymbol,
		elements:      Nullable[Iterable[ModeViewElement]] = None,
		documentation: Nullable[str] =                        None,
		parent:        Nullable[ModelEntity] =                None
	) -> None:
		"""
		Initializes a mode view declaration (VHDL-2019).

		:param identifier:    The identifier of a model entity.
		:param subtype:       Reference to the subtype this mode view applies to.
		:param elements:      Optional, list of all mode view elements, in declaration order.
		                      Default: ``None``, no elements.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(parent)
		NamedEntityMixin.__init__(self, identifier)
		DocumentedEntityMixin.__init__(self, documentation)
		ModeViewMixin.__init__(self, self, 0, elements)
		CopyMixin.__init__(self)

		self._subtype = subtype
		subtype.Parent = self

	def Copy(self) -> Self:
		"""
		Create a copy of this mode view declaration.

		The copy has no parent. Its subtype and its elements are copies of this mode view's subtype and elements.

		:returns: The new mode view declaration.
		"""
		return self._ModelClass()(
			self._identifier,
			self._subtype.Copy(),
			[element.Copy() for element in self._elements],
			self._documentation
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this mode view declaration, its subtype and its elements with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitModeViewDeclaration(self)
		self._subtype.Visit(visitor)
		visitor.VisitIs(self)
		for element in self._elements:
			element.Visit(visitor)

		visitor.VisitEnd(self)
		visitor.VisitTerminator(self)
		visitor.DepartModeViewDeclaration(self)

	def SplitElement(self, element: ModeViewElement) -> tuple[ModeViewElement, ...]:
		"""
		Split an element with an identifier list into one element per identifier.

		The element keeps its first identifier. For every other identifier, a new element is created by its ``Copy()``
		and inserted right after it, in list order; its parent is set to this mode view declaration. An element
		declaring one identifier is unchanged.

		:param element:         The element to split.
		:returns:               A tuple containing the elements, one per identifier in list order, starting with the split
		                        element.
		:raises ValueError:     If parameter 'element' is ``None``.
		:raises TypeError:      If parameter 'element' is not of type :class:`ModeViewElement`.
		:raises NotAChildError: If parameter 'element' is not an element of this mode view declaration.

		.. seealso::

		   :meth:`~pyVHDLModel.Base.MultipleNamedEntityMixin.Split`
		      |rarr| Split a declaration with an identifier list.
		"""
		if element is None:
			raise ValueError("Parameter 'element' is None.")
		elif not isinstance(element, ModeViewElement):
			ex = TypeError("Parameter 'element' is not of type 'ModeViewElement'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			raise ex

		for index, item in enumerate(self._elements):
			if item is element:
				break
		else:
			identifiers = ", ".join(element._identifiers)
			raise NotAChildError(
				f"{getTypeName(element)} '{identifiers}' is not an element of this {getTypeName(self)}.",
				element=element,
				parent=self
			)

		if len(element._identifiers) == 1:
			return (element, )

		declarations = element._SplitCopies()
		element._KeepIdentifier(0)
		self._elements[index + 1:index + 1] = declarations
		for declaration in declarations:
			declaration.Parent = self

		return (element, *declarations)

	def IterateTypeMarks(
		self,
		region: DeclarativeRegionMixin
	) -> Generator[tuple[DeclarativeRegionMixin, ModelEntity, SubtypeSymbol], None, None]:
		"""
		Iterate the type marks of this mode view declaration: the subtype it applies to.

		:param region: The declarative region declaring this mode view.
		:returns:      A generator to iterate the type marks, each as a 3-tuple of the region and the place to look it up,
		               and the type mark itself: the one of the mode view's subtype.
		"""
		yield region, self, self._subtype

	def ResolveReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Resolve the subtype of this mode view declaration, then the mode view names of its composite elements.

		A mode view name is resolved at this mode view declaration (:meth:`DeclarativeRegionMixin.ResolveModeView
		<pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveModeView>`).

		:param designUnit:                     The design unit containing this declaration.
		:param region:                         The declarative region declaring this declaration.
		:raises UnhandledCriticalWarningError: If the subtype can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If a mode view name can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedModeViewWarning`.
		"""
		super().ResolveReferences(designUnit, region)

		for element in self._elements:
			if isinstance(element, CompositeModeViewElement):
				region.ResolveModeView(self, element._modeViewName)

	def ResetReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Reset the references of this mode view declaration's subtype and of the mode view names of its composite elements.

		:param designUnit: The design unit containing this declaration.
		:param region:     The declarative region declaring this declaration.
		"""
		super().ResetReferences(designUnit, region)

		for element in self._elements:
			if isinstance(element, CompositeModeViewElement):
				symbol =            element._modeViewName
				symbol._reference = None
				symbol._name.ResetKinds()

	def MapReferences(self, original: ModeViewDeclaration, instance: PackageInstantiation) -> None:
		"""
		Set the references of this copy's subtype and of the mode view names of its composite elements to what those of
		its original denote in a package instantiation.

		:param original: The mode view declaration this mode view declaration is a copy of.
		:param instance: The package instantiation owning the copy.
		"""
		super().MapReferences(original, instance)

		for originalElement, element in zip(original._elements, self._elements):
			if isinstance(element, CompositeModeViewElement):
				symbol = element._modeViewName
				if (reference := originalElement._modeViewName._reference) is None:
					symbol._reference = None
				else:
					symbol._reference = instance.MapToInstance(reference)

	def __str__(self) -> str:
		"""
		Formats the mode view declaration.

		**Format:** ``view myView of myRecord: a, b``

		:returns: Formatted mode view declaration.
		"""
		elements = ", ".join(str(element) for element in self._elements)
		return f"view {self._identifier} of {self._subtype}: {elements}"


@export
class ConverseModeView(ModelEntity, ModeViewMixin):
	"""
	Represents the implicit, anonymous converse of a mode view (VHDL-2019), which ``V'converse`` denotes (IEEE Std
	1076-2019, 16.2.8).

	Each element has the converse mode (:attr:`Mode.Converse <pyVHDLModel.Base.Mode.Converse>`) of the corresponding
	element of the parent mode view; a composite element references a converse of that element's mode view. The elements
	are built once, when the converse is created by :meth:`~ModeViewMixin.Converse` of its parent: a mode view
	declaration or another converse. Its depth (:data:`~ModeViewMixin.Depth`) is one more than its parent's, so the
	converse of a converse is two levels below the mode view declaration (:data:`~ModeViewMixin.Declaration`) and equals
	it. An alias of ``V'converse`` gives the converse a name. It isn't declared in a declarative region, so it isn't in a
	namespace, and the VHDL writer doesn't write it.

	.. admonition:: Example

	   .. code-block:: VHDL

	      view OutView of RecordType is
	        a : out;
	        b : in;
	      end view;
	      alias InView is OutView'converse;   -- a : in; b : out;
	      alias SameView is InView'converse;  -- a : out; b : in;

	.. seealso::

	   * :class:`Mode view declaration <pyVHDLModel.Interface.ModeViewDeclaration>`
	"""

	def __init__(self, *, parent: ModeViewMixin) -> None:
		"""
		Initializes the converse of a mode view and builds its elements; :meth:`ModeViewMixin.Converse` creates it.

		:param parent: The mode view, whose converse this is: a mode view declaration or another converse.
		"""
		super().__init__(parent)
		ModeViewMixin.__init__(
			self,
			parent._declaration,
			parent._depth + 1,
			(element._CreateConverse() for element in parent._elements)
		)

	def __str__(self) -> str:
		"""
		Formats the converse of the mode view, with one ``'converse`` per level below the mode view declaration.

		**Format:** ``view myView'converse of myRecord: a, b``

		:returns: Formatted converse of the mode view.
		"""
		converse = "'converse" * self._depth
		elements = ", ".join(str(element) for element in self._elements)
		return f"view {self._declaration._identifier}{converse} of {self._declaration._subtype}: {elements}"


@export
class InterfaceItemMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin-class marking a declaration as an interface item.

	Interface items appear in generic clauses, port clauses and parameter lists.

	.. seealso::

	   * :class:`Generic interface item mixin <pyVHDLModel.Interface.GenericInterfaceItemMixin>`
	   * :class:`Port interface item mixin <pyVHDLModel.Interface.PortInterfaceItemMixin>`
	   * :class:`Parameter interface item mixin <pyVHDLModel.Interface.ParameterInterfaceItemMixin>`
	"""

	_group: Nullable[InterfaceGroup]  #: The interface group listing this item, or ``None``.

	def __init__(self) -> None:
		"""
		Initializes an interface item, which is in no interface group.
		"""
		self._group = None

	@readonly
	def Group(self) -> Nullable[InterfaceGroup]:
		"""
		Read-only property to access the interface group listing this item (:attr:`_group`).

		Every interface item of a language construct is in exactly one of the language construct's interface groups.

		:returns: The interface group, or ``None`` if not set.
		"""
		return self._group

	@expects("_OBJECT_KEYWORD", "_identifiers", "_subtype")
	def _FormatInterfaceItem(self, mode: Nullable[Mode] = None) -> str:
		"""
		Format this interface item as a single-line declaration.

		Interface items are objects, so they render like one (``signal p : bit``), but an object's own
		rendering cannot show the interface *mode* - a mode is not part of an object declaration. This
		adds it, for the derived class's :meth:`__str__` to return. The host class provides the object's reserved words
		``_OBJECT_KEYWORD``, identifiers ``_identifiers`` and subtype ``_subtype``.

		:param mode: Optional, this item's mode. Default: ``None``, no mode declared.
		:returns:    Formatted interface item.
		"""
		prefix = "" if mode is None or mode is Mode.Default else f"{mode!s} "
		return f"{' '.join(self._OBJECT_KEYWORD)} {', '.join(self._identifiers)} : {prefix}{self._subtype}"


@export
class InterfaceItemWithModeMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin-class for interface items declared with a mode.

	The mode is available as :data:`Mode`.

	.. seealso::

	   * :class:`Generic constant interface item <pyVHDLModel.Interface.GenericConstantInterfaceItem>`
	   * :class:`Port simple signal interface item <pyVHDLModel.Interface.PortSimpleSignalInterfaceItem>`
	   * :class:`Parameter constant interface item <pyVHDLModel.Interface.ParameterConstantInterfaceItem>`
	   * :class:`Parameter variable interface item <pyVHDLModel.Interface.ParameterVariableInterfaceItem>`
	   * :class:`Parameter simple signal interface item <pyVHDLModel.Interface.ParameterSimpleSignalInterfaceItem>`
	"""

	_mode: Mode  #: The interface item's mode.

	def __init__(self, mode: Mode) -> None:
		"""
		Initializes an interface item with mode.

		:param mode: The interface item's mode.
		"""
		self._mode = mode

	@readonly
	def Mode(self) -> Mode:
		"""
		Read-only property to access the mode (:attr:`_mode`).

		:returns: The mode.
		"""
		return self._mode


@export
class ModeViewIndicationMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin-class for the mode view indication of an interface signal declared with a mode view (VHDL-2019).

	The mode view indication names a mode view (:data:`ModeViewIndication`). The subtype indication after ``of`` is the
	interface signal's subtype (:data:`~pyVHDLModel.Object.Obj.Subtype`) (IEEE Std 1076-2019, 6.5.2).

	.. seealso::

	   * :class:`Port declared with a mode view <pyVHDLModel.Interface.PortViewSignalInterfaceItem>`
	   * :class:`Parameter declared with a mode view <pyVHDLModel.Interface.ParameterViewSignalInterfaceItem>`
	"""

	_modeViewIndication: ModeViewSymbol  #: Reference to the mode view applied to the interface signal.

	def __init__(self, modeViewIndication: ModeViewSymbol) -> None:
		"""
		Initializes the mode view indication of an interface signal.

		The mode view name becomes a child of the interface signal.

		:param modeViewIndication: Reference to the mode view applied to the interface signal.
		"""
		self._modeViewIndication =  modeViewIndication
		modeViewIndication.Parent = self

	@readonly
	def ModeViewIndication(self) -> ModeViewSymbol:
		"""
		Read-only property to access the mode view indication (:attr:`_modeViewIndication`).

		:returns: The mode view indication.
		"""
		return self._modeViewIndication

	@expects("_subtype")
	def _SubtypeOfModeView(self) -> Nullable[Symbol]:
		"""
		Return the subtype of this interface signal: its subtype indication, or without one, the subtype of the mode view
		(IEEE Std 1076-2019, 6.5.2).

		:returns: The subtype, or ``None`` if there is no subtype indication, and the mode view name isn't resolved.
		"""
		if self._subtype is not None:
			return self._subtype
		elif (modeView := self._modeViewIndication._reference) is None:
			return None

		return modeView.Subtype

	@expects("_subtype")
	def _VisitSubtypeIndication(self, visitor: Visitor) -> None:
		"""
		Walk the subtype indication after ``of`` of this interface signal, if given, with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		if self._subtype is not None:
			visitor.VisitOf(self)
			self._subtype.Visit(visitor)

	@expects("_OBJECT_KEYWORD", "_identifiers", "_subtype")
	def _FormatModeViewInterfaceItem(self, modeView: str) -> str:
		"""
		Format this interface signal as a single-line declaration with its mode view indication.

		The host class provides the object's reserved words ``_OBJECT_KEYWORD``, identifiers ``_identifiers`` and subtype
		``_subtype``.

		:param modeView: The formatted mode view name, e.g. ``(myView)`` of an array mode view indication.
		:returns:        Formatted interface signal.
		"""
		subtype =     "" if self._subtype is None else f" of {self._subtype}"
		keywords =    " ".join(self._OBJECT_KEYWORD)
		identifiers = ", ".join(self._identifiers)
		return f"{keywords} {identifiers} : view {modeView}{subtype}"


@export
class GenericInterfaceItemMixin(InterfaceItemMixin, mixin=True):
	"""
	A mixin-class for all items in a generic clause.

	.. seealso::

	   * :class:`Generic constant interface item <pyVHDLModel.Interface.GenericConstantInterfaceItem>`
	   * :class:`Generic type interface item <pyVHDLModel.Interface.GenericTypeInterfaceItem>`
	   * :class:`Generic subprogram interface item mixin <pyVHDLModel.Interface.GenericSubprogramInterfaceItemMixin>`
	   * :class:`Generic package interface item <pyVHDLModel.Interface.GenericPackageInterfaceItem>`
	"""


@export
class GenericSubprogramInterfaceItemMixin(GenericInterfaceItemMixin, mixin=True):
	"""
	A mixin-class for subprograms in a generic clause.

	A generic subprogram may have an interface subprogram default (:data:`Default`): the name of a subprogram or a box.

	.. seealso::

	   * :class:`Generic procedure interface item <pyVHDLModel.Interface.GenericProcedureInterfaceItem>`
	   * :class:`Generic function interface item <pyVHDLModel.Interface.GenericFunctionInterfaceItem>`
	"""

	_default: Nullable[InterfaceSubprogramDefaultSymbols]  #: The interface subprogram default, or ``None``.

	def __init__(self, default: Nullable[InterfaceSubprogramDefaultSymbols]) -> None:
		"""
		Initializes a subprogram in a generic clause with its interface subprogram default.

		:param default:    The interface subprogram default: a reference to a subprogram or a box, or ``None``, if the
		                   generic subprogram has no default.
		:raises TypeError: If parameter 'default' is not of type :class:`~pyVHDLModel.Symbol.SubprogramReferenceSymbol` or
		                   :class:`~pyVHDLModel.Symbol.SubprogramBoxSymbol`.
		"""
		GenericInterfaceItemMixin.__init__(self)

		if default is not None and not isinstance(default, (SubprogramReferenceSymbol, SubprogramBoxSymbol)):
			ex = TypeError("Parameter 'default' is not of type 'SubprogramReferenceSymbol' or 'SubprogramBoxSymbol'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(default)}'.")
			raise ex

		self._default = default
		if default is not None:
			default.Parent = self

	@readonly
	def Default(self) -> Nullable[InterfaceSubprogramDefaultSymbols]:
		"""
		Read-only property to access the interface subprogram default (:attr:`_default`).

		:returns: The interface subprogram default, or ``None`` if not set.
		"""
		return self._default

	def _VisitDefault(self, visitor: Visitor) -> None:
		"""
		Walk the interface subprogram default (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		if self._default is not None:
			visitor.VisitInterfaceSubprogramDefault(self)
			self._default.Visit(visitor)

	def _CopyDefault(self) -> Nullable[InterfaceSubprogramDefaultSymbols]:
		"""
		Return a copy of the interface subprogram default for a copy of this generic subprogram.

		:returns: The copied interface subprogram default, or ``None`` if not set.
		"""
		return None if self._default is None else self._default.Copy()


@export
class PortInterfaceItemMixin(InterfaceItemMixin, mixin=True):
	"""
	A mixin-class for all items in a port clause.

	.. seealso::

	   * :class:`Port signal interface item <pyVHDLModel.Interface.PortSignalInterfaceItem>`
	"""


@export
class ParameterInterfaceItemMixin(InterfaceItemMixin, mixin=True):
	"""
	A mixin-class for all items in a subprogram's parameter list.

	.. seealso::

	   * :class:`Parameter constant interface item <pyVHDLModel.Interface.ParameterConstantInterfaceItem>`
	   * :class:`Parameter variable interface item <pyVHDLModel.Interface.ParameterVariableInterfaceItem>`
	   * :class:`Parameter signal interface item <pyVHDLModel.Interface.ParameterSignalInterfaceItem>`
	   * :class:`Parameter file interface item <pyVHDLModel.Interface.ParameterFileInterfaceItem>`
	"""


@export
class WithSingleDeclarationsMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=("_identifiers", "_normalizedIdentifiers", "_singleDeclarations")
):
	"""
	A mixin-class for interface items declaring several identifiers, which offer one single declaration per identifier.

	The single declarations are created on first access of :data:`SingleDeclarations` and kept in
	:attr:`~pyVHDLModel.Base.MultipleNamedEntityMixin._singleDeclarations`.

	.. seealso::

	   :class:`~pyVHDLModel.Interface.SingleDeclarationMixin`
	      |rarr| One identifier of a declaration with an identifier list.
	"""

	_SINGLE_DECLARATION: ClassVar[type[SingleDeclarationMixin]]  #: The class of a single declaration of one identifier.

	@readonly
	def SingleDeclarations(self) -> list[SingleDeclarationMixin]:
		"""
		Read-only property to access the single declarations
		(:attr:`~pyVHDLModel.Base.MultipleNamedEntityMixin._singleDeclarations`).

		The list is created on first access, one single declaration per identifier in list order.
		:meth:`~pyVHDLModel.Base.MultipleNamedEntityMixin.Split` drops it.

		:returns: The single declarations.
		"""
		if self._singleDeclarations is None:
			self._singleDeclarations = singleDeclarations = []
			for position, identifier in enumerate(self._identifiers):
				normalizedIdentifier = self._normalizedIdentifiers[position]
				singleDeclaration =    self._SINGLE_DECLARATION(identifier, normalizedIdentifier, position, parent=self)
				singleDeclarations.append(singleDeclaration)

		return self._singleDeclarations


@export
class GenericConstantInterfaceItem(
	Constant,
	GenericInterfaceItemMixin,
	InterfaceItemWithModeMixin,
	WithSingleDeclarationsMixin
):
	"""
	Represents a constant in a generic clause.

	.. admonition:: Example

	   .. code-block:: VHDL

	      generic (W : positive := 8);
	      --       ^                     <- Identifiers
	      --           ^^^^^^^^          <- Subtype
	      --                       ^     <- DefaultExpression
	"""

	def __init__(
		self,
		identifiers: Iterable[str],
		mode: Mode,
		subtype: Symbol,
		defaultExpression: Nullable[ExpressionUnion] = None,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a constant in a generic clause.

		:param identifiers:       A list of identifiers.
		:param mode:              The interface item's mode.
		:param subtype:           Reference to the object's subtype.
		:param defaultExpression: Optional, the default value. Default: ``None``, no default value.
		:param documentation:     Optional, the documentation comment associated with this declaration.
		                          Default: ``None``, no documentation.
		:param parent:            Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifiers, subtype, defaultExpression, documentation, parent)
		GenericInterfaceItemMixin.__init__(self)
		InterfaceItemWithModeMixin.__init__(self, mode)

	def Copy(self) -> Self:
		"""
		Create a copy of this generic constant.

		The copy has no parent and no object vertex. Its subtype and default expression are copies of this item's
		subtype and default expression.

		:returns: The new generic constant.
		"""
		defaultExpression = None if self._defaultExpression is None else self._defaultExpression.Copy()
		return self._ModelClass()(
			self._identifiers,
			self._mode,
			self._subtype.Copy(),
			defaultExpression,
			self._documentation
		)

	def _SplitInParent(self) -> tuple[Self, ...]:
		"""
		Split this generic constant by the mutator of its parent (``SplitGenericItem()``).

		:returns: A tuple containing the generic constants, one per identifier in list order, starting with this generic
		          constant.
		"""
		return self._parent.SplitGenericItem(self)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this generic constant, its subtype and its default expression with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitGenericConstantInterfaceItem(self)
		self._subtype.Visit(visitor)
		self._VisitDefaultExpression(visitor)
		visitor.DepartGenericConstantInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the generic constant.

		**Format:** ``constant G : in positive``

		:returns: Formatted generic constant.
		"""
		return self._FormatInterfaceItem(self._mode)


@export
class GenericTypeInterfaceItem(Type, GenericInterfaceItemMixin):
	"""
	Represents a type in a generic clause.

	A generic type introduces a type name without defining the type.

	.. admonition:: Example

	   .. code-block:: VHDL

	      generic (type T);
	      --            ^     <- Identifier
	"""
	def __init__(self, identifier: str, documentation: Nullable[str] = None, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a type in a generic clause.

		:param identifier:    The identifier of a model entity.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifier, documentation, parent)
		GenericInterfaceItemMixin.__init__(self)

	def DenoteBy(
		self,
		name:   Name,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Return the type this generic type denotes as a part of a type mark: the generic type itself, or the actual, if it's
		the copy in a package instantiation (:meth:`PackageInstantiation.MapToInstance
		<pyVHDLModel.Instantiation.PackageInstantiation.MapToInstance>`).

		:param name:   The name denoting this declaration, a part of the type mark.
		:param region: The declarative region containing the type mark.
		:param place:  The declaration containing the type mark.
		:param symbol: The type mark.
		:returns:      This generic type, or the actual of its original.
		"""
		if self._original is None:
			return self

		return self._parent.MapToInstance(self)

	def Copy(self) -> Self:
		"""
		Create a copy of this generic type.

		The copy has no parent and no object vertex.

		:returns: The new generic type.
		"""
		return self._ModelClass()(self._identifier, self._documentation)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this generic type with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitGenericTypeInterfaceItem(self)
		visitor.DepartGenericTypeInterfaceItem(self)


@export
class GenericProcedureInterfaceItem(Procedure, SubprogramWithoutBodyMixin, GenericSubprogramInterfaceItemMixin):
	"""
	Represents a procedure in a generic clause.

	.. admonition:: Example

	   .. code-block:: VHDL

	      generic (procedure log(msg : string) is <>);
	      --                 ^^^                          <- Identifier
	      --                     ^^^^^^^^^^^^             <- ParameterItems
	      --                                      ^^      <- optional Default
	"""
	def __init__(
		self,
		identifier:      str,
		parameterItems:  Nullable[Iterable[ParameterInterfaceItemMixin]] = None,
		default:         Nullable[InterfaceSubprogramDefaultSymbols] =     None,
		documentation:   Nullable[str] =                                   None,
		parameterGroups: Nullable[Iterable[ParameterGroup]] =              None,
		parent:          Nullable[ModelEntity] =                           None
	) -> None:
		"""
		Initializes a procedure in a generic clause.

		:param identifier:      The identifier of a model entity.
		:param parameterItems:  Optional, list of all parameters, in declaration order. Default: ``None``, no parameters.
		:param default:         Optional, the interface subprogram default: a reference to a subprogram (``is name``) or a
		                        box (``is <>``). Default: ``None``, no default.
		:param documentation:   Optional, the documentation comment associated with this declaration.
		                        Default: ``None``, no documentation.
		:param parameterGroups: Optional, list of parameter groups partitioning the parameters, in declaration order.
		                        Default: ``None``, one unnamed parameter group.
		:param parent:          Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises TypeError:      If parameter 'default' is not of type :class:`~pyVHDLModel.Symbol.SubprogramReferenceSymbol`
		                        or :class:`~pyVHDLModel.Symbol.SubprogramBoxSymbol`.
		"""
		super().__init__(identifier, documentation, parent)
		SubprogramWithoutBodyMixin.__init__(self, parameterItems=parameterItems, parameterGroups=parameterGroups)
		GenericSubprogramInterfaceItemMixin.__init__(self, default)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this generic procedure, its parameters and its default (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitGenericProcedureInterfaceItem(self)
		self._VisitFormalParameterList(visitor)
		self._VisitDefault(visitor)
		visitor.DepartGenericProcedureInterfaceItem(self)

	def Copy(self) -> Self:
		"""
		Create a copy of this generic procedure.

		The copy has no parent. Its parameters and its default are copies of this procedure's parameters and default, the
		parameters grouped as these are.

		:returns: The new generic procedure.
		"""
		_, _, parameterItems, parameterGroups = self._CopyInterfaceLists()
		return self._ModelClass()(
			self._identifier,
			parameterItems,
			self._CopyDefault(),
			documentation=self._documentation,
			parameterGroups=parameterGroups
		)


@export
class GenericFunctionInterfaceItem(Function, SubprogramWithoutBodyMixin, GenericSubprogramInterfaceItemMixin):
	"""
	Represents a function in a generic clause.

	.. admonition:: Example

	   .. code-block:: VHDL

	      generic (function cmp(a, b : integer) return boolean is less);
	      --                ^^^                                            <- Identifier
	      --                    ^^^^^^^^^^^^^^                             <- ParameterItems
	      --                                           ^^^^^^^             <- ReturnType
	      --                                                      ^^^^     <- optional Default
	"""
	def __init__(
		self,
		identifier:      str,
		returnType:      SubtypeSymbol,
		parameterItems:  Nullable[Iterable[ParameterInterfaceItemMixin]] = None,
		default:         Nullable[InterfaceSubprogramDefaultSymbols] =     None,
		documentation:   Nullable[str] =                                   None,
		parameterGroups: Nullable[Iterable[ParameterGroup]] =              None,
		parent:          Nullable[ModelEntity] =                           None
	) -> None:
		"""
		Initializes a function in a generic clause.

		:param identifier:      The identifier of a model entity.
		:param returnType:      Reference to the subtype of the function's return value.
		:param parameterItems:  Optional, list of all parameters, in declaration order. Default: ``None``, no parameters.
		:param default:         Optional, the interface subprogram default: a reference to a subprogram (``is name``) or a
		                        box (``is <>``). Default: ``None``, no default.
		:param documentation:   Optional, the documentation comment associated with this declaration.
		                        Default: ``None``, no documentation.
		:param parameterGroups: Optional, list of parameter groups partitioning the parameters, in declaration order.
		                        Default: ``None``, one unnamed parameter group.
		:param parent:          Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises TypeError:      If parameter 'default' is not of type :class:`~pyVHDLModel.Symbol.SubprogramReferenceSymbol`
		                        or :class:`~pyVHDLModel.Symbol.SubprogramBoxSymbol`.
		"""
		super().__init__(identifier, returnType, documentation=documentation, parent=parent)
		SubprogramWithoutBodyMixin.__init__(self, parameterItems=parameterItems, parameterGroups=parameterGroups)
		GenericSubprogramInterfaceItemMixin.__init__(self, default)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this generic function, its parameters, its return type and its default (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitGenericFunctionInterfaceItem(self)
		self._VisitFormalParameterList(visitor)
		visitor.VisitReturn(self)
		self._returnType.Visit(visitor)
		self._VisitDefault(visitor)
		visitor.DepartGenericFunctionInterfaceItem(self)

	def Copy(self) -> Self:
		"""
		Create a copy of this generic function.

		The copy has no parent. Its return type, parameters and default are copies of this function's return type,
		parameters and default, the parameters grouped as these are.

		:returns: The new generic function.
		"""
		_, _, parameterItems, parameterGroups = self._CopyInterfaceLists()
		return self._ModelClass()(
			self._identifier,
			self._returnType.Copy(),
			parameterItems,
			self._CopyDefault(),
			documentation=self._documentation,
			parameterGroups=parameterGroups
		)


@export
@unique
class InterfacePackageGenericMap(Enum):
	"""
	The form of the generic map aspect of an interface package (IEEE Std 1076-2008, 6.5.5).
	"""

	Box =          0  #: ``generic map (<>)``: any actuals.
	Default =      1  #: ``generic map (default)``: the default values of the generic package's generics.
	Associations = 2  #: ``generic map (...)``: the actuals of the generic associations.


@export
@abstractclass
class InterfacePackage(
	ModelEntity,
	NamedEntityMixin,
	DocumentedEntityMixin,
	GenericMapAspectMixin,
	CopyMixin
):
	"""
	Represents a package as a generic of a design unit.

	An interface package parameterises a design unit with an instantiated package. Within the design unit, its name
	denotes an instance of the uninstantiated package (:attr:`PackageReference`), e.g. as prefix of a use clause.

	.. admonition:: Example

	   .. code-block:: VHDL

	      package fixed_pkg is new IEEE.fixed_generic_pkg generic map (<>)
	      --      ^^^^^^^^^                                                  <- Identifier
	      --                       ^^^^^^^^^^^^^^^^^^^^^^                    <- PackageReference
	      --                                              ^^^^^^^^^^^^^^^^   <- GenericMap

	.. seealso::

	   * :class:`Generic package interface item <pyVHDLModel.Interface.GenericPackageInterfaceItem>`
	"""

	_packageReference: Nullable[PackageReferenceSymbol]  #: Reference to the uninstantiated package, or ``None``.
	_genericMap:       InterfacePackageGenericMap        #: The form of the generic map aspect.

	def __init__(
		self,
		identifier:              str,
		documentation:           Nullable[str] =                              None,
		parent:                  Nullable[ModelEntity] =                      None,
		*,
		genericPackage:          Nullable[PackageReferenceSymbol] =           None,
		genericMap:              InterfacePackageGenericMap =                 InterfacePackageGenericMap.Box,
		genericAssociationItems: Nullable[Iterable[GenericAssociationItem]] = None
	) -> None:
		"""
		Initializes a package as a generic of a design unit.

		:param identifier:              The identifier of a model entity.
		:param documentation:           Optional, the documentation comment associated with this declaration.
		                                Default: ``None``, no documentation.
		:param parent:                  Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param genericPackage:          Optional, reference to the uninstantiated package.
		                                Default: ``None``, not given.
		:param genericMap:              Optional, the form of the generic map aspect.
		                                Default: ``InterfacePackageGenericMap.Box``, ``generic map (<>)``.
		:param genericAssociationItems: Optional, the generic associations of the generic map aspect, if
		                                ``genericMap`` is ``InterfacePackageGenericMap.Associations``.
		                                Default: ``None``, no generic associations.
		:raises TypeError:              If parameter 'genericPackage' is not of type
		                                :class:`~pyVHDLModel.Symbol.PackageReferenceSymbol`.
		:raises ValueError:             If parameter 'genericMap' is None.
		:raises TypeError:              If parameter 'genericMap' is not of type :class:`InterfacePackageGenericMap`.
		:raises ValueError:             If parameter 'genericAssociationItems' is given, but parameter 'genericMap' isn't
		                                ``InterfacePackageGenericMap.Associations``.
		"""
		super().__init__(parent)
		NamedEntityMixin.__init__(self, identifier)
		DocumentedEntityMixin.__init__(self, documentation)
		GenericMapAspectMixin.__init__(self, genericAssociationItems)
		CopyMixin.__init__(self)

		if genericPackage is not None and not isinstance(genericPackage, PackageReferenceSymbol):
			ex = TypeError("Parameter 'genericPackage' is not of type 'PackageReferenceSymbol'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(genericPackage)}'.")
			raise ex

		if genericMap is None:
			raise ValueError("Parameter 'genericMap' is None.")
		elif not isinstance(genericMap, InterfacePackageGenericMap):
			ex = TypeError("Parameter 'genericMap' is not of type 'InterfacePackageGenericMap'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(genericMap)}'.")
			raise ex

		if genericAssociationItems is not None and genericMap is not InterfacePackageGenericMap.Associations:
			ex = ValueError("Parameter 'genericAssociationItems' is given, but parameter 'genericMap' isn't 'Associations'.")
			ex.add_note(f"Got value '{genericMap}'.")
			raise ex

		self._packageReference = genericPackage
		self._genericMap =       genericMap
		if genericPackage is not None:
			genericPackage.Parent = self

	@readonly
	def PackageReference(self) -> Nullable[PackageReferenceSymbol]:
		"""
		Read-only property to access the reference to the uninstantiated package (:attr:`_packageReference`).

		:returns: The package reference, or ``None`` if not set.
		"""
		return self._packageReference

	def MapReferences(self, original: InterfacePackage, instance: PackageInstantiation) -> None:
		"""
		Set the reference of this copy's uninstantiated package to what the one of its original denotes in a package
		instantiation.

		:param original: The interface package this interface package is a copy of.
		:param instance: The package instantiation owning the copy.
		"""
		super().MapReferences(original, instance)

		if self._packageReference is None:
			return
		elif (reference := original._packageReference._reference) is None:
			self._packageReference._reference = None
		else:
			self._packageReference._reference = instance.MapToInstance(reference)

	@readonly
	def GenericMap(self) -> InterfacePackageGenericMap:
		"""
		Read-only property to access the form of the generic map aspect (:attr:`_genericMap`).

		:returns: The form of the generic map aspect.
		"""
		return self._genericMap

	def __str__(self) -> str:
		"""
		Formats the interface package.

		**Format:** ``package myPackage`` or ``package myPackage is new lib.genericPackage generic map (<>)``

		:returns: Formatted interface package.
		"""
		if self._packageReference is None:
			return f"package {self._identifier}"

		if self._genericMap is InterfacePackageGenericMap.Box:
			genericMap = "<>"
		elif self._genericMap is InterfacePackageGenericMap.Default:
			genericMap = "default"
		else:
			genericMap = ", ".join(str(item) for item in self._genericAssociationItems)

		return f"package {self._identifier} is new {self._packageReference._name!s} generic map ({genericMap})"


@export
class GenericPackageInterfaceItem(InterfacePackage, GenericInterfaceItemMixin):
	"""
	Represents a package in a generic clause.

	A generic package parameterises a design unit with an instantiated package.
	"""
	def __init__(
		self,
		identifier:              str,
		documentation:           Nullable[str] =                              None,
		parent:                  Nullable[ModelEntity] =                      None,
		*,
		genericPackage:          Nullable[PackageReferenceSymbol] =           None,
		genericMap:              InterfacePackageGenericMap =                 InterfacePackageGenericMap.Box,
		genericAssociationItems: Nullable[Iterable[GenericAssociationItem]] = None
	) -> None:
		"""
		Initializes a package in a generic clause.

		:param identifier:              The identifier of a model entity.
		:param documentation:           Optional, the documentation comment associated with this declaration.
		                                Default: ``None``, no documentation.
		:param parent:                  Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param genericPackage:          Optional, reference to the uninstantiated package.
		                                Default: ``None``, not given.
		:param genericMap:              Optional, the form of the generic map aspect.
		                                Default: ``InterfacePackageGenericMap.Box``, ``generic map (<>)``.
		:param genericAssociationItems: Optional, the generic associations of the generic map aspect, if
		                                ``genericMap`` is ``InterfacePackageGenericMap.Associations``.
		                                Default: ``None``, no generic associations.
		:raises TypeError:              If parameter 'genericPackage' is not of type
		                                :class:`~pyVHDLModel.Symbol.PackageReferenceSymbol`.
		:raises ValueError:             If parameter 'genericMap' is None.
		:raises TypeError:              If parameter 'genericMap' is not of type :class:`InterfacePackageGenericMap`.
		:raises ValueError:             If parameter 'genericAssociationItems' is given, but parameter 'genericMap' isn't
		                                ``InterfacePackageGenericMap.Associations``.
		"""
		super().__init__(
			identifier,
			documentation,
			parent,
			genericPackage=genericPackage,
			genericMap=genericMap,
			genericAssociationItems=genericAssociationItems
		)
		GenericInterfaceItemMixin.__init__(self)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this generic package, its uninstantiated package (if any) and its generic map aspect with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitGenericPackageInterfaceItem(self)
		if self._packageReference is not None:
			self._packageReference.Visit(visitor)

		if self._genericMap is InterfacePackageGenericMap.Associations:
			self._VisitGenericMapAspect(visitor)
		else:
			visitor.VisitInterfacePackageGenericMap(self)

		visitor.DepartGenericPackageInterfaceItem(self)

	def Copy(self) -> Self:
		"""
		Create a copy of this generic package, with copies of its package reference and generic associations.

		The copy has no parent.

		:returns: The new generic package.
		"""
		if self._genericMap is InterfacePackageGenericMap.Associations:
			genericAssociationItems = [item.Copy() for item in self._genericAssociationItems]
		else:
			genericAssociationItems = None

		return self._ModelClass()(
			self._identifier,
			self._documentation,
			genericPackage=None if self._packageReference is None else self._packageReference.Copy(),
			genericMap=self._genericMap,
			genericAssociationItems=genericAssociationItems
		)


@export
@abstractclass
class PortSignalInterfaceItem(Signal, PortInterfaceItemMixin):
	"""
	Represents the base-class of all signals in a port clause.

	A port is declared either with a simple mode (:class:`PortSimpleSignalInterfaceItem`) or with a
	mode view (:class:`PortViewSignalInterfaceItem`).

	.. seealso::

	   * :class:`Port simple signal interface item <pyVHDLModel.Interface.PortSimpleSignalInterfaceItem>`
	   * :class:`Port view signal interface item <pyVHDLModel.Interface.PortViewSignalInterfaceItem>`
	"""

	_USABLE_IN_OWN_INTERFACE_LIST: ClassVar[bool] = False  #: Not usable by a name in its own interface list.

	def _SplitInParent(self) -> tuple[Self, ...]:
		"""
		Split this port by the mutator of its parent (``SplitPortItem()``).

		:returns: A tuple containing the ports, one per identifier in list order, starting with this port.
		"""
		return self._parent.SplitPortItem(self)


@export
class PortSimpleSignalInterfaceItem(PortSignalInterfaceItem, InterfaceItemWithModeMixin, WithSingleDeclarationsMixin):
	"""
	Represents a port declared with a simple mode.

	The port's mode is available as :data:`Mode`, its subtype as :data:`Subtype`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      port (p : in bit);
	      --    ^              <- Identifiers
	      --        ^^         <- Mode
	      --           ^^^     <- Subtype

	.. seealso::

	   * :class:`Port declared with a mode view <pyVHDLModel.Interface.PortViewSignalInterfaceItem>`
	"""

	def __init__(
		self,
		identifiers: Iterable[str],
		mode: Mode,
		subtype: Symbol,
		defaultExpression: Nullable[ExpressionUnion] = None,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a port declared with a simple mode.

		:param identifiers:       A list of identifiers.
		:param mode:              The interface item's mode.
		:param subtype:           Reference to the object's subtype.
		:param defaultExpression: Optional, the default value. Default: ``None``, no default value.
		:param documentation:     Optional, the documentation comment associated with this declaration.
		                          Default: ``None``, no documentation.
		:param parent:            Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifiers, subtype, defaultExpression, documentation, parent)
		PortInterfaceItemMixin.__init__(self)
		InterfaceItemWithModeMixin.__init__(self, mode)

	def Copy(self) -> Self:
		"""
		Create a copy of this port.

		The copy has no parent and no object vertex. Its subtype and default expression are copies of this item's
		subtype and default expression.

		:returns: The new port.
		"""
		defaultExpression = None if self._defaultExpression is None else self._defaultExpression.Copy()
		return self._ModelClass()(
			self._identifiers,
			self._mode,
			self._subtype.Copy(),
			defaultExpression,
			self._documentation
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this port, its subtype and its default expression with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitPortSimpleSignalInterfaceItem(self)
		self._subtype.Visit(visitor)
		self._VisitDefaultExpression(visitor)
		visitor.DepartPortSimpleSignalInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the port.

		**Format:** ``signal p : in bit``

		:returns: Formatted port.
		"""
		return self._FormatInterfaceItem(self._mode)


@export
@abstractclass
class PortViewSignalInterfaceItem(PortSignalInterfaceItem, ModeViewIndicationMixin, WithSingleDeclarationsMixin):
	"""
	Base-class of a port declared with a mode view (VHDL-2019).

	Instead of a mode, the port names a mode view (:data:`ModeViewIndication`) that assigns a mode to each element of its
	record type (:class:`PortRecordViewSignalInterfaceItem`), or to the elements of each element of its array type
	(:class:`PortArrayViewSignalInterfaceItem`). The subtype indication after ``of`` is the port's subtype
	(:data:`Subtype`).

	.. seealso::

	   * :class:`Mode view declaration <pyVHDLModel.Interface.ModeViewDeclaration>`
	   * :class:`Port declared with a simple mode <pyVHDLModel.Interface.PortSimpleSignalInterfaceItem>`
	"""

	def __init__(
		self,
		identifiers: Iterable[str],
		modeViewIndication: ModeViewSymbol,
		subtypeIndication: Nullable[SubtypeSymbol] = None,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a port declared with a mode view (VHDL-2019).

		:param identifiers:        A list of identifiers.
		:param modeViewIndication: Reference to the mode view applied to this port.
		:param subtypeIndication:  Optional, the subtype indication after ``of``. Default: ``None``, the subtype is the
		                           one of the mode view.
		:param documentation:      Optional, the documentation comment associated with this declaration.
		                           Default: ``None``, no documentation.
		:param parent:             Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises TypeError:         If parameter 'subtypeIndication' is not of type
		                           :class:`~pyVHDLModel.Symbol.SubtypeSymbol`.
		"""
		super().__init__(identifiers, subtypeIndication, None, documentation, parent)
		PortInterfaceItemMixin.__init__(self)
		ModeViewIndicationMixin.__init__(self, modeViewIndication)

		if subtypeIndication is not None and not isinstance(subtypeIndication, SubtypeSymbol):
			ex = TypeError("Parameter 'subtypeIndication' is not of type 'SubtypeSymbol'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(subtypeIndication)}'.")
			raise ex

	def Copy(self) -> Self:
		"""
		Create a copy of this port declared with a mode view.

		The copy has no parent and no object vertex. Its mode view indication and subtype indication are copies of this
		item's mode view indication and subtype indication.

		:returns: The new port declared with a mode view.
		"""
		subtypeIndication = None if self._subtype is None else self._subtype.Copy()
		return self._ModelClass()(
			self._identifiers,
			self._modeViewIndication.Copy(),
			subtypeIndication,
			self._documentation
		)

	def ResolveReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Resolve the subtype indication of this port, if given, then its mode view name.

		The mode view name is resolved at this port (:meth:`DeclarativeRegionMixin.ResolveModeView
		<pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveModeView>`).

		:param designUnit:                     The design unit containing this declaration.
		:param region:                         The declarative region declaring this declaration.
		:raises UnhandledCriticalWarningError: If the subtype indication can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the mode view name can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedModeViewWarning`.
		"""
		super().ResolveReferences(designUnit, region)

		region.ResolveModeView(self, self._modeViewIndication)

	def ResetReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Reset the references of this port's subtype indication and mode view name.

		:param designUnit: The design unit containing this declaration.
		:param region:     The declarative region declaring this declaration.
		"""
		super().ResetReferences(designUnit, region)

		symbol =            self._modeViewIndication
		symbol._reference = None
		symbol._name.ResetKinds()

	def MapReferences(self, original: PortViewSignalInterfaceItem, instance: PackageInstantiation) -> None:
		"""
		Set the references of this copy's subtype indication and mode view name to what those of its original denote in a
		package instantiation.

		:param original: The port this port is a copy of.
		:param instance: The package instantiation owning the copy.
		"""
		super().MapReferences(original, instance)

		symbol = self._modeViewIndication
		if (reference := original._modeViewIndication._reference) is None:
			symbol._reference = None
		else:
			symbol._reference = instance.MapToInstance(reference)

	@readonly
	def EffectiveSubtype(self) -> Nullable[Symbol]:
		"""
		Read-only property to return the subtype of this port: its subtype indication, or without one, the subtype of the
		mode view.

		:returns: The subtype, or ``None`` if there is no subtype indication, and the mode view name isn't resolved.
		"""
		return self._SubtypeOfModeView()

	def DenoteBy(
		self,
		name:   Name,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the model entity a name denoting this port denotes, as a part of a type mark: this port.

		Without a subtype indication after ``of``, the subtype of the port, e.g. of ``p'subtype``, is the
		subtype of the mode view (IEEE Std 1076-2019, 6.5.2).

		:param name:                           The name denoting this declaration, a part of the type mark.
		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              This port, or ``None`` if a name can't denote it here, or its subtype is the
		                                       one of an unresolved mode view (reported as a warning).
		:raises UnhandledCriticalWarningError: If the port is used in its own interface list, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the port has no subtype indication, the mode view name isn't resolved,
		                                       and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		"""
		if (entity := super().DenoteBy(name, region, place, symbol)) is not None and self.EffectiveSubtype is None:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{name!s}' of type mark '{symbol._name!s}' is declared with mode view "
				f"'{self._modeViewIndication._name!s}', which isn't resolved.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
			return None

		return entity


@export
class PortRecordViewSignalInterfaceItem(PortViewSignalInterfaceItem):
	"""
	Represents a port declared with a record mode view indication (VHDL-2019).

	The mode view (:data:`ModeViewIndication`) assigns a mode to each element of the port's record type. The subtype
	indication after ``of`` is optional (:data:`Subtype`).

	.. admonition:: Example

	   .. code-block:: VHDL

	      port (p : view MyView);
	      --    ^                   <- Identifiers
	      --             ^^^^^^     <- ModeViewIndication

	      port (q : view MyView of MyRecord);
	      --             ^^^^^^                 <- ModeViewIndication
	      --                       ^^^^^^^^     <- Subtype

	.. seealso::

	   * :class:`Port declared with an array mode view indication
	     <pyVHDLModel.Interface.PortArrayViewSignalInterfaceItem>`
	"""

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this port, its mode view indication and its subtype indication (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitPortRecordViewSignalInterfaceItem(self)
		self._modeViewIndication.Visit(visitor)
		self._VisitSubtypeIndication(visitor)
		visitor.DepartPortRecordViewSignalInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the port declared with a record mode view indication.

		**Format:** ``signal p : view myView``, ``signal p : view myView of myRecord``

		:returns: Formatted port declared with a record mode view indication.
		"""
		return self._FormatModeViewInterfaceItem(str(self._modeViewIndication))


@export
class PortArrayViewSignalInterfaceItem(PortViewSignalInterfaceItem):
	"""
	Represents a port declared with an array mode view indication (VHDL-2019).

	The mode view (:data:`ModeViewIndication`) assigns a mode to the elements of each element of the port's array type
	(:data:`Subtype`).

	.. admonition:: Example

	   .. code-block:: VHDL

	      port (q : view (MyView) of MyRecords(3 downto 0));
	      --              ^^^^^^                               <- ModeViewIndication
	      --                         ^^^^^^^^^^^^^^^^^^^^^     <- Subtype

	.. seealso::

	   * :class:`Port declared with a record mode view indication
	     <pyVHDLModel.Interface.PortRecordViewSignalInterfaceItem>`
	"""

	def __init__(
		self,
		identifiers: Iterable[str],
		modeViewIndication: ModeViewSymbol,
		subtypeIndication: SubtypeSymbol,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a port declared with an array mode view indication (VHDL-2019).

		:param identifiers:        A list of identifiers.
		:param modeViewIndication: Reference to the mode view applied to each element of this port.
		:param subtypeIndication:  The subtype indication after ``of``.
		:param documentation:      Optional, the documentation comment associated with this declaration.
		                           Default: ``None``, no documentation.
		:param parent:             Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError:        If parameter 'subtypeIndication' is ``None``.
		:raises TypeError:         If parameter 'subtypeIndication' is not of type
		                           :class:`~pyVHDLModel.Symbol.SubtypeSymbol`.
		"""
		super().__init__(identifiers, modeViewIndication, subtypeIndication, documentation, parent)

		if subtypeIndication is None:
			ex = ValueError("Parameter 'subtypeIndication' is None.")
			ex.add_note("An array mode view indication requires a subtype indication: 'view (V) of T'.")
			raise ex

	def Copy(self) -> Self:
		"""
		Create a copy of this port declared with an array mode view indication.

		The copy has no parent and no object vertex. Its mode view indication and subtype indication are copies of this
		item's mode view indication and subtype indication.

		:returns: The new port declared with an array mode view indication.
		"""
		return self._ModelClass()(
			self._identifiers,
			self._modeViewIndication.Copy(),
			self._subtype.Copy(),
			self._documentation
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this port, its mode view indication enclosed in parentheses and its subtype indication with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitPortArrayViewSignalInterfaceItem(self)
		visitor.VisitLeftParenthesis(self)
		self._modeViewIndication.Visit(visitor)
		visitor.VisitRightParenthesis(self)
		self._VisitSubtypeIndication(visitor)
		visitor.DepartPortArrayViewSignalInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the port declared with an array mode view indication.

		**Format:** ``signal p : view (myView) of myRecords``

		:returns: Formatted port declared with an array mode view indication.
		"""
		return self._FormatModeViewInterfaceItem(f"({self._modeViewIndication})")


@export
class ParameterConstantInterfaceItem(
	Constant,
	ParameterInterfaceItemMixin,
	InterfaceItemWithModeMixin,
	WithSingleDeclarationsMixin
):
	"""
	Represents a constant parameter of a subprogram.

	.. admonition:: Example

	   .. code-block:: VHDL

	      function fun(constant cst : in integer) return integer;
	      --                    ^^^                                 <- Identifiers
	      --                          ^^                            <- Mode
	      --                             ^^^^^^^                    <- Subtype
	"""

	_USABLE_IN_OWN_INTERFACE_LIST: ClassVar[bool] = False  #: Not usable by a name in its own interface list.

	def __init__(
		self,
		identifiers: Iterable[str],
		mode: Mode,
		subtype: Symbol,
		defaultExpression: Nullable[ExpressionUnion] = None,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a constant parameter of a subprogram.

		:param identifiers:       A list of identifiers.
		:param mode:              The interface item's mode.
		:param subtype:           Reference to the object's subtype.
		:param defaultExpression: Optional, the default value. Default: ``None``, no default value.
		:param documentation:     Optional, the documentation comment associated with this declaration.
		                          Default: ``None``, no documentation.
		:param parent:            Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifiers, subtype, defaultExpression, documentation, parent)
		ParameterInterfaceItemMixin.__init__(self)
		InterfaceItemWithModeMixin.__init__(self, mode)

	def Copy(self) -> Self:
		"""
		Create a copy of this constant parameter.

		The copy has no parent and no object vertex. Its subtype and default expression are copies of this item's
		subtype and default expression.

		:returns: The new constant parameter.
		"""
		defaultExpression = None if self._defaultExpression is None else self._defaultExpression.Copy()
		return self._ModelClass()(
			self._identifiers,
			self._mode,
			self._subtype.Copy(),
			defaultExpression,
			self._documentation
		)

	def _SplitInParent(self) -> tuple[Self, ...]:
		"""
		Split this constant parameter by the mutator of its parent (``SplitParameterItem()``).

		:returns: A tuple containing the constant parameters, one per identifier in list order, starting with this constant
		          parameter.
		"""
		return self._parent.SplitParameterItem(self)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this constant parameter, its subtype and its default expression with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitParameterConstantInterfaceItem(self)
		self._subtype.Visit(visitor)
		self._VisitDefaultExpression(visitor)
		visitor.DepartParameterConstantInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the constant parameter.

		**Format:** ``constant a : in integer``

		:returns: Formatted constant parameter.
		"""
		return self._FormatInterfaceItem(self._mode)


@export
class ParameterVariableInterfaceItem(
	Variable,
	ParameterInterfaceItemMixin,
	InterfaceItemWithModeMixin,
	WithSingleDeclarationsMixin
):
	"""
	Represents a variable parameter of a subprogram.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure proc(variable var : out bit);
	      --                      ^^^               <- Identifiers
	      --                            ^^^         <- Mode
	      --                                ^^^     <- Subtype
	"""

	_USABLE_IN_OWN_INTERFACE_LIST: ClassVar[bool] = False  #: Not usable by a name in its own interface list.

	def __init__(
		self,
		identifiers: Iterable[str],
		mode: Mode,
		subtype: Symbol,
		defaultExpression: Nullable[ExpressionUnion] = None,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a variable parameter of a subprogram.

		:param identifiers:       A list of identifiers.
		:param mode:              The interface item's mode.
		:param subtype:           Reference to the object's subtype.
		:param defaultExpression: Optional, the default value. Default: ``None``, no default value.
		:param documentation:     Optional, the documentation comment associated with this declaration.
		                          Default: ``None``, no documentation.
		:param parent:            Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifiers, subtype, defaultExpression, documentation, parent)
		ParameterInterfaceItemMixin.__init__(self)
		InterfaceItemWithModeMixin.__init__(self, mode)

	def Copy(self) -> Self:
		"""
		Create a copy of this variable parameter.

		The copy has no parent and no object vertex. Its subtype and default expression are copies of this item's
		subtype and default expression.

		:returns: The new variable parameter.
		"""
		defaultExpression = None if self._defaultExpression is None else self._defaultExpression.Copy()
		return self._ModelClass()(
			self._identifiers,
			self._mode,
			self._subtype.Copy(),
			defaultExpression,
			self._documentation
		)

	def _SplitInParent(self) -> tuple[Self, ...]:
		"""
		Split this variable parameter by the mutator of its parent (``SplitParameterItem()``).

		:returns: A tuple containing the variable parameters, one per identifier in list order, starting with this variable
		          parameter.
		"""
		return self._parent.SplitParameterItem(self)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this variable parameter, its subtype and its default expression with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitParameterVariableInterfaceItem(self)
		self._subtype.Visit(visitor)
		self._VisitDefaultExpression(visitor)
		visitor.DepartParameterVariableInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the variable parameter.

		**Format:** ``variable v : inout integer``

		:returns: Formatted variable parameter.
		"""
		return self._FormatInterfaceItem(self._mode)


@export
@abstractclass
class ParameterSignalInterfaceItem(Signal, ParameterInterfaceItemMixin):
	"""
	Represents a signal parameter of a subprogram.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure proc(signal sig : in bit);
	      --                    ^^^              <- Identifiers
	      --                          ^^         <- Mode
	      --                             ^^^     <- Subtype

	.. seealso::

	   * :class:`Parameter simple signal interface item <pyVHDLModel.Interface.ParameterSimpleSignalInterfaceItem>`
	   * :class:`Parameter view signal interface item <pyVHDLModel.Interface.ParameterViewSignalInterfaceItem>`
	"""

	_USABLE_IN_OWN_INTERFACE_LIST: ClassVar[bool] = False  #: Not usable by a name in its own interface list.

	def _SplitInParent(self) -> tuple[Self, ...]:
		"""
		Split this signal parameter by the mutator of its parent (``SplitParameterItem()``).

		:returns: A tuple containing the signal parameters, one per identifier in list order, starting with this signal
		          parameter.
		"""
		return self._parent.SplitParameterItem(self)


@export
class ParameterSimpleSignalInterfaceItem(
	ParameterSignalInterfaceItem,
	InterfaceItemWithModeMixin,
	WithSingleDeclarationsMixin
):
	"""
	Represents a signal parameter declared with a simple mode.

	The parameter's mode is available as :data:`Mode`, its subtype as :data:`Subtype`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure proc(signal sig : in bit);
	      --                    ^^^              <- Identifiers
	      --                          ^^         <- Mode
	      --                             ^^^     <- Subtype
	"""

	def __init__(
		self,
		identifiers: Iterable[str],
		mode: Mode,
		subtype: Symbol,
		defaultExpression: Nullable[ExpressionUnion] = None,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a signal parameter declared with a simple mode.

		:param identifiers:       A list of identifiers.
		:param mode:              The interface item's mode.
		:param subtype:           Reference to the object's subtype.
		:param defaultExpression: Optional, the default value. Default: ``None``, no default value.
		:param documentation:     Optional, the documentation comment associated with this declaration.
		                          Default: ``None``, no documentation.
		:param parent:            Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifiers, subtype, defaultExpression, documentation, parent)
		ParameterInterfaceItemMixin.__init__(self)
		InterfaceItemWithModeMixin.__init__(self, mode)

	def Copy(self) -> Self:
		"""
		Create a copy of this signal parameter.

		The copy has no parent and no object vertex. Its subtype and default expression are copies of this item's
		subtype and default expression.

		:returns: The new signal parameter.
		"""
		defaultExpression = None if self._defaultExpression is None else self._defaultExpression.Copy()
		return self._ModelClass()(
			self._identifiers,
			self._mode,
			self._subtype.Copy(),
			defaultExpression,
			self._documentation
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this signal parameter, its subtype and its default expression with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitParameterSimpleSignalInterfaceItem(self)
		self._subtype.Visit(visitor)
		self._VisitDefaultExpression(visitor)
		visitor.DepartParameterSimpleSignalInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the signal parameter.

		**Format:** ``signal s : in bit``

		:returns: Formatted signal parameter.
		"""
		return self._FormatInterfaceItem(self._mode)


@export
@abstractclass
class ParameterViewSignalInterfaceItem(
	ParameterSignalInterfaceItem,
	ModeViewIndicationMixin,
	WithSingleDeclarationsMixin
):
	"""
	Base-class of a signal parameter declared with a mode view (VHDL-2019).

	Instead of a mode, the parameter names a mode view (:data:`ModeViewIndication`) that assigns a mode to each element
	of its record type (:class:`ParameterRecordViewSignalInterfaceItem`), or to the elements of each element of its array
	type (:class:`ParameterArrayViewSignalInterfaceItem`). The subtype indication after ``of`` is the parameter's subtype
	(:data:`Subtype`).

	.. seealso::

	   * :class:`Mode view declaration <pyVHDLModel.Interface.ModeViewDeclaration>`
	   * :class:`Parameter declared with a simple mode <pyVHDLModel.Interface.ParameterSimpleSignalInterfaceItem>`
	"""

	def __init__(
		self,
		identifiers: Iterable[str],
		modeViewIndication: ModeViewSymbol,
		subtypeIndication: Nullable[SubtypeSymbol] = None,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a signal parameter declared with a mode view (VHDL-2019).

		:param identifiers:        A list of identifiers.
		:param modeViewIndication: Reference to the mode view applied to this parameter.
		:param subtypeIndication:  Optional, the subtype indication after ``of``. Default: ``None``, the subtype is the
		                           one of the mode view.
		:param documentation:      Optional, the documentation comment associated with this declaration.
		                           Default: ``None``, no documentation.
		:param parent:             Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises TypeError:         If parameter 'subtypeIndication' is not of type
		                           :class:`~pyVHDLModel.Symbol.SubtypeSymbol`.
		"""
		super().__init__(identifiers, subtypeIndication, None, documentation, parent)
		ParameterInterfaceItemMixin.__init__(self)
		ModeViewIndicationMixin.__init__(self, modeViewIndication)

		if subtypeIndication is not None and not isinstance(subtypeIndication, SubtypeSymbol):
			ex = TypeError("Parameter 'subtypeIndication' is not of type 'SubtypeSymbol'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(subtypeIndication)}'.")
			raise ex

	def Copy(self) -> Self:
		"""
		Create a copy of this signal parameter declared with a mode view.

		The copy has no parent and no object vertex. Its mode view indication and subtype indication are copies of this
		item's mode view indication and subtype indication.

		:returns: The new signal parameter declared with a mode view.
		"""
		subtypeIndication = None if self._subtype is None else self._subtype.Copy()
		return self._ModelClass()(
			self._identifiers,
			self._modeViewIndication.Copy(),
			subtypeIndication,
			self._documentation
		)

	def ResolveReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Resolve the subtype indication of this parameter, if given, then its mode view name.

		The mode view name is resolved at this parameter (:meth:`DeclarativeRegionMixin.ResolveModeView
		<pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveModeView>`).

		:param designUnit:                     The design unit containing this declaration.
		:param region:                         The declarative region declaring this declaration.
		:raises UnhandledCriticalWarningError: If the subtype indication can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the mode view name can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedModeViewWarning`.
		"""
		super().ResolveReferences(designUnit, region)

		region.ResolveModeView(self, self._modeViewIndication)

	def ResetReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Reset the references of this parameter's subtype indication and mode view name.

		:param designUnit: The design unit containing this declaration.
		:param region:     The declarative region declaring this declaration.
		"""
		super().ResetReferences(designUnit, region)

		symbol =            self._modeViewIndication
		symbol._reference = None
		symbol._name.ResetKinds()

	def MapReferences(self, original: ParameterViewSignalInterfaceItem, instance: PackageInstantiation) -> None:
		"""
		Set the references of this copy's subtype indication and mode view name to what those of its original denote in a
		package instantiation.

		:param original: The parameter this parameter is a copy of.
		:param instance: The package instantiation owning the copy.
		"""
		super().MapReferences(original, instance)

		symbol = self._modeViewIndication
		if (reference := original._modeViewIndication._reference) is None:
			symbol._reference = None
		else:
			symbol._reference = instance.MapToInstance(reference)

	@readonly
	def EffectiveSubtype(self) -> Nullable[Symbol]:
		"""
		Read-only property to return the subtype of this parameter: its subtype indication, or without one, the subtype of
		the mode view.

		:returns: The subtype, or ``None`` if there is no subtype indication, and the mode view name isn't resolved.
		"""
		return self._SubtypeOfModeView()

	def DenoteBy(
		self,
		name:   Name,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the model entity a name denoting this parameter denotes, as a part of a type mark: this parameter.

		Without a subtype indication after ``of``, the subtype of the parameter, e.g. of ``s'subtype``, is the
		subtype of the mode view (IEEE Std 1076-2019, 6.5.2).

		:param name:                           The name denoting this declaration, a part of the type mark.
		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              This parameter, or ``None`` if a name can't denote it here, or its subtype is
		                                       the one of an unresolved mode view (reported as a warning).
		:raises UnhandledCriticalWarningError: If the parameter is used in its own interface list, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the parameter has no subtype indication, the mode view name isn't
		                                       resolved, and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		"""
		if (entity := super().DenoteBy(name, region, place, symbol)) is not None and self.EffectiveSubtype is None:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{name!s}' of type mark '{symbol._name!s}' is declared with mode view "
				f"'{self._modeViewIndication._name!s}', which isn't resolved.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
			return None

		return entity


@export
class ParameterRecordViewSignalInterfaceItem(ParameterViewSignalInterfaceItem):
	"""
	Represents a signal parameter declared with a record mode view indication (VHDL-2019).

	The mode view (:data:`ModeViewIndication`) assigns a mode to each element of the parameter's record type. The subtype
	indication after ``of`` is optional (:data:`Subtype`).

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure proc(signal sig : view MasterView);
	      --                    ^^^                       <- Identifiers
	      --                               ^^^^^^^^^^     <- ModeViewIndication

	      procedure proc(signal sig : view MasterView of Bus);
	      --                               ^^^^^^^^^^            <- ModeViewIndication
	      --                                             ^^^     <- Subtype

	.. seealso::

	   * :class:`Parameter declared with an array mode view indication
	     <pyVHDLModel.Interface.ParameterArrayViewSignalInterfaceItem>`
	"""

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this signal parameter, its mode view indication and its subtype indication (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitParameterRecordViewSignalInterfaceItem(self)
		self._modeViewIndication.Visit(visitor)
		self._VisitSubtypeIndication(visitor)
		visitor.DepartParameterRecordViewSignalInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the signal parameter declared with a record mode view indication.

		**Format:** ``signal s : view myView``, ``signal s : view myView of myRecord``

		:returns: Formatted signal parameter declared with a record mode view indication.
		"""
		return self._FormatModeViewInterfaceItem(str(self._modeViewIndication))


@export
class ParameterArrayViewSignalInterfaceItem(ParameterViewSignalInterfaceItem):
	"""
	Represents a signal parameter declared with an array mode view indication (VHDL-2019).

	The mode view (:data:`ModeViewIndication`) assigns a mode to the elements of each element of the parameter's array
	type (:data:`Subtype`).

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure proc(signal sig : view (MasterView) of Buses);
	      --                                ^^^^^^^^^^               <- ModeViewIndication
	      --                                               ^^^^^     <- Subtype

	.. seealso::

	   * :class:`Parameter declared with a record mode view indication
	     <pyVHDLModel.Interface.ParameterRecordViewSignalInterfaceItem>`
	"""

	def __init__(
		self,
		identifiers: Iterable[str],
		modeViewIndication: ModeViewSymbol,
		subtypeIndication: SubtypeSymbol,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a signal parameter declared with an array mode view indication (VHDL-2019).

		:param identifiers:        A list of identifiers.
		:param modeViewIndication: Reference to the mode view applied to each element of this parameter.
		:param subtypeIndication:  The subtype indication after ``of``.
		:param documentation:      Optional, the documentation comment associated with this declaration.
		                           Default: ``None``, no documentation.
		:param parent:             Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError:        If parameter 'subtypeIndication' is ``None``.
		:raises TypeError:         If parameter 'subtypeIndication' is not of type
		                           :class:`~pyVHDLModel.Symbol.SubtypeSymbol`.
		"""
		super().__init__(identifiers, modeViewIndication, subtypeIndication, documentation, parent)

		if subtypeIndication is None:
			ex = ValueError("Parameter 'subtypeIndication' is None.")
			ex.add_note("An array mode view indication requires a subtype indication: 'view (V) of T'.")
			raise ex

	def Copy(self) -> Self:
		"""
		Create a copy of this signal parameter declared with an array mode view indication.

		The copy has no parent and no object vertex. Its mode view indication and subtype indication are copies of this
		item's mode view indication and subtype indication.

		:returns: The new signal parameter declared with an array mode view indication.
		"""
		return self._ModelClass()(
			self._identifiers,
			self._modeViewIndication.Copy(),
			self._subtype.Copy(),
			self._documentation
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this signal parameter, its mode view indication enclosed in parentheses and its subtype indication with a
		visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitParameterArrayViewSignalInterfaceItem(self)
		visitor.VisitLeftParenthesis(self)
		self._modeViewIndication.Visit(visitor)
		visitor.VisitRightParenthesis(self)
		self._VisitSubtypeIndication(visitor)
		visitor.DepartParameterArrayViewSignalInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the signal parameter declared with an array mode view indication.

		**Format:** ``signal s : view (myView) of myRecords``

		:returns: Formatted signal parameter declared with an array mode view indication.
		"""
		return self._FormatModeViewInterfaceItem(f"({self._modeViewIndication})")


@export
class ParameterFileInterfaceItem(File, ParameterInterfaceItemMixin, WithSingleDeclarationsMixin):
	"""
	Represents a file parameter of a subprogram.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure proc(file fil : text_file);
	      --                  ^^^                 <- Identifiers
	      --                        ^^^^^^^^^     <- Subtype
	"""

	_USABLE_IN_OWN_INTERFACE_LIST: ClassVar[bool] = False  #: Not usable by a name in its own interface list.

	def __init__(
		self,
		identifiers: Iterable[str],
		subtype: Symbol,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a file parameter of a subprogram.

		:param identifiers:   A list of identifiers.
		:param subtype:       Reference to the object's subtype.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifiers, subtype, documentation, parent)
		ParameterInterfaceItemMixin.__init__(self)

	def Copy(self) -> Self:
		"""
		Create a copy of this file parameter.

		The copy has no parent and no object vertex. Its subtype is a copy of this item's subtype.

		:returns: The new file parameter.
		"""
		return self._ModelClass()(self._identifiers, self._subtype.Copy(), self._documentation)

	def _SplitInParent(self) -> tuple[Self, ...]:
		"""
		Split this file parameter by the mutator of its parent (``SplitParameterItem()``).

		:returns: A tuple containing the file parameters, one per identifier in list order, starting with this file
		          parameter.
		"""
		return self._parent.SplitParameterItem(self)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this file parameter and its subtype with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitParameterFileInterfaceItem(self)
		self._subtype.Visit(visitor)
		visitor.DepartParameterFileInterfaceItem(self)

	def __str__(self) -> str:
		"""
		Formats the file parameter.

		**Format:** ``file f : text``

		:returns: Formatted file parameter.
		"""
		return self._FormatInterfaceItem()


@export
class SingleDeclarationMixin(metaclass=ExtendedType, mixin=True, expects=("_parent", )):
	"""
	A mixin-class for one identifier of a declaration with an identifier list.

	A declaration may declare several identifiers sharing one specification (``a, b : in bit``). IEEE Std 1076 defines it
	as equivalent to a sequence of single declarations, one per identifier, in list order. A single declaration
	represents one of them: it has its own identifier and its position in the identifier list, and it accesses the
	specification of its declaration, which is its parent. The declaration creates its single declarations on first
	access of :data:`~pyVHDLModel.Interface.WithSingleDeclarationsMixin.SingleDeclarations` and keeps them; they aren't
	part of the model's declarations.

	.. seealso::

	   :class:`~pyVHDLModel.Interface.SingleGenericDeclarationMixin`
	      |rarr| A single declaration of a generic.
	   :class:`~pyVHDLModel.Interface.SinglePortDeclarationMixin`
	      |rarr| A single declaration of a port.
	   :class:`~pyVHDLModel.Interface.SingleParameterDeclarationMixin`
	      |rarr| A single declaration of a parameter.
	"""

	_DECLARATION_TYPE: ClassVar[type]  #: Accepted type of the declaration.

	_identifier:           str  #: The identifier.
	_normalizedIdentifier: str  #: The normalized (lower case) identifier.
	_position:             int  #: The identifier's position in the declaration's identifier list.

	def __init__(self, identifier: str, normalizedIdentifier: str, position: int) -> None:
		"""
		Initializes a single declaration of one identifier of its parent declaration.

		The declaration creates its single declarations (:data:`WithSingleDeclarationsMixin.SingleDeclarations`) and
		passes each identifier as declared, normalized and with its position.

		:param identifier:           The identifier, as declared.
		:param normalizedIdentifier: The normalized (lower case) identifier.
		:param position:             The identifier's position in the declaration's identifier list.
		:raises ValueError:          If parameter 'parent' is None.
		:raises TypeError:           If parameter 'parent' is not of the declaration type this class accepts.
		"""
		if self._parent is None:
			raise ValueError("Parameter 'parent' is None.")
		elif not isinstance(self._parent, self._DECLARATION_TYPE):
			ex = TypeError(f"Parameter 'parent' is not of type '{self._DECLARATION_TYPE.__name__}'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(self._parent)}'.")
			raise ex

		self._identifier =           identifier
		self._normalizedIdentifier = normalizedIdentifier
		self._position =             position

	@readonly
	def Identifier(self) -> str:
		"""
		Read-only property to access the identifier (:attr:`_identifier`).

		:returns: The identifier, as declared.
		"""
		return self._identifier

	@readonly
	def NormalizedIdentifier(self) -> str:
		"""
		Read-only property to access the normalized identifier (:attr:`_normalizedIdentifier`).

		.. seealso::

		   * :term:`Normalized`

		:returns: The normalized (lower case) identifier.
		"""
		return self._normalizedIdentifier

	@readonly
	def Position(self) -> int:
		"""
		Read-only property to access the identifier's position in the declaration's identifier list (:attr:`_position`).

		:returns: The zero-based position of the identifier.
		"""
		return self._position

	@readonly
	def Declaration(self) -> MultipleNamedEntityMixin:
		"""
		Read-only property to access the declaration, which is the single declaration's parent
		(:attr:`~pyVHDLModel.Base.ModelEntity._parent`).

		:returns: The declaration with the identifier list.
		"""
		return self._parent

	@readonly
	def Subtype(self) -> Nullable[Symbol]:
		"""
		Read-only property to access the subtype of the declaration.

		:returns: The declaration's subtype, or ``None`` if not set (a declaration with a mode view without subtype
		          indication).
		"""
		return self._parent._subtype

	@readonly
	def EffectiveSubtype(self) -> Nullable[Symbol]:
		"""
		Read-only property to access the effective subtype of the declaration.

		.. seealso::

		   :attr:`Obj.EffectiveSubtype <pyVHDLModel.Object.Obj.EffectiveSubtype>`
		      |rarr| The subtype of an object.

		:returns: The declaration's subtype, or ``None`` if there is no subtype indication, and the mode view name isn't
		          resolved.
		"""
		return self._parent.EffectiveSubtype

	@readonly
	def Documentation(self) -> Nullable[str]:
		"""
		Read-only property to access the documentation of the declaration.

		:returns: The declaration's documentation, or ``None`` if it has none.
		"""
		return self._parent._documentation

	def __str__(self) -> str:
		"""
		Formats the single declaration as its identifier.

		**Format:** ``a``

		:returns: The identifier.
		"""
		return self._identifier


@export
class SingleDeclarationWithModeMixin(metaclass=ExtendedType, mixin=True, expects=("_parent", )):
	"""
	A mixin-class for single declarations of a declaration with a mode.

	The mode of the declaration is available as :data:`Mode`.
	"""

	@readonly
	def Mode(self) -> Mode:
		"""
		Read-only property to access the mode of the declaration.

		:returns: The declaration's mode.
		"""
		return self._parent._mode


@export
class SingleDeclarationWithDefaultExpressionMixin(metaclass=ExtendedType, mixin=True, expects=("_parent", )):
	"""
	A mixin-class for single declarations of a declaration with an optional default expression.

	The default expression of the declaration is available as :data:`DefaultExpression`.
	"""

	@readonly
	def DefaultExpression(self) -> Nullable[ExpressionUnion]:
		"""
		Read-only property to access the default expression of the declaration.

		:returns: The declaration's default expression, or ``None`` if none was given.
		"""
		return self._parent._defaultExpression


@export
class SingleGenericDeclarationMixin(SingleDeclarationMixin, mixin=True):
	"""
	A mixin-class for single declarations of a generic.

	Only a generic constant has an identifier list. A generic type, subprogram or package declares exactly one
	identifier.

	.. seealso::

	   :class:`~pyVHDLModel.Interface.SingleGenericConstantDeclaration`
	      |rarr| One identifier of a generic constant.
	"""


@export
class SinglePortDeclarationMixin(SingleDeclarationMixin, mixin=True):
	"""
	A mixin-class for single declarations of a port.

	.. seealso::

	   :class:`~pyVHDLModel.Interface.SinglePortSimpleSignalDeclaration`
	      |rarr| One identifier of a port with a mode.
	   :class:`~pyVHDLModel.Interface.SinglePortViewSignalDeclaration`
	      |rarr| One identifier of a port with a mode view.
	"""


@export
class SingleParameterDeclarationMixin(SingleDeclarationMixin, mixin=True):
	"""
	A mixin-class for single declarations of a parameter.

	.. seealso::

	   :class:`~pyVHDLModel.Interface.SingleParameterConstantDeclaration`
	      |rarr| One identifier of a constant parameter.
	   :class:`~pyVHDLModel.Interface.SingleParameterVariableDeclaration`
	      |rarr| One identifier of a variable parameter.
	   :class:`~pyVHDLModel.Interface.SingleParameterSimpleSignalDeclaration`
	      |rarr| One identifier of a signal parameter with a mode.
	   :class:`~pyVHDLModel.Interface.SingleParameterViewSignalDeclaration`
	      |rarr| One identifier of a signal parameter with a mode view.
	   :class:`~pyVHDLModel.Interface.SingleParameterFileDeclaration`
	      |rarr| One identifier of a file parameter.
	"""


@export
class SingleGenericConstantDeclaration(
	ModelEntity,
	SingleGenericDeclarationMixin,
	SingleDeclarationWithModeMixin,
	SingleDeclarationWithDefaultExpressionMixin
):
	"""
	Represents one identifier of a generic constant.

	.. admonition:: Example

	   .. code-block:: VHDL

	      generic (WIDTH, DEPTH : positive := 8);
	      --       ^^^^^                         <- first single declaration
	      --              ^^^^^                  <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = GenericConstantInterfaceItem  #: Accepted type of the declaration.

	def __init__(
		self,
		identifier: str,
		normalizedIdentifier: str,
		position: int,
		*,
		parent: GenericConstantInterfaceItem
	) -> None:
		"""
		Initializes a single declaration of one identifier of a generic constant.

		:param identifier:           The identifier, as declared.
		:param normalizedIdentifier: The normalized (lower case) identifier.
		:param position:             The identifier's position in the identifier list of ``parent``.
		:param parent:               The generic constant declaring the identifier.
		:raises ValueError:          If parameter 'parent' is None.
		:raises TypeError:           If parameter 'parent' is not of type :class:`GenericConstantInterfaceItem`.
		"""
		super().__init__(parent)
		SingleGenericDeclarationMixin.__init__(self, identifier, normalizedIdentifier, position)


GenericConstantInterfaceItem._SINGLE_DECLARATION = SingleGenericConstantDeclaration


@export
class SinglePortSimpleSignalDeclaration(
	ModelEntity,
	SinglePortDeclarationMixin,
	SingleDeclarationWithModeMixin,
	SingleDeclarationWithDefaultExpressionMixin
):
	"""
	Represents one identifier of a port with a mode.

	.. admonition:: Example

	   .. code-block:: VHDL

	      port (a, b : in bit);
	      --    ^                <- first single declaration
	      --       ^             <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = PortSimpleSignalInterfaceItem  #: Accepted type of the declaration.

	def __init__(
		self,
		identifier: str,
		normalizedIdentifier: str,
		position: int,
		*,
		parent: PortSimpleSignalInterfaceItem
	) -> None:
		"""
		Initializes a single declaration of one identifier of a port with a mode.

		:param identifier:           The identifier, as declared.
		:param normalizedIdentifier: The normalized (lower case) identifier.
		:param position:             The identifier's position in the identifier list of ``parent``.
		:param parent:               The port declaring the identifier.
		:raises ValueError:          If parameter 'parent' is None.
		:raises TypeError:           If parameter 'parent' is not of type :class:`PortSimpleSignalInterfaceItem`.
		"""
		super().__init__(parent)
		SinglePortDeclarationMixin.__init__(self, identifier, normalizedIdentifier, position)


PortSimpleSignalInterfaceItem._SINGLE_DECLARATION = SinglePortSimpleSignalDeclaration


@export
@abstractclass
class SinglePortViewSignalDeclaration(
	ModelEntity,
	SinglePortDeclarationMixin,
	SingleDeclarationWithDefaultExpressionMixin
):
	"""
	Base-class of one identifier of a port with a mode view.

	.. seealso::

	   * :class:`One identifier of a port with a record mode view indication
	     <pyVHDLModel.Interface.SinglePortRecordViewSignalDeclaration>`
	   * :class:`One identifier of a port with an array mode view indication
	     <pyVHDLModel.Interface.SinglePortArrayViewSignalDeclaration>`
	"""

	def __init__(
		self,
		identifier: str,
		normalizedIdentifier: str,
		position: int,
		*,
		parent: PortViewSignalInterfaceItem
	) -> None:
		"""
		Initializes a single declaration of one identifier of a port with a mode view.

		:param identifier:           The identifier, as declared.
		:param normalizedIdentifier: The normalized (lower case) identifier.
		:param position:             The identifier's position in the identifier list of ``parent``.
		:param parent:               The port declaring the identifier.
		:raises ValueError:          If parameter 'parent' is None.
		:raises TypeError:           If parameter 'parent' is not of the port type this class accepts
		                             (:attr:`~pyVHDLModel.Interface.SingleDeclarationMixin._DECLARATION_TYPE`).
		"""
		super().__init__(parent)
		SinglePortDeclarationMixin.__init__(self, identifier, normalizedIdentifier, position)

	@readonly
	def ModeViewIndication(self) -> ModeViewSymbol:
		"""
		Read-only property to access the mode view indication of the declaration.

		:returns: The declaration's mode view indication.
		"""
		return self._parent._modeViewIndication


@export
class SinglePortRecordViewSignalDeclaration(SinglePortViewSignalDeclaration):
	"""
	Represents one identifier of a port with a record mode view indication.

	.. admonition:: Example

	   .. code-block:: VHDL

	      port (a, b : view axi_slave);
	      --    ^                        <- first single declaration
	      --       ^                     <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = PortRecordViewSignalInterfaceItem  #: Accepted type of the declaration.


@export
class SinglePortArrayViewSignalDeclaration(SinglePortViewSignalDeclaration):
	"""
	Represents one identifier of a port with an array mode view indication.

	.. admonition:: Example

	   .. code-block:: VHDL

	      port (a, b : view (axi_slave) of axi_buses);
	      --    ^                                       <- first single declaration
	      --       ^                                    <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = PortArrayViewSignalInterfaceItem  #: Accepted type of the declaration.


PortRecordViewSignalInterfaceItem._SINGLE_DECLARATION = SinglePortRecordViewSignalDeclaration
PortArrayViewSignalInterfaceItem._SINGLE_DECLARATION =  SinglePortArrayViewSignalDeclaration


@export
class SingleParameterConstantDeclaration(
	ModelEntity,
	SingleParameterDeclarationMixin,
	SingleDeclarationWithModeMixin,
	SingleDeclarationWithDefaultExpressionMixin
):
	"""
	Represents one identifier of a constant parameter.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure p(constant a, b : in integer);
	      --                   ^                    <- first single declaration
	      --                      ^                 <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = ParameterConstantInterfaceItem  #: Accepted type of the declaration.

	def __init__(
		self,
		identifier: str,
		normalizedIdentifier: str,
		position: int,
		*,
		parent: ParameterConstantInterfaceItem
	) -> None:
		"""
		Initializes a single declaration of one identifier of a constant parameter.

		:param identifier:           The identifier, as declared.
		:param normalizedIdentifier: The normalized (lower case) identifier.
		:param position:             The identifier's position in the identifier list of ``parent``.
		:param parent:               The parameter declaring the identifier.
		:raises ValueError:          If parameter 'parent' is None.
		:raises TypeError:           If parameter 'parent' is not of type :class:`ParameterConstantInterfaceItem`.
		"""
		super().__init__(parent)
		SingleParameterDeclarationMixin.__init__(self, identifier, normalizedIdentifier, position)


ParameterConstantInterfaceItem._SINGLE_DECLARATION = SingleParameterConstantDeclaration


@export
class SingleParameterVariableDeclaration(
	ModelEntity,
	SingleParameterDeclarationMixin,
	SingleDeclarationWithModeMixin,
	SingleDeclarationWithDefaultExpressionMixin
):
	"""
	Represents one identifier of a variable parameter.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure p(variable a, b : inout integer);
	      --                   ^                       <- first single declaration
	      --                      ^                    <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = ParameterVariableInterfaceItem  #: Accepted type of the declaration.

	def __init__(
		self,
		identifier: str,
		normalizedIdentifier: str,
		position: int,
		*,
		parent: ParameterVariableInterfaceItem
	) -> None:
		"""
		Initializes a single declaration of one identifier of a variable parameter.

		:param identifier:           The identifier, as declared.
		:param normalizedIdentifier: The normalized (lower case) identifier.
		:param position:             The identifier's position in the identifier list of ``parent``.
		:param parent:               The parameter declaring the identifier.
		:raises ValueError:          If parameter 'parent' is None.
		:raises TypeError:           If parameter 'parent' is not of type :class:`ParameterVariableInterfaceItem`.
		"""
		super().__init__(parent)
		SingleParameterDeclarationMixin.__init__(self, identifier, normalizedIdentifier, position)


ParameterVariableInterfaceItem._SINGLE_DECLARATION = SingleParameterVariableDeclaration


@export
class SingleParameterSimpleSignalDeclaration(
	ModelEntity,
	SingleParameterDeclarationMixin,
	SingleDeclarationWithModeMixin,
	SingleDeclarationWithDefaultExpressionMixin
):
	"""
	Represents one identifier of a signal parameter with a mode.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure p(signal a, b : in bit);
	      --                 ^                <- first single declaration
	      --                    ^             <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = ParameterSimpleSignalInterfaceItem  #: Accepted type of the declaration.

	def __init__(
		self,
		identifier: str,
		normalizedIdentifier: str,
		position: int,
		*,
		parent: ParameterSimpleSignalInterfaceItem
	) -> None:
		"""
		Initializes a single declaration of one identifier of a signal parameter with a mode.

		:param identifier:           The identifier, as declared.
		:param normalizedIdentifier: The normalized (lower case) identifier.
		:param position:             The identifier's position in the identifier list of ``parent``.
		:param parent:               The parameter declaring the identifier.
		:raises ValueError:          If parameter 'parent' is None.
		:raises TypeError:           If parameter 'parent' is not of type :class:`ParameterSimpleSignalInterfaceItem`.
		"""
		super().__init__(parent)
		SingleParameterDeclarationMixin.__init__(self, identifier, normalizedIdentifier, position)


ParameterSimpleSignalInterfaceItem._SINGLE_DECLARATION = SingleParameterSimpleSignalDeclaration


@export
@abstractclass
class SingleParameterViewSignalDeclaration(
	ModelEntity,
	SingleParameterDeclarationMixin,
	SingleDeclarationWithDefaultExpressionMixin
):
	"""
	Base-class of one identifier of a signal parameter with a mode view.

	.. seealso::

	   * :class:`One identifier of a signal parameter with a record mode view indication
	     <pyVHDLModel.Interface.SingleParameterRecordViewSignalDeclaration>`
	   * :class:`One identifier of a signal parameter with an array mode view indication
	     <pyVHDLModel.Interface.SingleParameterArrayViewSignalDeclaration>`
	"""

	def __init__(
		self,
		identifier: str,
		normalizedIdentifier: str,
		position: int,
		*,
		parent: ParameterViewSignalInterfaceItem
	) -> None:
		"""
		Initializes a single declaration of one identifier of a signal parameter with a mode view.

		:param identifier:           The identifier, as declared.
		:param normalizedIdentifier: The normalized (lower case) identifier.
		:param position:             The identifier's position in the identifier list of ``parent``.
		:param parent:               The parameter declaring the identifier.
		:raises ValueError:          If parameter 'parent' is None.
		:raises TypeError:           If parameter 'parent' is not of the parameter type this class accepts
		                             (:attr:`~pyVHDLModel.Interface.SingleDeclarationMixin._DECLARATION_TYPE`).
		"""
		super().__init__(parent)
		SingleParameterDeclarationMixin.__init__(self, identifier, normalizedIdentifier, position)

	@readonly
	def ModeViewIndication(self) -> ModeViewSymbol:
		"""
		Read-only property to access the mode view indication of the declaration.

		:returns: The declaration's mode view indication.
		"""
		return self._parent._modeViewIndication


@export
class SingleParameterRecordViewSignalDeclaration(SingleParameterViewSignalDeclaration):
	"""
	Represents one identifier of a signal parameter with a record mode view indication.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure p(signal a, b : view axi_slave);
	      --                 ^                        <- first single declaration
	      --                    ^                     <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = ParameterRecordViewSignalInterfaceItem  #: Accepted type of the declaration.


@export
class SingleParameterArrayViewSignalDeclaration(SingleParameterViewSignalDeclaration):
	"""
	Represents one identifier of a signal parameter with an array mode view indication.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure p(signal a, b : view (axi_slave) of axi_buses);
	      --                 ^                                       <- first single declaration
	      --                    ^                                    <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = ParameterArrayViewSignalInterfaceItem  #: Accepted type of the declaration.


ParameterRecordViewSignalInterfaceItem._SINGLE_DECLARATION = SingleParameterRecordViewSignalDeclaration
ParameterArrayViewSignalInterfaceItem._SINGLE_DECLARATION =  SingleParameterArrayViewSignalDeclaration


@export
class SingleParameterFileDeclaration(ModelEntity, SingleParameterDeclarationMixin):
	"""
	Represents one identifier of a file parameter.

	.. admonition:: Example

	   .. code-block:: VHDL

	      procedure p(file a, b : text);
	      --               ^              <- first single declaration
	      --                  ^           <- second single declaration
	"""

	_DECLARATION_TYPE: ClassVar[type] = ParameterFileInterfaceItem  #: Accepted type of the declaration.

	def __init__(
		self,
		identifier: str,
		normalizedIdentifier: str,
		position: int,
		*,
		parent: ParameterFileInterfaceItem
	) -> None:
		"""
		Initializes a single declaration of one identifier of a file parameter.

		:param identifier:           The identifier, as declared.
		:param normalizedIdentifier: The normalized (lower case) identifier.
		:param position:             The identifier's position in the identifier list of ``parent``.
		:param parent:               The parameter declaring the identifier.
		:raises ValueError:          If parameter 'parent' is None.
		:raises TypeError:           If parameter 'parent' is not of type :class:`ParameterFileInterfaceItem`.
		"""
		super().__init__(parent)
		SingleParameterDeclarationMixin.__init__(self, identifier, normalizedIdentifier, position)


ParameterFileInterfaceItem._SINGLE_DECLARATION = SingleParameterFileDeclaration


@export
class InterfaceGroup(ModelEntity, OptionallyNamedEntityMixin, DocumentedEntityMixin):
	"""
	Represents a group of interface items of a language construct.

	VHDL has no syntax for interface groups: a group structures and documents the interface items of a language
	construct, e.g. the ports of one bus interface. A group is a non-owning view: it lists interface items in declaration
	order, while each item's parent stays the language construct. The group's parent is the language construct too.

	The groups of a language construct partition its interface items of one kind: concatenated in order, the groups list
	every item exactly once, in declaration order. A run of items without a named group forms an unnamed group (its
	:data:`Identifier` is ``None``). Each item refers to its group by
	:data:`~pyVHDLModel.Interface.InterfaceItemMixin.Group`.

	.. seealso::

	   * :class:`Generic group <pyVHDLModel.Interface.GenericGroup>`
	   * :class:`Port group <pyVHDLModel.Interface.PortGroup>`
	   * :class:`Parameter group <pyVHDLModel.Interface.ParameterGroup>`
	"""
	def __init__(
		self,
		name:          Nullable[str] = None,
		documentation: Nullable[str] = None,
		parent:        Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a group of interface items.

		:param name:          Optional, the group's name. Default: ``None``, an unnamed group.
		:param documentation: Optional, the documentation comment associated with this group. Default: ``None``.
		:param parent:        Optional, the language construct of the grouped interface items. Default: ``None``.
		"""
		super().__init__(parent)
		OptionallyNamedEntityMixin.__init__(self, name)
		DocumentedEntityMixin.__init__(self, documentation)


@export
class GenericGroup(InterfaceGroup):
	"""
	Represents a group of generics of a language construct.

	A generic group is a non-owning view: it lists generics (:data:`GenericItems`) of a language construct, e.g. an
	entity, in declaration order, while the generics' parent stays the language construct. The generic groups of a
	language construct partition its generic clause (:data:`~pyVHDLModel.Regions.WithGenericsMixin.GenericGroups`):
	concatenated in order, they list every generic exactly once, in declaration order.

	.. seealso::

	   * :class:`Port group <pyVHDLModel.Interface.PortGroup>`
	   * :class:`Parameter group <pyVHDLModel.Interface.ParameterGroup>`
	"""
	_genericItems: list[GenericInterfaceItemMixin]  #: List of the grouped generics, in declaration order.

	def __init__(
		self,
		genericItems:  Iterable[GenericInterfaceItemMixin],
		name:          Nullable[str] = None,
		documentation: Nullable[str] = None,
		parent:        Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a generic group.

		The generics are recorded, but not changed: the language construct accepting the group sets the group's parent
		and each generic's :data:`~pyVHDLModel.Interface.InterfaceItemMixin.Group`.

		:param genericItems:  List of the grouped generics, in declaration order.
		:param name:          Optional, the group's name. Default: ``None``, an unnamed group.
		:param documentation: Optional, the documentation comment associated with this group. Default: ``None``.
		:param parent:        Optional, the language construct of the grouped generics. Default: ``None``.
		:raises ValueError:   If parameter 'genericItems' is ``None``.
		:raises TypeError:    If parameter 'genericItems' is not iterable.
		:raises TypeError:    If an element of parameter 'genericItems' is not of type
		                      :class:`~pyVHDLModel.Interface.GenericInterfaceItemMixin`.
		:raises ValueError:   If an element of parameter 'genericItems' is in a generic group of a language construct.
		:raises ValueError:   If parameter 'genericItems' is empty.
		"""
		super().__init__(name, documentation, parent)

		if genericItems is None:
			raise ValueError("Parameter 'genericItems' is None.")
		elif not isinstance(genericItems, Iterable):
			ex = TypeError("Parameter 'genericItems' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(genericItems)}'.")
			raise ex

		self._genericItems = genericItemList = []
		for item in genericItems:
			if not isinstance(item, GenericInterfaceItemMixin):
				ex = TypeError("Element of parameter 'genericItems' is not of type 'GenericInterfaceItemMixin'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
				raise ex
			elif item._group is not None:
				ex = ValueError("Element of parameter 'genericItems' is in a generic group of a language construct.")
				ex.add_note(f"Got generic '{', '.join(item.Identifiers)}' of {getTypeName(item._parent)}.")
				raise ex

			genericItemList.append(item)

		if len(genericItemList) == 0:
			raise ValueError("Parameter 'genericItems' is empty.")

	@readonly
	def GenericItems(self) -> list[GenericInterfaceItemMixin]:
		"""
		Read-only property to access the grouped generics (:attr:`_genericItems`).

		:returns: List of generics, in declaration order.
		"""
		return self._genericItems

	def __len__(self) -> int:
		"""
		Returns the number of generics in this group.

		:returns: Number of generics.
		"""
		return len(self._genericItems)

	def __iter__(self) -> Iterator[GenericInterfaceItemMixin]:
		"""
		Iterates the generics in this group.

		:returns: An iterator over the group's generics.
		"""
		return iter(self._genericItems)

	def __str__(self) -> str:
		"""
		Formats the generic group.

		**Format:** ``GenericGroup: myGroup (2): WIDTH, DEPTH``

		:returns: Formatted generic group.
		"""
		names = ", ".join(name for item in self._genericItems for name in item.Identifiers)
		return f"GenericGroup: {self._identifier} ({len(self._genericItems)}): {names}"


@export
class PortGroup(InterfaceGroup):
	"""
	Represents a group of ports of a language construct.

	A port group is a non-owning view: it lists ports (:data:`PortItems`) of a language construct, e.g. an entity, in
	declaration order, while the ports' parent stays the language construct. The port groups of a language construct
	partition its port clause (:data:`~pyVHDLModel.Regions.WithPortsMixin.PortGroups`): concatenated in order, they
	list every port exactly once, in declaration order.

	.. seealso::

	   * :class:`Generic group <pyVHDLModel.Interface.GenericGroup>`
	   * :class:`Parameter group <pyVHDLModel.Interface.ParameterGroup>`
	"""
	_portItems: list[PortSignalInterfaceItem]  #: List of the grouped ports, in declaration order.

	def __init__(
		self,
		portItems:     Iterable[PortSignalInterfaceItem],
		name:          Nullable[str] = None,
		documentation: Nullable[str] = None,
		parent:        Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a port group.

		The ports are recorded, but not changed: the language construct accepting the group sets the group's parent and
		each port's :data:`~pyVHDLModel.Interface.InterfaceItemMixin.Group`.

		:param portItems:     List of the grouped ports, in declaration order.
		:param name:          Optional, the group's name. Default: ``None``, an unnamed group.
		:param documentation: Optional, the documentation comment associated with this group. Default: ``None``.
		:param parent:        Optional, the language construct of the grouped ports. Default: ``None``.
		:raises ValueError:   If parameter 'portItems' is ``None``.
		:raises TypeError:    If parameter 'portItems' is not iterable.
		:raises TypeError:    If an element of parameter 'portItems' is not of type
		                      :class:`~pyVHDLModel.Interface.PortSignalInterfaceItem`.
		:raises ValueError:   If an element of parameter 'portItems' is in a port group of a language construct.
		:raises ValueError:   If parameter 'portItems' is empty.
		"""
		super().__init__(name, documentation, parent)

		if portItems is None:
			raise ValueError("Parameter 'portItems' is None.")
		elif not isinstance(portItems, Iterable):
			ex = TypeError("Parameter 'portItems' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(portItems)}'.")
			raise ex

		self._portItems = portItemList = []
		for item in portItems:
			if not isinstance(item, PortSignalInterfaceItem):
				ex = TypeError("Element of parameter 'portItems' is not of type 'PortSignalInterfaceItem'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
				raise ex
			elif item._group is not None:
				ex = ValueError("Element of parameter 'portItems' is in a port group of a language construct.")
				ex.add_note(f"Got port '{', '.join(item._identifiers)}' of {getTypeName(item._parent)}.")
				raise ex

			portItemList.append(item)

		if len(portItemList) == 0:
			raise ValueError("Parameter 'portItems' is empty.")

	@readonly
	def PortItems(self) -> list[PortSignalInterfaceItem]:
		"""
		Read-only property to access the grouped ports (:attr:`_portItems`).

		:returns: List of ports, in declaration order.
		"""
		return self._portItems

	def __len__(self) -> int:
		"""
		Returns the number of ports in this group.

		:returns: Number of ports.
		"""
		return len(self._portItems)

	def __iter__(self) -> Iterator[PortSignalInterfaceItem]:
		"""
		Iterates the ports in this group.

		:returns: An iterator over the group's ports.
		"""
		return iter(self._portItems)

	def __str__(self) -> str:
		"""
		Formats the port group.

		**Format:** ``PortGroup: myGroup (2): clock, reset``

		:returns: Formatted port group.
		"""
		names = ", ".join(name for item in self._portItems for name in item.Identifiers)
		return f"PortGroup: {self._identifier} ({len(self._portItems)}): {names}"


@export
class ParameterGroup(InterfaceGroup):
	"""
	Represents a group of parameters of a subprogram.

	A parameter group is a non-owning view: it lists parameters (:data:`ParameterItems`) of a subprogram in declaration
	order, while the parameters' parent stays the subprogram. The parameter groups of a subprogram partition its
	parameter list (:data:`~pyVHDLModel.Regions.WithParametersMixin.ParameterGroups`): concatenated in order, they list
	every parameter exactly once, in declaration order.

	.. seealso::

	   * :class:`Generic group <pyVHDLModel.Interface.GenericGroup>`
	   * :class:`Port group <pyVHDLModel.Interface.PortGroup>`
	"""
	_parameterItems: list[ParameterInterfaceItemMixin]  #: List of the grouped parameters, in declaration order.

	def __init__(
		self,
		parameterItems: Iterable[ParameterInterfaceItemMixin],
		name:           Nullable[str] = None,
		documentation:  Nullable[str] = None,
		parent:         Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a parameter group.

		The parameters are recorded, but not changed: the subprogram accepting the group sets the group's parent and each
		parameter's :data:`~pyVHDLModel.Interface.InterfaceItemMixin.Group`.

		:param parameterItems: List of the grouped parameters, in declaration order.
		:param name:           Optional, the group's name. Default: ``None``, an unnamed group.
		:param documentation:  Optional, the documentation comment associated with this group. Default: ``None``.
		:param parent:         Optional, the subprogram of the grouped parameters. Default: ``None``.
		:raises ValueError:    If parameter 'parameterItems' is ``None``.
		:raises TypeError:     If parameter 'parameterItems' is not iterable.
		:raises TypeError:     If an element of parameter 'parameterItems' is not of type
		                       :class:`~pyVHDLModel.Interface.ParameterInterfaceItemMixin`.
		:raises ValueError:    If an element of parameter 'parameterItems' is in a parameter group of a subprogram.
		:raises ValueError:    If parameter 'parameterItems' is empty.
		"""
		super().__init__(name, documentation, parent)

		if parameterItems is None:
			raise ValueError("Parameter 'parameterItems' is None.")
		elif not isinstance(parameterItems, Iterable):
			ex = TypeError("Parameter 'parameterItems' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parameterItems)}'.")
			raise ex

		self._parameterItems = parameterItemList = []
		for item in parameterItems:
			if not isinstance(item, ParameterInterfaceItemMixin):
				ex = TypeError("Element of parameter 'parameterItems' is not of type 'ParameterInterfaceItemMixin'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(item)}'.")
				raise ex
			elif item._group is not None:
				ex = ValueError("Element of parameter 'parameterItems' is in a parameter group of a subprogram.")
				ex.add_note(f"Got parameter '{', '.join(item._identifiers)}' of {getTypeName(item._parent)}.")
				raise ex

			parameterItemList.append(item)

		if len(parameterItemList) == 0:
			raise ValueError("Parameter 'parameterItems' is empty.")

	@readonly
	def ParameterItems(self) -> list[ParameterInterfaceItemMixin]:
		"""
		Read-only property to access the grouped parameters (:attr:`_parameterItems`).

		:returns: List of parameters, in declaration order.
		"""
		return self._parameterItems

	def __len__(self) -> int:
		"""
		Returns the number of parameters in this group.

		:returns: Number of parameters.
		"""
		return len(self._parameterItems)

	def __iter__(self) -> Iterator[ParameterInterfaceItemMixin]:
		"""
		Iterates the parameters in this group.

		:returns: An iterator over the group's parameters.
		"""
		return iter(self._parameterItems)

	def __str__(self) -> str:
		"""
		Formats the parameter group.

		**Format:** ``ParameterGroup: myGroup (2): a, b``

		:returns: Formatted parameter group.
		"""
		names = ", ".join(name for item in self._parameterItems for name in item.Identifiers)
		return f"ParameterGroup: {self._identifier} ({len(self._parameterItems)}): {names}"
