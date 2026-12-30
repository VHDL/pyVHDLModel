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

tbd.
"""
from __future__               import annotations

from typing                   import TYPE_CHECKING, Any, Callable, ClassVar, Collection, Generator, Iterable, \
                                     Optional as Nullable

from pyTooling.Common         import getFullyQualifiedName, getTypeName
from pyTooling.Decorators     import export, readonly
from pyTooling.MetaClasses    import ExtendedType, expects
from pyTooling.Warning        import WarningCollector

from pyVHDLModel.Base         import ModelEntity, NamedEntityMixin, MultipleNamedEntityMixin, normalizedDeclaredNamesOf
from pyVHDLModel.Exception    import AlreadyInDesignError, NotAChildError, DuplicateGenericError, DuplicatePortError, \
                                     DuplicateParameterError, DuplicateDeclarationError, DuplicateTypeError, \
                                     DuplicateSubtypeError, DuplicateConstantError, DuplicateSignalError, \
                                     DuplicateVariableError, DuplicateFileError, DuplicateComponentError, \
                                     DuplicateSubprogramError
from pyVHDLModel.Warning      import NotImplementedWarning, UnresolvedNameWarning, UnresolvedTypeMarkWarning, \
                                     UnresolvedModeViewWarning
from pyVHDLModel.Name         import Name, AttributeKind, AttributeName, PredefinedAttribute, SelectedName, \
                                     SimpleName
from pyVHDLModel.Namespace    import Namespace
from pyVHDLModel.Object       import BaseConstant, Constant, DeferredConstant, SharedVariable, File, Variable, Signal
from pyVHDLModel.Symbol       import Symbol, SubtypeSymbol, ModeViewSymbol
if TYPE_CHECKING:
	from pyVHDLModel.Interface import GenericInterfaceItemMixin, PortInterfaceItemMixin, ParameterInterfaceItemMixin, \
	                                  PortSignalInterfaceItem, SingleGenericDeclarationMixin, \
	                                  SinglePortDeclarationMixin, SingleParameterDeclarationMixin, \
	                                  GenericGroup, PortGroup, ParameterGroup
	from pyVHDLModel.Type      import Subtype, FullType
	from pyVHDLModel.Visitor   import Visitor

# `pyVHDLModel.Subprogram` imports this module (Subprogram is a sequential declaration region), so
# `Function`/`Procedure` are quoted in annotations and imported lazily where they're needed at runtime.
# The same holds for the interface item classes of `pyVHDLModel.Interface`.


@export
class WithGenericsMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=("_AddToNamespace", "_RemoveFromNamespace", "_ClashingDeclarations")
):
	"""
	A mixin-class for language constructs with a generic clause.

	The host class provides ``_AddToNamespace(element)`` and ``_RemoveFromNamespace(element)``, called when a generic is
	inserted or removed: :class:`~pyVHDLModel.Regions.DeclarativeRegionMixin` updates its namespace.

	The host class also provides ``_ClashingDeclarations(item)``, called before a generic is inserted: it returns the
	declarations sharing an identifier with the new item.

	Indexing the generics (``_IndexGenericItems()``) needs the host's namespace ``_namespace``.

	The generic groups (:data:`GenericGroups`) partition the generic clause: concatenated in order, they list every
	generic exactly once, in declaration order. The mutators keep this partition.

	.. seealso::

	   * :class:`Package <pyVHDLModel.DesignUnit.Package>`
	   * :class:`Entity <pyVHDLModel.DesignUnit.Entity>`
	   * :class:`Component <pyVHDLModel.DesignUnit.Component>`
	   * :class:`Concurrent block statement <pyVHDLModel.Concurrent.ConcurrentBlockStatement>`
	   * :class:`Subprogram <pyVHDLModel.Subprogram.Subprogram>`
	   * :class:`Generic group <pyVHDLModel.Interface.GenericGroup>`
	"""
	_genericItems:  list[GenericInterfaceItemMixin]  #: List of all generics, in declaration order.
	_genericGroups: list[GenericGroup]               #: List of all generic groups, in declaration order.

	def __init__(
		self,
		genericItems:  Nullable[Iterable[GenericInterfaceItemMixin]] = None,
		genericGroups: Nullable[Iterable[GenericGroup]] = None
	) -> None:
		"""
		Initializes a language construct with a generic clause.

		The language construct becomes the parent of each generic group, and each generic refers to its generic group.
		Without generic groups, all generics form one unnamed generic group; no generics form no generic group.

		:param genericItems:  Optional, list of all generics, in declaration order. Default: ``None``, no generics.
		:param genericGroups: Optional, list of generic groups partitioning the generics, in declaration order. Default:
		                      ``None``, one unnamed generic group.
		:raises TypeError:    If parameter 'genericGroups' is ``None`` and an element of parameter 'genericItems' is not
		                      of type :class:`~pyVHDLModel.Interface.GenericInterfaceItemMixin`.
		:raises ValueError:   If parameter 'genericGroups' is ``None`` and an element of parameter 'genericItems' is in a
		                      generic group of another language construct.
		:raises TypeError:    If parameter 'genericGroups' is not iterable.
		:raises TypeError:    If an element of parameter 'genericGroups' is not of type
		                      :class:`~pyVHDLModel.Interface.GenericGroup`.
		:raises ValueError:   If parameter 'genericGroups' doesn't list every generic of parameter 'genericItems' exactly
		                      once, in declaration order.
		"""
		from pyVHDLModel.Interface import GenericGroup

		self._genericItems = genericItemList = []
		if genericItems is not None:
			for item in genericItems:
				genericItemList.append(item)
				item.Parent = self

		self._genericGroups = genericGroupList = []
		if genericGroups is None:
			if len(genericItemList) > 0:
				genericGroup = GenericGroup(genericItemList, parent=self)
				genericGroupList.append(genericGroup)
				for item in genericItemList:
					item._group = genericGroup

			return

		if not isinstance(genericGroups, Iterable):
			ex = TypeError("Parameter 'genericGroups' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(genericGroups)}'.")
			raise ex

		groupedItems = []
		for genericGroup in genericGroups:
			if not isinstance(genericGroup, GenericGroup):
				ex = TypeError("Element of parameter 'genericGroups' is not of type 'GenericGroup'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(genericGroup)}'.")
				raise ex

			genericGroupList.append(genericGroup)
			groupedItems.extend(genericGroup._genericItems)

		isPartition = len(groupedItems) == len(genericItemList) and all(
			grouped is item for grouped, item in zip(groupedItems, genericItemList)
		)
		if not isPartition:
			groups = " | ".join(
				", ".join(name for item in genericGroup._genericItems for name in item.Identifiers)
				for genericGroup in genericGroupList
			)
			generics = ", ".join(name for item in genericItemList for name in item.Identifiers)
			ex =       ValueError("Parameter 'genericGroups' doesn't partition parameter 'genericItems'.")
			ex.add_note(f"Got generic groups '{groups}' for generics '{generics}'.")
			raise ex

		for genericGroup in genericGroupList:
			genericGroup.Parent = self
			for item in genericGroup._genericItems:
				item._group = genericGroup

	@readonly
	def GenericItems(self) -> list[GenericInterfaceItemMixin]:
		"""
		Read-only property to access the generic items (:attr:`_genericItems`).

		:returns: List of generic items.
		"""
		return self._genericItems

	@readonly
	def GenericCount(self) -> int:
		"""
		Read-only property to return the number of generics declared by :attr:`_genericItems`.

		A generic constant item with several identifiers (``generic (A, B : natural)``) declares several generics.

		:returns: The number of generics.
		"""
		return sum(len(item.Identifiers) for item in self._genericItems)

	@readonly
	def GenericGroups(self) -> list[GenericGroup]:
		"""
		Read-only property to access the generic groups (:attr:`_genericGroups`).

		The generic groups partition the generic clause: concatenated in order, they list every generic exactly once, in
		declaration order.

		:returns: List of generic groups, in declaration order.
		"""
		return self._genericGroups

	def IterateSingleGenericDeclarations(
		self,
		predicate: Nullable[Callable[[SingleGenericDeclarationMixin | GenericInterfaceItemMixin], bool]] = None
	) -> Generator[SingleGenericDeclarationMixin | GenericInterfaceItemMixin, None, None]:
		"""
		Iterate all generics per declared identifier, in declaration order.

		A generic constant yields one single declaration per identifier: ``generic (A, B : positive)`` yields two. A
		generic type, subprogram or package declares exactly one identifier and is yielded itself.

		:param predicate: Optional, filter function to select the yielded generics. Default: all.
		:returns:         A generator to iterate all (selected) generics.
		"""
		if predicate is None:
			for item in self._genericItems:
				if isinstance(item, MultipleNamedEntityMixin):
					yield from item.SingleDeclarations
				else:
					yield item
		else:
			for item in self._genericItems:
				if isinstance(item, MultipleNamedEntityMixin):
					for singleDeclaration in item.SingleDeclarations:
						if predicate(singleDeclaration):
							yield singleDeclaration
				elif predicate(item):
					yield item

	def AddGenericItem(self, genericItem: GenericInterfaceItemMixin, group: Nullable[GenericGroup] = None) -> None:
		"""
		Add a generic at the end of the generic clause, or at the end of a generic group.

		The generic's parent is set to this language construct, and its identifiers are added to the language construct's
		namespace, if it has one. Without a generic group, the generic joins the last generic group, or forms a new
		unnamed generic group if there are no generics.

		:param genericItem:            The generic to add.
		:param group:                  Optional, the generic group of this language construct to add the generic to, at
		                               its end. Default: ``None``, the end of the generic clause.
		:raises ValueError:            If parameter 'genericItem' is ``None``.
		:raises TypeError:             If parameter 'genericItem' is not of type
		                               :class:`~pyVHDLModel.Interface.GenericInterfaceItemMixin`.
		:raises AlreadyInDesignError:  If parameter 'genericItem' already has a parent.
		:raises TypeError:             If parameter 'group' is not of type :class:`~pyVHDLModel.Interface.GenericGroup`.
		:raises NotAChildError:        If parameter 'group' is not a generic group of this language construct.
		:raises DuplicateGenericError: If an existing declaration of the language construct shares an identifier
		                               with the generic.

		.. seealso::

		   :meth:`InsertGenericItem`
		      |rarr| Insert a generic at a position of the generic clause.
		   :meth:`RemoveGenericItem`
		      |rarr| Remove a generic from the generic clause.
		"""
		index = len(self._genericItems)
		if group is not None:
			index = 0
			for genericGroup in self._genericGroups:
				index += len(genericGroup._genericItems)
				if genericGroup is group:
					break

		self.InsertGenericItem(index, genericItem, group)

	def InsertGenericItem(
		self,
		index:       int,
		genericItem: GenericInterfaceItemMixin,
		group:       Nullable[GenericGroup] = None
	) -> None:
		"""
		Insert a generic at a position of the generic clause.

		The generic's parent is set to this language construct, and its identifiers are added to the language construct's
		namespace, if it has one.

		Without a generic group, the generic joins the generic group of the generic before ``index``; at index ``0``, the
		generic group of the first generic. If there are no generics, the generic forms a new unnamed generic group. A
		generic group given must contain ``index`` or end at it, so the generic groups stay contiguous.

		:param index:                  Position, from ``0`` (first) to the length of :data:`GenericItems` (append).
		                               A negative index counts from the end, as for :meth:`list.insert`: ``-1`` inserts
		                               before the last generic.
		:param genericItem:            The generic to insert.
		:param group:                  Optional, the generic group of this language construct to insert the generic into.
		                               Default: ``None``, the generic group of the generic before ``index``.
		:raises ValueError:            If parameter 'index' is ``None``.
		:raises TypeError:             If parameter 'index' is not of type :class:`int`.
		:raises ValueError:            If parameter 'index' is out of range.
		:raises ValueError:            If parameter 'genericItem' is ``None``.
		:raises TypeError:             If parameter 'genericItem' is not of type
		                               :class:`~pyVHDLModel.Interface.GenericInterfaceItemMixin`.
		:raises AlreadyInDesignError:  If parameter 'genericItem' already has a parent.
		:raises TypeError:             If parameter 'group' is not of type :class:`~pyVHDLModel.Interface.GenericGroup`.
		:raises NotAChildError:        If parameter 'group' is not a generic group of this language construct.
		:raises ValueError:            If parameter 'group' neither contains nor ends at parameter 'index'.
		:raises DuplicateGenericError: If an existing declaration of the language construct shares an identifier
		                               with the generic.

		.. seealso::

		   :meth:`AddGenericItem`
		      |rarr| Add a generic at the end of the generic clause.
		   :meth:`RemoveGenericItem`
		      |rarr| Remove a generic from the generic clause.
		   :meth:`MoveGenericItem`
		      |rarr| Move a generic to a position of the generic clause.
		"""
		from pyVHDLModel.Interface import GenericInterfaceItemMixin, GenericGroup

		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not (-len(self._genericItems) <= index <= len(self._genericItems)):
			ex = ValueError(f"Parameter 'index' is out of range {-len(self._genericItems)}..{len(self._genericItems)}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if genericItem is None:
			raise ValueError("Parameter 'genericItem' is None.")
		elif not isinstance(genericItem, GenericInterfaceItemMixin):
			ex = TypeError("Parameter 'genericItem' is not of type 'GenericInterfaceItemMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(genericItem)}'.")
			raise ex
		elif genericItem._parent is not None:
			identifiers = ", ".join(genericItem.Identifiers)
			ex = AlreadyInDesignError(
				f"{getTypeName(genericItem)} '{identifiers}' already has a parent.",
				element=genericItem,
				parent=genericItem._parent
			)
			ex.add_note(f"Remove it from its {getTypeName(genericItem._parent)} first.")
			raise ex

		position = index if index >= 0 else len(self._genericItems) + index
		if group is not None:
			if not isinstance(group, GenericGroup):
				ex = TypeError("Parameter 'group' is not of type 'GenericGroup'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(group)}'.")
				raise ex

			groupStart = 0
			for genericGroup in self._genericGroups:
				if genericGroup is group:
					break

				groupStart += len(genericGroup._genericItems)
			else:
				groupName = getTypeName(group) if group._identifier is None else f"{getTypeName(group)} '{group._identifier}'"
				raise NotAChildError(
					f"{groupName} is not a generic group of this {getTypeName(self)}.",
					element=group,
					parent=self
				)

			groupEnd = groupStart + len(group._genericItems)
			if not (groupStart <= position <= groupEnd):
				ex = ValueError(f"Parameter 'index' is outside of parameter 'group' at {groupStart}..{groupEnd}.")
				ex.add_note(f"Got value '{index}'.")
				raise ex

		if len(clashes := self._ClashingDeclarations(genericItem)) > 0:
			existingIdentifiers = clashes[0].NormalizedIdentifiers
			newIdentifiers =      zip(genericItem.Identifiers, genericItem.NormalizedIdentifiers)
			identifier = next(
				name for name, normalizedName in newIdentifiers if normalizedName in existingIdentifiers
			)
			ex = DuplicateGenericError(
				f"{getTypeName(clashes[0]._parent)} already declares '{identifier}'.",
				identifier=identifier,
				parent=self,
				element=genericItem,
				existing=clashes[0]
			)
			ex.add_note(f"Existing declaration is of type '{getFullyQualifiedName(clashes[0])}'.")
			raise ex

		self._genericItems.insert(position, genericItem)
		genericItem.Parent = self
		if group is None:
			self._AddToGenericGroup(position, genericItem)
		else:
			group._genericItems.insert(position - groupStart, genericItem)
			genericItem._group = group

		self._AddToNamespace(genericItem)

	def _AddToGenericGroup(self, position: int, genericItem: GenericInterfaceItemMixin) -> None:
		"""
		Add a generic to the generic group of the generic before ``position``.

		At position ``0``, the generic joins the generic group of the first generic. If there are no generic groups, the
		generic forms a new unnamed generic group.

		:param position:    Position of the generic in the generic clause, from ``0`` (first) to the length of
		                    :data:`GenericItems` (last).
		:param genericItem: The generic to add, which isn't in a generic group.
		"""
		from pyVHDLModel.Interface import GenericGroup

		groupStart = 0
		for genericGroup in self._genericGroups:
			groupEnd = groupStart + len(genericGroup._genericItems)
			if position <= groupEnd:
				genericGroup._genericItems.insert(position - groupStart, genericItem)
				genericItem._group = genericGroup
				return

			groupStart = groupEnd

		genericGroup = GenericGroup((genericItem, ), parent=self)
		self._genericGroups.append(genericGroup)
		genericItem._group = genericGroup

	def RemoveGenericItem(self, genericItem: GenericInterfaceItemMixin) -> None:
		"""
		Remove a generic from the generic clause.

		The generic is detached: its parent and generic group are cleared and its identifiers are removed from the
		language construct's namespace, if it has one. A generic group, which becomes empty, is removed from
		:data:`GenericGroups` and its parent is cleared. The generic itself is unchanged and can be added to another
		language construct, or inserted at another position.

		:param genericItem:          The generic to remove.
		:raises ValueError:          If parameter 'genericItem' is ``None``.
		:raises TypeError:           If parameter 'genericItem' is not of type
		                             :class:`~pyVHDLModel.Interface.GenericInterfaceItemMixin`.
		:raises NotAChildError:      If parameter 'genericItem' is not a generic of this language construct.
		:raises NotInNamespaceError: If the namespace is indexed, and an identifier of the generic isn't declared in it.
		:raises NotInNamespaceError: If the namespace is indexed, and an identifier of the generic refers to another
		                             element, e.g. a duplicate declaration.

		.. seealso::

		   :meth:`AddGenericItem`
		      |rarr| Add a generic at the end of the generic clause.
		   :meth:`InsertGenericItem`
		      |rarr| Insert a generic at a position of the generic clause.
		   :meth:`MoveGenericItem`
		      |rarr| Move a generic to a position of the generic clause.
		"""
		from pyVHDLModel.Interface import GenericInterfaceItemMixin

		if genericItem is None:
			raise ValueError("Parameter 'genericItem' is None.")
		elif not isinstance(genericItem, GenericInterfaceItemMixin):
			ex = TypeError("Parameter 'genericItem' is not of type 'GenericInterfaceItemMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(genericItem)}'.")
			raise ex

		for index, item in enumerate(self._genericItems):
			if item is genericItem:
				break
		else:
			identifiers = ", ".join(genericItem.Identifiers)
			raise NotAChildError(
				f"{getTypeName(genericItem)} '{identifiers}' is not a generic of this {getTypeName(self)}.",
				element=genericItem,
				parent=self
			)

		self._RemoveFromNamespace(genericItem)
		del self._genericItems[index]
		self._RemoveFromGenericGroup(genericItem)
		genericItem._parent = None

	def _RemoveFromGenericGroup(self, genericItem: GenericInterfaceItemMixin) -> None:
		"""
		Remove a generic from its generic group and clear the generic's group.

		A generic group, which becomes empty, is removed from :data:`GenericGroups` and its parent is cleared.

		:param genericItem: The generic to remove from its generic group.
		"""
		genericGroup = genericItem._group
		groupItems = genericGroup._genericItems
		for index, item in enumerate(groupItems):
			if item is genericItem:
				del groupItems[index]
				break

		if len(groupItems) == 0:
			self._genericGroups.remove(genericGroup)
			genericGroup._parent = None

		genericItem._group = None

	def MoveGenericItem(self, genericItem: GenericInterfaceItemMixin, index: int) -> None:
		"""
		Move a generic to a position of the generic clause.

		The generic stays a generic of this language construct: only the order of the generic clause changes. A generic
		subprogram is an overload: if the language construct's namespace is indexed, it refers to the overload declared
		last afterwards.

		The generic leaves its generic group, like :meth:`RemoveGenericItem`, and joins a generic group, like
		:meth:`InsertGenericItem` without a generic group: the generic group of the generic before its new position; at
		index ``0``, the generic group of the first generic. A move to the generic's current position changes nothing.

		:param genericItem:          The generic to move.
		:param index:                Position of the generic after the move, from ``0`` (first) to the length of
		                             :data:`GenericItems` minus one (last). A negative index counts from the end, as for a
		                             :class:`list` index: ``-1`` moves the generic to the end.
		:raises ValueError:          If parameter 'genericItem' is ``None``.
		:raises TypeError:           If parameter 'genericItem' is not of type
		                             :class:`~pyVHDLModel.Interface.GenericInterfaceItemMixin`.
		:raises NotAChildError:      If parameter 'genericItem' is not a generic of this language construct.
		:raises ValueError:          If parameter 'index' is ``None``.
		:raises TypeError:           If parameter 'index' is not of type :class:`int`.
		:raises ValueError:          If parameter 'index' is out of range.
		:raises NotInNamespaceError: If the namespace is indexed, and the identifier of a generic subprogram refers to an
		                             element, which is no overload, e.g. a duplicate declaration.

		.. seealso::

		   :meth:`InsertGenericItem`
		      |rarr| Insert a generic at a position of the generic clause.
		   :meth:`RemoveGenericItem`
		      |rarr| Remove a generic from the generic clause.
		"""
		from pyVHDLModel.Interface  import GenericInterfaceItemMixin
		from pyVHDLModel.Subprogram import Function, Procedure

		if genericItem is None:
			raise ValueError("Parameter 'genericItem' is None.")
		elif not isinstance(genericItem, GenericInterfaceItemMixin):
			ex = TypeError("Parameter 'genericItem' is not of type 'GenericInterfaceItemMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(genericItem)}'.")
			raise ex

		for currentIndex, item in enumerate(self._genericItems):
			if item is genericItem:
				break
		else:
			identifiers = ", ".join(genericItem.Identifiers)
			raise NotAChildError(
				f"{getTypeName(genericItem)} '{identifiers}' is not a generic of this {getTypeName(self)}.",
				element=genericItem,
				parent=self
			)

		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not (-len(self._genericItems) <= index < len(self._genericItems)):
			ex = ValueError(f"Parameter 'index' is out of range {-len(self._genericItems)}..{len(self._genericItems) - 1}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		newIndex = index if index >= 0 else len(self._genericItems) + index
		if newIndex == currentIndex:
			return

		isOverload = isinstance(genericItem, (Function, Procedure))
		if isOverload:
			self._RemoveFromNamespace(genericItem)

		del self._genericItems[currentIndex]
		self._genericItems.insert(newIndex, genericItem)
		self._RemoveFromGenericGroup(genericItem)
		self._AddToGenericGroup(newIndex, genericItem)

		if isOverload:
			self._AddToNamespace(genericItem)

	def SplitGenericItem(
		self,
		genericItem: GenericInterfaceItemMixin
	) -> tuple[GenericInterfaceItemMixin, ...]:
		"""
		Split a generic with an identifier list into one generic per identifier.

		The generic keeps its first identifier. For every other identifier, a new generic is created by its
		``Copy()`` and inserted right after it, in list order, in the generic clause and in the generic's generic group;
		its parent is set to this language construct. If the language construct has a namespace, the entries of the other
		identifiers refer to the new generics. A generic declaring one identifier is unchanged.

		:param genericItem:          The generic to split.
		:returns:                    A tuple containing the generics, one per identifier in list order, starting with the
		                             split generic.
		:raises ValueError:          If parameter 'genericItem' is ``None``.
		:raises TypeError:           If parameter 'genericItem' is not of type
		                             :class:`~pyVHDLModel.Interface.GenericInterfaceItemMixin`.
		:raises NotAChildError:      If parameter 'genericItem' is not a generic of this language construct.
		:raises NotInNamespaceError: If the namespace is indexed, and an identifier of the generic refers to another
		                             element, e.g. a duplicate declaration.

		.. seealso::

		   :meth:`~pyVHDLModel.Base.MultipleNamedEntityMixin.Split`
		      |rarr| Split a declaration with an identifier list.
		   :meth:`RemoveGenericItem`
		      |rarr| Remove a generic from the generic clause.
		"""
		from pyVHDLModel.Interface import GenericInterfaceItemMixin

		if genericItem is None:
			raise ValueError("Parameter 'genericItem' is None.")
		elif not isinstance(genericItem, GenericInterfaceItemMixin):
			ex = TypeError("Parameter 'genericItem' is not of type 'GenericInterfaceItemMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(genericItem)}'.")
			raise ex

		for index, item in enumerate(self._genericItems):
			if item is genericItem:
				break
		else:
			identifiers = ", ".join(genericItem.Identifiers)
			raise NotAChildError(
				f"{getTypeName(genericItem)} '{identifiers}' is not a generic of this {getTypeName(self)}.",
				element=genericItem,
				parent=self
			)

		if not isinstance(genericItem, MultipleNamedEntityMixin) or len(genericItem._identifiers) == 1:
			return (genericItem, )

		genericGroup = genericItem._group
		groupItems = genericGroup._genericItems
		for groupIndex, item in enumerate(groupItems):
			if item is genericItem:
				break

		declarations = genericItem._SplitCopies()
		self._RemoveFromNamespace(genericItem)
		genericItem._KeepIdentifier(0)
		self._genericItems[index + 1:index + 1] = declarations
		groupItems[groupIndex + 1:groupIndex + 1] = declarations
		self._AddToNamespace(genericItem)
		for declaration in declarations:
			declaration.Parent = self
			declaration._group = genericGroup
			self._AddToNamespace(declaration)

		return (genericItem, *declarations)

	def _CopyGenericItems(self) -> tuple[list[GenericInterfaceItemMixin], list[GenericGroup]]:
		"""
		Create copies of the generics, and generic groups of the copies.

		Each group of the copies has the name and the documentation of its group.

		:returns: A 2-tuple consisting of:

		          * A list of the copied generics, in the order of the generics.
		          * A list of the generic groups of the copies, in the order of the generic groups.
		"""
		from pyVHDLModel.Interface import GenericGroup

		genericItems =  {item: item.Copy() for item in self._genericItems}
		genericGroups = [
			GenericGroup([genericItems[item] for item in group._genericItems], group._identifier, group._documentation)
			for group in self._genericGroups
		]

		return list(genericItems.values()), genericGroups

	@expects("_namespace")
	def _IndexGenericItems(self) -> None:
		"""Add the generics to the host's namespace; a generic subprogram is an overload."""
		from pyVHDLModel.Subprogram import Function, Procedure

		for item in self._genericItems:
			overloadable = isinstance(item, (Function, Procedure))
			for normalizedIdentifier in item.NormalizedIdentifiers:
				self._namespace.AddElement(normalizedIdentifier, item, overloadable=overloadable)

	def _VisitGenericClause(self, visitor: Visitor) -> None:
		"""
		Walk the generic clause, if there are generics, with a visitor.

		The generics are separated by semicolons.

		:param visitor: The visitor receiving the events.
		"""
		if len(self._genericItems) == 0:
			return

		visitor.VisitGenericClause(self)
		for index, item in enumerate(self._genericItems):
			if index > 0:
				visitor.VisitInterfaceListSeparator(self)

			item.Visit(visitor)

		visitor.DepartGenericClause(self)


@export
class WithPortsMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=("_AddToNamespace", "_RemoveFromNamespace", "_ClashingDeclarations")
):
	"""
	A mixin-class for language constructs with a port clause.

	The host class provides ``_AddToNamespace(element)`` and ``_RemoveFromNamespace(element)``, called when a port is
	inserted or removed: :class:`~pyVHDLModel.Regions.DeclarativeRegionMixin` updates its namespace.

	The host class also provides ``_ClashingDeclarations(item)``, called before a port is inserted: it returns the
	declarations sharing an identifier with the new item.

	Indexing the ports (``_IndexPortItems()``) needs the host's namespace ``_namespace``.

	The port groups (:data:`PortGroups`) partition the port clause: concatenated in order, they list every port exactly
	once, in declaration order. The mutators keep this partition.

	.. seealso::

	   * :class:`Concurrent block statement <pyVHDLModel.Concurrent.ConcurrentBlockStatement>`
	   * :class:`Entity <pyVHDLModel.DesignUnit.Entity>`
	   * :class:`Component <pyVHDLModel.DesignUnit.Component>`
	   * :class:`Port group <pyVHDLModel.Interface.PortGroup>`
	"""
	_portItems:  list[PortInterfaceItemMixin]  #: List of all ports, in declaration order.
	_portGroups: list[PortGroup]               #: List of all port groups, in declaration order.

	def __init__(
		self,
		portItems:  Nullable[Iterable[PortInterfaceItemMixin]] = None,
		portGroups: Nullable[Iterable[PortGroup]] = None
	) -> None:
		"""
		Initializes a language construct with a port clause.

		The language construct becomes the parent of each port group, and each port refers to its port group. Without
		port groups, all ports form one unnamed port group; no ports form no port group.

		:param portItems:   Optional, list of all ports, in declaration order. Default: ``None``, no ports.
		:param portGroups:  Optional, list of port groups partitioning the ports, in declaration order. Default:
		                    ``None``, one unnamed port group.
		:raises TypeError:  If parameter 'portGroups' is ``None`` and an element of parameter 'portItems' is not of type
		                    :class:`~pyVHDLModel.Interface.PortSignalInterfaceItem`.
		:raises ValueError: If parameter 'portGroups' is ``None`` and an element of parameter 'portItems' is in a port
		                    group of another language construct.
		:raises TypeError:  If parameter 'portGroups' is not iterable.
		:raises TypeError:  If an element of parameter 'portGroups' is not of type
		                    :class:`~pyVHDLModel.Interface.PortGroup`.
		:raises ValueError: If parameter 'portGroups' doesn't list every port of parameter 'portItems' exactly once,
		                    in declaration order.
		"""
		from pyVHDLModel.Interface import PortGroup

		self._portItems = portItemList = []
		if portItems is not None:
			for item in portItems:
				portItemList.append(item)
				item.Parent = self

		self._portGroups = portGroupList = []
		if portGroups is None:
			if len(portItemList) > 0:
				portGroup = PortGroup(portItemList, parent=self)
				portGroupList.append(portGroup)
				for item in portItemList:
					item._group = portGroup

			return

		if not isinstance(portGroups, Iterable):
			ex = TypeError("Parameter 'portGroups' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(portGroups)}'.")
			raise ex

		groupedItems = []
		for portGroup in portGroups:
			if not isinstance(portGroup, PortGroup):
				ex = TypeError("Element of parameter 'portGroups' is not of type 'PortGroup'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(portGroup)}'.")
				raise ex

			portGroupList.append(portGroup)
			groupedItems.extend(portGroup._portItems)

		isPartition = len(groupedItems) == len(portItemList) and all(
			grouped is item for grouped, item in zip(groupedItems, portItemList)
		)
		if not isPartition:
			groups = " | ".join(
				", ".join(name for item in portGroup._portItems for name in item._identifiers) for portGroup in portGroupList
			)
			ports = ", ".join(name for item in portItemList for name in item._identifiers)
			ex = ValueError("Parameter 'portGroups' doesn't partition parameter 'portItems'.")
			ex.add_note(f"Got port groups '{groups}' for ports '{ports}'.")
			raise ex

		for portGroup in portGroupList:
			portGroup.Parent = self
			for item in portGroup._portItems:
				item._group = portGroup

	@readonly
	def PortItems(self) -> list[PortInterfaceItemMixin]:
		"""
		Read-only property to access the port items (:attr:`_portItems`).

		:returns: List of port items.
		"""
		return self._portItems

	@readonly
	def PortCount(self) -> int:
		"""
		Read-only property to return the number of ports declared by :attr:`_portItems`.

		A port item with several identifiers (``port (a, b : in bit)``) declares several ports.

		:returns: The number of ports.
		"""
		return sum(len(item._identifiers) for item in self._portItems)

	@readonly
	def PortGroups(self) -> list[PortGroup]:
		"""
		Read-only property to access the port groups (:attr:`_portGroups`).

		The port groups partition the port clause: concatenated in order, they list every port exactly once, in
		declaration order.

		:returns: List of port groups, in declaration order.
		"""
		return self._portGroups

	def IterateSinglePortDeclarations(
		self,
		predicate: Nullable[Callable[[SinglePortDeclarationMixin], bool]] = None
	) -> Generator[SinglePortDeclarationMixin, None, None]:
		"""
		Iterate all ports per declared identifier, in declaration order.

		A port yields one single declaration per identifier: ``port (a, b : in bit)`` yields two.

		:param predicate: Optional, filter function to select the yielded ports. Default: all.
		:returns:         A generator to iterate all (selected) ports.
		"""
		if predicate is None:
			for item in self._portItems:
				yield from item.SingleDeclarations
		else:
			for item in self._portItems:
				for singleDeclaration in item.SingleDeclarations:
					if predicate(singleDeclaration):
						yield singleDeclaration

	def AddPortItem(self, portItem: PortSignalInterfaceItem, group: Nullable[PortGroup] = None) -> None:
		"""
		Add a port at the end of the port clause, or at the end of a port group.

		The port's parent is set to this language construct, and its identifiers are added to the language construct's
		namespace, if it has one. Without a port group, the port joins the last port group, or forms a new unnamed port
		group if there are no ports.

		:param portItem:              The port to add.
		:param group:                 Optional, the port group of this language construct to add the port to, at its end.
		                              Default: ``None``, the end of the port clause.
		:raises ValueError:           If parameter 'portItem' is ``None``.
		:raises TypeError:            If parameter 'portItem' is not of type
		                              :class:`~pyVHDLModel.Interface.PortSignalInterfaceItem`.
		:raises AlreadyInDesignError: If parameter 'portItem' already has a parent.
		:raises TypeError:            If parameter 'group' is not of type :class:`~pyVHDLModel.Interface.PortGroup`.
		:raises NotAChildError:       If parameter 'group' is not a port group of this language construct.
		:raises DuplicatePortError:   If an existing declaration of the language construct shares an identifier
		                              with the port.

		.. seealso::

		   :meth:`InsertPortItem`
		      |rarr| Insert a port at a position of the port clause.
		   :meth:`RemovePortItem`
		      |rarr| Remove a port from the port clause.
		"""
		index = len(self._portItems)
		if group is not None:
			index = 0
			for portGroup in self._portGroups:
				index += len(portGroup._portItems)
				if portGroup is group:
					break

		self.InsertPortItem(index, portItem, group)

	def InsertPortItem(self, index: int, portItem: PortSignalInterfaceItem, group: Nullable[PortGroup] = None) -> None:
		"""
		Insert a port at a position of the port clause.

		The port's parent is set to this language construct, and its identifiers are added to the language construct's
		namespace, if it has one.

		Without a port group, the port joins the port group of the port before ``index``; at index ``0``, the port group
		of the first port. If there are no ports, the port forms a new unnamed port group. A port group given must
		contain ``index`` or end at it, so the port groups stay contiguous.

		:param index:                 Position, from ``0`` (first) to the length of :data:`PortItems` (append).
		                              A negative index counts from the end, as for :meth:`list.insert`: ``-1`` inserts
		                              before the last port.
		:param portItem:              The port to insert.
		:param group:                 Optional, the port group of this language construct to insert the port into.
		                              Default: ``None``, the port group of the port before ``index``.
		:raises ValueError:           If parameter 'index' is ``None``.
		:raises TypeError:            If parameter 'index' is not of type :class:`int`.
		:raises ValueError:           If parameter 'index' is out of range.
		:raises ValueError:           If parameter 'portItem' is ``None``.
		:raises TypeError:            If parameter 'portItem' is not of type
		                              :class:`~pyVHDLModel.Interface.PortSignalInterfaceItem`.
		:raises AlreadyInDesignError: If parameter 'portItem' already has a parent.
		:raises TypeError:            If parameter 'group' is not of type :class:`~pyVHDLModel.Interface.PortGroup`.
		:raises NotAChildError:       If parameter 'group' is not a port group of this language construct.
		:raises ValueError:           If parameter 'group' neither contains nor ends at parameter 'index'.
		:raises DuplicatePortError:   If an existing declaration of the language construct shares an identifier
		                              with the port.

		.. seealso::

		   :meth:`AddPortItem`
		      |rarr| Add a port at the end of the port clause.
		   :meth:`RemovePortItem`
		      |rarr| Remove a port from the port clause.
		   :meth:`MovePortItem`
		      |rarr| Move a port to a position of the port clause.
		"""
		from pyVHDLModel.Interface import PortSignalInterfaceItem, PortGroup

		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not (-len(self._portItems) <= index <= len(self._portItems)):
			ex = ValueError(f"Parameter 'index' is out of range {-len(self._portItems)}..{len(self._portItems)}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if portItem is None:
			raise ValueError("Parameter 'portItem' is None.")
		elif not isinstance(portItem, PortSignalInterfaceItem):
			ex = TypeError("Parameter 'portItem' is not of type 'PortSignalInterfaceItem'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(portItem)}'.")
			raise ex
		elif portItem._parent is not None:
			identifiers = ", ".join(portItem.Identifiers)
			ex = AlreadyInDesignError(
				f"{getTypeName(portItem)} '{identifiers}' already has a parent.",
				element=portItem,
				parent=portItem._parent
			)
			ex.add_note(f"Remove it from its {getTypeName(portItem._parent)} first.")
			raise ex

		position = index if index >= 0 else len(self._portItems) + index
		if group is not None:
			if not isinstance(group, PortGroup):
				ex = TypeError("Parameter 'group' is not of type 'PortGroup'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(group)}'.")
				raise ex

			groupStart = 0
			for portGroup in self._portGroups:
				if portGroup is group:
					break

				groupStart += len(portGroup._portItems)
			else:
				groupName = getTypeName(group) if group._identifier is None else f"{getTypeName(group)} '{group._identifier}'"
				raise NotAChildError(
					f"{groupName} is not a port group of this {getTypeName(self)}.",
					element=group,
					parent=self
				)

			groupEnd = groupStart + len(group._portItems)
			if not (groupStart <= position <= groupEnd):
				ex = ValueError(f"Parameter 'index' is outside of parameter 'group' at {groupStart}..{groupEnd}.")
				ex.add_note(f"Got value '{index}'.")
				raise ex

		if len(clashes := self._ClashingDeclarations(portItem)) > 0:
			existingIdentifiers = clashes[0].NormalizedIdentifiers
			newIdentifiers =      zip(portItem.Identifiers, portItem.NormalizedIdentifiers)
			identifier = next(
				name for name, normalizedName in newIdentifiers if normalizedName in existingIdentifiers
			)
			ex = DuplicatePortError(
				f"{getTypeName(clashes[0]._parent)} already declares '{identifier}'.",
				identifier=identifier,
				parent=self,
				element=portItem,
				existing=clashes[0]
			)
			ex.add_note(f"Existing declaration is of type '{getFullyQualifiedName(clashes[0])}'.")
			raise ex

		self._portItems.insert(position, portItem)
		portItem.Parent = self
		if group is None:
			self._AddToPortGroup(position, portItem)
		else:
			group._portItems.insert(position - groupStart, portItem)
			portItem._group = group

		self._AddToNamespace(portItem)

	def _AddToPortGroup(self, position: int, portItem: PortSignalInterfaceItem) -> None:
		"""
		Add a port to the port group of the port before ``position``; at position ``0``, the port group of the first port.

		If there are no port groups, the port forms a new unnamed port group.

		:param position: Position of the port in the port clause, from ``0`` (first) to the length of :data:`PortItems`
		                 (last).
		:param portItem: The port to add, which isn't in a port group.
		"""
		from pyVHDLModel.Interface import PortGroup

		groupStart = 0
		for portGroup in self._portGroups:
			groupEnd = groupStart + len(portGroup._portItems)
			if position <= groupEnd:
				portGroup._portItems.insert(position - groupStart, portItem)
				portItem._group = portGroup
				return

			groupStart = groupEnd

		portGroup = PortGroup((portItem, ), parent=self)
		self._portGroups.append(portGroup)
		portItem._group = portGroup

	def RemovePortItem(self, portItem: PortSignalInterfaceItem) -> None:
		"""
		Remove a port from the port clause.

		The port is detached: its parent and port group are cleared and its identifiers are removed from the language
		construct's namespace, if it has one. A port group, which becomes empty, is removed from :data:`PortGroups` and its
		parent is cleared. The port itself is unchanged and can be added to another language construct, or inserted at
		another position.

		:param portItem:             The port to remove.
		:raises ValueError:          If parameter 'portItem' is ``None``.
		:raises TypeError:           If parameter 'portItem' is not of type
		                             :class:`~pyVHDLModel.Interface.PortSignalInterfaceItem`.
		:raises NotAChildError:      If parameter 'portItem' is not a port of this language construct.
		:raises NotInNamespaceError: If the namespace is indexed, and an identifier of the port isn't declared in it.
		:raises NotInNamespaceError: If the namespace is indexed, and an identifier of the port refers to another
		                             element, e.g. a duplicate declaration.

		.. seealso::

		   :meth:`AddPortItem`
		      |rarr| Add a port at the end of the port clause.
		   :meth:`InsertPortItem`
		      |rarr| Insert a port at a position of the port clause.
		   :meth:`MovePortItem`
		      |rarr| Move a port to a position of the port clause.
		"""
		from pyVHDLModel.Interface import PortSignalInterfaceItem

		if portItem is None:
			raise ValueError("Parameter 'portItem' is None.")
		elif not isinstance(portItem, PortSignalInterfaceItem):
			ex = TypeError("Parameter 'portItem' is not of type 'PortSignalInterfaceItem'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(portItem)}'.")
			raise ex

		for index, item in enumerate(self._portItems):
			if item is portItem:
				break
		else:
			identifiers = ", ".join(portItem.Identifiers)
			raise NotAChildError(
				f"{getTypeName(portItem)} '{identifiers}' is not a port of this {getTypeName(self)}.",
				element=portItem,
				parent=self
			)

		self._RemoveFromNamespace(portItem)
		del self._portItems[index]
		self._RemoveFromPortGroup(portItem)
		portItem._parent = None

	def _RemoveFromPortGroup(self, portItem: PortSignalInterfaceItem) -> None:
		"""
		Remove a port from its port group and clear the port's group.

		A port group, which becomes empty, is removed from :data:`PortGroups` and its parent is cleared.

		:param portItem: The port to remove from its port group.
		"""
		portGroup = portItem._group
		groupItems = portGroup._portItems
		for index, item in enumerate(groupItems):
			if item is portItem:
				del groupItems[index]
				break

		if len(groupItems) == 0:
			self._portGroups.remove(portGroup)
			portGroup._parent = None

		portItem._group = None

	def MovePortItem(self, portItem: PortSignalInterfaceItem, index: int) -> None:
		"""
		Move a port to a position of the port clause.

		The port stays a port of this language construct: only the order of the port clause changes. The port leaves its
		port group, like :meth:`RemovePortItem`, and joins a port group, like :meth:`InsertPortItem` without a port group:
		the port group of the port before its new position; at index ``0``, the port group of the first port. A move to
		the port's current position changes nothing.

		:param portItem:        The port to move.
		:param index:           Position of the port after the move, from ``0`` (first) to the length of :data:`PortItems`
		                        minus one (last). A negative index counts from the end, as for a :class:`list` index:
		                        ``-1`` moves the port to the end.
		:raises ValueError:     If parameter 'portItem' is ``None``.
		:raises TypeError:      If parameter 'portItem' is not of type
		                        :class:`~pyVHDLModel.Interface.PortSignalInterfaceItem`.
		:raises NotAChildError: If parameter 'portItem' is not a port of this language construct.
		:raises ValueError:     If parameter 'index' is ``None``.
		:raises TypeError:      If parameter 'index' is not of type :class:`int`.
		:raises ValueError:     If parameter 'index' is out of range.

		.. seealso::

		   :meth:`InsertPortItem`
		      |rarr| Insert a port at a position of the port clause.
		   :meth:`RemovePortItem`
		      |rarr| Remove a port from the port clause.
		"""
		from pyVHDLModel.Interface import PortSignalInterfaceItem

		if portItem is None:
			raise ValueError("Parameter 'portItem' is None.")
		elif not isinstance(portItem, PortSignalInterfaceItem):
			ex = TypeError("Parameter 'portItem' is not of type 'PortSignalInterfaceItem'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(portItem)}'.")
			raise ex

		for currentIndex, item in enumerate(self._portItems):
			if item is portItem:
				break
		else:
			identifiers = ", ".join(portItem.Identifiers)
			raise NotAChildError(
				f"{getTypeName(portItem)} '{identifiers}' is not a port of this {getTypeName(self)}.",
				element=portItem,
				parent=self
			)

		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not (-len(self._portItems) <= index < len(self._portItems)):
			ex = ValueError(f"Parameter 'index' is out of range {-len(self._portItems)}..{len(self._portItems) - 1}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		newIndex = index if index >= 0 else len(self._portItems) + index
		if newIndex == currentIndex:
			return

		del self._portItems[currentIndex]
		self._portItems.insert(newIndex, portItem)
		self._RemoveFromPortGroup(portItem)
		self._AddToPortGroup(newIndex, portItem)

	def SplitPortItem(
		self,
		portItem: PortSignalInterfaceItem
	) -> tuple[PortSignalInterfaceItem, ...]:
		"""
		Split a port with an identifier list into one port per identifier.

		The port keeps its first identifier. For every other identifier, a new port is created by its
		``Copy()`` and inserted right after it, in list order, in the port clause and in the port's port group; its parent
		is set to this language construct. If the language construct has a namespace, the entries of the other identifiers
		refer to the new ports. A port declaring one identifier is unchanged.

		:param portItem:             The port to split.
		:returns:                    A tuple containing the ports, one per identifier in list order, starting with the split
		                             port.
		:raises ValueError:          If parameter 'portItem' is ``None``.
		:raises TypeError:           If parameter 'portItem' is not of type
		                             :class:`~pyVHDLModel.Interface.PortSignalInterfaceItem`.
		:raises NotAChildError:      If parameter 'portItem' is not a port of this language construct.
		:raises NotInNamespaceError: If the namespace is indexed, and an identifier of the port refers to another
		                             element, e.g. a duplicate declaration.

		.. seealso::

		   :meth:`~pyVHDLModel.Base.MultipleNamedEntityMixin.Split`
		      |rarr| Split a declaration with an identifier list.
		   :meth:`RemovePortItem`
		      |rarr| Remove a port from the port clause.
		"""
		from pyVHDLModel.Interface import PortSignalInterfaceItem

		if portItem is None:
			raise ValueError("Parameter 'portItem' is None.")
		elif not isinstance(portItem, PortSignalInterfaceItem):
			ex = TypeError("Parameter 'portItem' is not of type 'PortSignalInterfaceItem'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(portItem)}'.")
			raise ex

		for index, item in enumerate(self._portItems):
			if item is portItem:
				break
		else:
			identifiers = ", ".join(portItem.Identifiers)
			raise NotAChildError(
				f"{getTypeName(portItem)} '{identifiers}' is not a port of this {getTypeName(self)}.",
				element=portItem,
				parent=self
			)

		if not isinstance(portItem, MultipleNamedEntityMixin) or len(portItem._identifiers) == 1:
			return (portItem, )

		portGroup = portItem._group
		groupItems = portGroup._portItems
		for groupIndex, item in enumerate(groupItems):
			if item is portItem:
				break

		declarations = portItem._SplitCopies()
		self._RemoveFromNamespace(portItem)
		portItem._KeepIdentifier(0)
		self._portItems[index + 1:index + 1] = declarations
		groupItems[groupIndex + 1:groupIndex + 1] = declarations
		self._AddToNamespace(portItem)
		for declaration in declarations:
			declaration.Parent = self
			declaration._group = portGroup
			self._AddToNamespace(declaration)

		return (portItem, *declarations)

	def _CopyPortItems(self) -> tuple[list[PortInterfaceItemMixin], list[PortGroup]]:
		"""
		Create copies of the ports, and port groups of the copies.

		Each group of the copies has the name and the documentation of its group.

		:returns: A 2-tuple consisting of:

		          * A list of the copied ports, in the order of the ports.
		          * A list of the port groups of the copies, in the order of the port groups.
		"""
		from pyVHDLModel.Interface import PortGroup

		portItems =  {item: item.Copy() for item in self._portItems}
		portGroups = [
			PortGroup([portItems[item] for item in group._portItems], group._identifier, group._documentation)
			for group in self._portGroups
		]

		return list(portItems.values()), portGroups

	@expects("_namespace")
	def _IndexPortItems(self) -> None:
		"""Add the ports to the host's namespace."""
		for item in self._portItems:
			for normalizedIdentifier in item.NormalizedIdentifiers:
				self._namespace.AddElement(normalizedIdentifier, item)

	def _VisitPortClause(self, visitor: Visitor) -> None:
		"""
		Walk the port clause, if there are ports, with a visitor.

		The ports are separated by semicolons.

		:param visitor: The visitor receiving the events.
		"""
		if len(self._portItems) == 0:
			return

		visitor.VisitPortClause(self)
		for index, item in enumerate(self._portItems):
			if index > 0:
				visitor.VisitInterfaceListSeparator(self)

			item.Visit(visitor)

		visitor.DepartPortClause(self)


@export
class WithParametersMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=("_AddToNamespace", "_RemoveFromNamespace", "_ClashingDeclarations", "_ParameterItemsChanged")
):
	"""
	A mixin-class for language constructs with a parameter list.

	The host class provides ``_AddToNamespace(element)`` and ``_RemoveFromNamespace(element)``, called when a parameter is
	inserted or removed: :class:`~pyVHDLModel.Regions.DeclarativeRegionMixin` updates its namespace, a language construct
	without a namespace implements both as no-operations.

	The host class also provides ``_ClashingDeclarations(item)``, called before a parameter is inserted: it returns the
	declarations sharing an identifier with the new item.

	The host class provides ``_ParameterItemsChanged()`` too, called after a parameter is inserted, removed or moved:
	:class:`~pyVHDLModel.Subprogram.Subprogram` clears its signature.

	Indexing the parameters (``_IndexParameterItems()``) needs the host's namespace ``_namespace``.

	The parameter groups (:data:`ParameterGroups`) partition the parameter list: concatenated in order, they list every
	parameter exactly once, in declaration order. The mutators keep this partition.

	.. seealso::

	   * :class:`Subprogram <pyVHDLModel.Subprogram.Subprogram>`
	   * :class:`Parameter group <pyVHDLModel.Interface.ParameterGroup>`
	"""
	_parameterItems:  list[ParameterInterfaceItemMixin]  #: List of all parameters, in declaration order.
	_parameterGroups: list[ParameterGroup]               #: List of all parameter groups, in declaration order.

	def __init__(
		self,
		parameterItems:  Nullable[Iterable[ParameterInterfaceItemMixin]] = None,
		parameterGroups: Nullable[Iterable[ParameterGroup]] = None
	) -> None:
		"""
		Initializes a language construct with a parameter list.

		The language construct becomes the parent of each parameter group, and each parameter refers to its parameter
		group. Without parameter groups, all parameters form one unnamed parameter group; no parameters form no parameter
		group.

		:param parameterItems:  Optional, list of all parameters, in declaration order. Default: ``None``, no parameters.
		:param parameterGroups: Optional, list of parameter groups partitioning the parameters, in declaration order.
		                        Default: ``None``, one unnamed parameter group.
		:raises TypeError:      If parameter 'parameterGroups' is ``None`` and an element of parameter 'parameterItems' is
		                        not of type :class:`~pyVHDLModel.Interface.ParameterInterfaceItemMixin`.
		:raises ValueError:     If parameter 'parameterGroups' is ``None`` and an element of parameter 'parameterItems' is
		                        in a parameter group of another language construct.
		:raises TypeError:      If parameter 'parameterGroups' is not iterable.
		:raises TypeError:      If an element of parameter 'parameterGroups' is not of type
		                        :class:`~pyVHDLModel.Interface.ParameterGroup`.
		:raises ValueError:     If parameter 'parameterGroups' doesn't list every parameter of parameter 'parameterItems'
		                        exactly once, in declaration order.
		"""
		from pyVHDLModel.Interface import ParameterGroup

		self._parameterItems = parameterItemList = []
		if parameterItems is not None:
			for item in parameterItems:
				parameterItemList.append(item)
				item.Parent = self

		self._parameterGroups = parameterGroupList = []
		if parameterGroups is None:
			if len(parameterItemList) > 0:
				parameterGroup = ParameterGroup(parameterItemList, parent=self)
				parameterGroupList.append(parameterGroup)
				for item in parameterItemList:
					item._group = parameterGroup

			return

		if not isinstance(parameterGroups, Iterable):
			ex = TypeError("Parameter 'parameterGroups' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parameterGroups)}'.")
			raise ex

		groupedItems = []
		for parameterGroup in parameterGroups:
			if not isinstance(parameterGroup, ParameterGroup):
				ex = TypeError("Element of parameter 'parameterGroups' is not of type 'ParameterGroup'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(parameterGroup)}'.")
				raise ex

			parameterGroupList.append(parameterGroup)
			groupedItems.extend(parameterGroup._parameterItems)

		isPartition = len(groupedItems) == len(parameterItemList) and all(
			grouped is item for grouped, item in zip(groupedItems, parameterItemList)
		)
		if not isPartition:
			groups = " | ".join(
				", ".join(name for item in parameterGroup._parameterItems for name in item._identifiers)
				for parameterGroup in parameterGroupList
			)
			parameters = ", ".join(name for item in parameterItemList for name in item._identifiers)
			ex = ValueError("Parameter 'parameterGroups' doesn't partition parameter 'parameterItems'.")
			ex.add_note(f"Got parameter groups '{groups}' for parameters '{parameters}'.")
			raise ex

		for parameterGroup in parameterGroupList:
			parameterGroup.Parent = self
			for item in parameterGroup._parameterItems:
				item._group = parameterGroup

	@readonly
	def ParameterItems(self) -> list[ParameterInterfaceItemMixin]:
		"""
		Read-only property to access the parameter items (:attr:`_parameterItems`).

		:returns: List of parameter items.
		"""
		return self._parameterItems

	@readonly
	def ParameterCount(self) -> int:
		"""
		Read-only property to return the number of parameters declared by :attr:`_parameterItems`.

		A parameter item with several identifiers (``procedure p(a, b : in bit)``) declares several parameters.

		:returns: The number of parameters.
		"""
		return sum(len(item._identifiers) for item in self._parameterItems)

	@readonly
	def ParameterGroups(self) -> list[ParameterGroup]:
		"""
		Read-only property to access the parameter groups (:attr:`_parameterGroups`).

		The parameter groups partition the parameter list: concatenated in order, they list every parameter exactly once,
		in declaration order.

		:returns: List of parameter groups, in declaration order.
		"""
		return self._parameterGroups

	def IterateSingleParameterDeclarations(
		self,
		predicate: Nullable[Callable[[SingleParameterDeclarationMixin], bool]] = None
	) -> Generator[SingleParameterDeclarationMixin, None, None]:
		"""
		Iterate all parameters per declared identifier, in declaration order.

		A parameter yields one single declaration per identifier: ``(a, b : in integer)`` yields two.

		:param predicate: Optional, filter function to select the yielded parameters. Default: all.
		:returns:         A generator to iterate all (selected) parameters.
		"""
		if predicate is None:
			for item in self._parameterItems:
				yield from item.SingleDeclarations
		else:
			for item in self._parameterItems:
				for singleDeclaration in item.SingleDeclarations:
					if predicate(singleDeclaration):
						yield singleDeclaration

	def AddParameterItem(
		self,
		parameterItem: ParameterInterfaceItemMixin,
		group:         Nullable[ParameterGroup] = None
	) -> None:
		"""
		Add a parameter at the end of the parameter list, or at the end of a parameter group.

		The parameter's parent is set to this language construct, and its identifiers are added to the language construct's
		namespace, if it has one. Without a parameter group, the parameter joins the last parameter group, or forms a new
		unnamed parameter group if there are no parameters.

		:param parameterItem:            The parameter to add.
		:param group:                    Optional, the parameter group of this language construct to add the parameter to,
		                                 at its end. Default: ``None``, the end of the parameter list.
		:raises ValueError:              If parameter 'parameterItem' is ``None``.
		:raises TypeError:               If parameter 'parameterItem' is not of type
		                                 :class:`~pyVHDLModel.Interface.ParameterInterfaceItemMixin`.
		:raises AlreadyInDesignError:    If parameter 'parameterItem' already has a parent.
		:raises TypeError:               If parameter 'group' is not of type :class:`~pyVHDLModel.Interface.ParameterGroup`.
		:raises NotAChildError:          If parameter 'group' is not a parameter group of this language construct.
		:raises DuplicateParameterError: If an existing declaration of the language construct shares an identifier
		                                 with the parameter.

		.. seealso::

		   :meth:`InsertParameterItem`
		      |rarr| Insert a parameter at a position of the parameter list.
		   :meth:`RemoveParameterItem`
		      |rarr| Remove a parameter from the parameter list.
		"""
		index = len(self._parameterItems)
		if group is not None:
			index = 0
			for parameterGroup in self._parameterGroups:
				index += len(parameterGroup._parameterItems)
				if parameterGroup is group:
					break

		self.InsertParameterItem(index, parameterItem, group)

	def InsertParameterItem(
		self,
		index:         int,
		parameterItem: ParameterInterfaceItemMixin,
		group:         Nullable[ParameterGroup] = None
	) -> None:
		"""
		Insert a parameter at a position of the parameter list.

		The parameter's parent is set to this language construct, and its identifiers are added to the language construct's
		namespace, if it has one.

		Without a parameter group, the parameter joins the parameter group of the parameter before ``index``; at index
		``0``, the parameter group of the first parameter. If there are no parameters, the parameter forms a new unnamed
		parameter group. A parameter group given must contain ``index`` or end at it, so the parameter groups stay
		contiguous.

		:param index:                    Position, from ``0`` (first) to the length of :data:`ParameterItems` (append).
		                                 A negative index counts from the end, as for :meth:`list.insert`: ``-1`` inserts
		                                 before the last parameter.
		:param parameterItem:            The parameter to insert.
		:param group:                    Optional, the parameter group of this language construct to insert the parameter
		                                 into. Default: ``None``, the parameter group of the parameter before ``index``.
		:raises ValueError:              If parameter 'index' is ``None``.
		:raises TypeError:               If parameter 'index' is not of type :class:`int`.
		:raises ValueError:              If parameter 'index' is out of range.
		:raises ValueError:              If parameter 'parameterItem' is ``None``.
		:raises TypeError:               If parameter 'parameterItem' is not of type
		                                 :class:`~pyVHDLModel.Interface.ParameterInterfaceItemMixin`.
		:raises AlreadyInDesignError:    If parameter 'parameterItem' already has a parent.
		:raises TypeError:               If parameter 'group' is not of type :class:`~pyVHDLModel.Interface.ParameterGroup`.
		:raises NotAChildError:          If parameter 'group' is not a parameter group of this language construct.
		:raises ValueError:              If parameter 'group' neither contains nor ends at parameter 'index'.
		:raises DuplicateParameterError: If an existing declaration of the language construct shares an identifier
		                                 with the parameter.

		.. seealso::

		   :meth:`AddParameterItem`
		      |rarr| Add a parameter at the end of the parameter list.
		   :meth:`RemoveParameterItem`
		      |rarr| Remove a parameter from the parameter list.
		   :meth:`MoveParameterItem`
		      |rarr| Move a parameter to a position of the parameter list.
		"""
		from pyVHDLModel.Interface import ParameterInterfaceItemMixin, ParameterGroup

		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not (-len(self._parameterItems) <= index <= len(self._parameterItems)):
			ex = ValueError(f"Parameter 'index' is out of range {-len(self._parameterItems)}..{len(self._parameterItems)}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if parameterItem is None:
			raise ValueError("Parameter 'parameterItem' is None.")
		elif not isinstance(parameterItem, ParameterInterfaceItemMixin):
			ex = TypeError("Parameter 'parameterItem' is not of type 'ParameterInterfaceItemMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parameterItem)}'.")
			raise ex
		elif parameterItem._parent is not None:
			identifiers = ", ".join(parameterItem.Identifiers)
			ex = AlreadyInDesignError(
				f"{getTypeName(parameterItem)} '{identifiers}' already has a parent.",
				element=parameterItem,
				parent=parameterItem._parent
			)
			ex.add_note(f"Remove it from its {getTypeName(parameterItem._parent)} first.")
			raise ex

		position = index if index >= 0 else len(self._parameterItems) + index
		if group is not None:
			if not isinstance(group, ParameterGroup):
				ex = TypeError("Parameter 'group' is not of type 'ParameterGroup'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(group)}'.")
				raise ex

			groupStart = 0
			for parameterGroup in self._parameterGroups:
				if parameterGroup is group:
					break

				groupStart += len(parameterGroup._parameterItems)
			else:
				groupName = getTypeName(group) if group._identifier is None else f"{getTypeName(group)} '{group._identifier}'"
				raise NotAChildError(
					f"{groupName} is not a parameter group of this {getTypeName(self)}.",
					element=group,
					parent=self
				)

			groupEnd = groupStart + len(group._parameterItems)
			if not (groupStart <= position <= groupEnd):
				ex = ValueError(f"Parameter 'index' is outside of parameter 'group' at {groupStart}..{groupEnd}.")
				ex.add_note(f"Got value '{index}'.")
				raise ex

		if len(clashes := self._ClashingDeclarations(parameterItem)) > 0:
			existingIdentifiers = clashes[0].NormalizedIdentifiers
			newIdentifiers =      zip(parameterItem.Identifiers, parameterItem.NormalizedIdentifiers)
			identifier = next(
				name for name, normalizedName in newIdentifiers if normalizedName in existingIdentifiers
			)
			ex = DuplicateParameterError(
				f"{getTypeName(clashes[0]._parent)} already declares '{identifier}'.",
				identifier=identifier,
				parent=self,
				element=parameterItem,
				existing=clashes[0]
			)
			ex.add_note(f"Existing declaration is of type '{getFullyQualifiedName(clashes[0])}'.")
			raise ex

		self._parameterItems.insert(position, parameterItem)
		parameterItem.Parent = self
		if group is None:
			self._AddToParameterGroup(position, parameterItem)
		else:
			group._parameterItems.insert(position - groupStart, parameterItem)
			parameterItem._group = group

		self._AddToNamespace(parameterItem)
		self._ParameterItemsChanged()

	def _AddToParameterGroup(self, position: int, parameterItem: ParameterInterfaceItemMixin) -> None:
		"""
		Add a parameter to the parameter group of the parameter before ``position``.

		At position ``0``, the parameter joins the parameter group of the first parameter. If there are no parameter
		groups, the parameter forms a new unnamed parameter group.

		:param position:      Position of the parameter in the parameter list, from ``0`` (first) to the length of
		                      :data:`ParameterItems` (last).
		:param parameterItem: The parameter to add, which isn't in a parameter group.
		"""
		from pyVHDLModel.Interface import ParameterGroup

		groupStart = 0
		for parameterGroup in self._parameterGroups:
			groupEnd = groupStart + len(parameterGroup._parameterItems)
			if position <= groupEnd:
				parameterGroup._parameterItems.insert(position - groupStart, parameterItem)
				parameterItem._group = parameterGroup
				return

			groupStart = groupEnd

		parameterGroup = ParameterGroup((parameterItem, ), parent=self)
		self._parameterGroups.append(parameterGroup)
		parameterItem._group = parameterGroup

	def RemoveParameterItem(self, parameterItem: ParameterInterfaceItemMixin) -> None:
		"""
		Remove a parameter from the parameter list.

		The parameter is detached: its parent and parameter group are cleared and its identifiers are removed from the
		language construct's namespace, if it has one. A parameter group, which becomes empty, is removed from
		:data:`ParameterGroups` and its parent is cleared. The parameter itself is unchanged and can be added to another
		language construct, or inserted at another position.

		:param parameterItem:        The parameter to remove.
		:raises ValueError:          If parameter 'parameterItem' is ``None``.
		:raises TypeError:           If parameter 'parameterItem' is not of type
		                             :class:`~pyVHDLModel.Interface.ParameterInterfaceItemMixin`.
		:raises NotAChildError:      If parameter 'parameterItem' is not a parameter of this language construct.
		:raises NotInNamespaceError: If the namespace is indexed, and an identifier of the parameter isn't declared in it.
		:raises NotInNamespaceError: If the namespace is indexed, and an identifier of the parameter refers to another
		                             element, e.g. a duplicate declaration.

		.. seealso::

		   :meth:`AddParameterItem`
		      |rarr| Add a parameter at the end of the parameter list.
		   :meth:`InsertParameterItem`
		      |rarr| Insert a parameter at a position of the parameter list.
		   :meth:`MoveParameterItem`
		      |rarr| Move a parameter to a position of the parameter list.
		"""
		from pyVHDLModel.Interface import ParameterInterfaceItemMixin

		if parameterItem is None:
			raise ValueError("Parameter 'parameterItem' is None.")
		elif not isinstance(parameterItem, ParameterInterfaceItemMixin):
			ex = TypeError("Parameter 'parameterItem' is not of type 'ParameterInterfaceItemMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parameterItem)}'.")
			raise ex

		for index, item in enumerate(self._parameterItems):
			if item is parameterItem:
				break
		else:
			identifiers = ", ".join(parameterItem.Identifiers)
			raise NotAChildError(
				f"{getTypeName(parameterItem)} '{identifiers}' is not a parameter of this {getTypeName(self)}.",
				element=parameterItem,
				parent=self
			)

		self._RemoveFromNamespace(parameterItem)
		del self._parameterItems[index]
		self._RemoveFromParameterGroup(parameterItem)
		parameterItem._parent = None
		self._ParameterItemsChanged()

	def _RemoveFromParameterGroup(self, parameterItem: ParameterInterfaceItemMixin) -> None:
		"""
		Remove a parameter from its parameter group and clear the parameter's group.

		A parameter group, which becomes empty, is removed from :data:`ParameterGroups` and its parent is cleared.

		:param parameterItem: The parameter to remove from its parameter group.
		"""
		parameterGroup = parameterItem._group
		groupItems = parameterGroup._parameterItems
		for index, item in enumerate(groupItems):
			if item is parameterItem:
				del groupItems[index]
				break

		if len(groupItems) == 0:
			self._parameterGroups.remove(parameterGroup)
			parameterGroup._parent = None

		parameterItem._group = None

	def MoveParameterItem(self, parameterItem: ParameterInterfaceItemMixin, index: int) -> None:
		"""
		Move a parameter to a position of the parameter list.

		The parameter stays a parameter of this language construct: only the order of the parameter list changes.

		The parameter leaves its parameter group, like :meth:`RemoveParameterItem`, and joins a parameter group, like
		:meth:`InsertParameterItem` without a parameter group: the parameter group of the parameter before its new
		position; at index ``0``, the parameter group of the first parameter. A move to the parameter's current position
		changes nothing.

		:param parameterItem:   The parameter to move.
		:param index:           Position of the parameter after the move, from ``0`` (first) to the length of
		                        :data:`ParameterItems` minus one (last). A negative index counts from the end, as for a
		                        :class:`list` index: ``-1`` moves the parameter to the end.
		:raises ValueError:     If parameter 'parameterItem' is ``None``.
		:raises TypeError:      If parameter 'parameterItem' is not of type
		                        :class:`~pyVHDLModel.Interface.ParameterInterfaceItemMixin`.
		:raises NotAChildError: If parameter 'parameterItem' is not a parameter of this language construct.
		:raises ValueError:     If parameter 'index' is ``None``.
		:raises TypeError:      If parameter 'index' is not of type :class:`int`.
		:raises ValueError:     If parameter 'index' is out of range.

		.. seealso::

		   :meth:`InsertParameterItem`
		      |rarr| Insert a parameter at a position of the parameter list.
		   :meth:`RemoveParameterItem`
		      |rarr| Remove a parameter from the parameter list.
		"""
		from pyVHDLModel.Interface import ParameterInterfaceItemMixin

		if parameterItem is None:
			raise ValueError("Parameter 'parameterItem' is None.")
		elif not isinstance(parameterItem, ParameterInterfaceItemMixin):
			ex = TypeError("Parameter 'parameterItem' is not of type 'ParameterInterfaceItemMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parameterItem)}'.")
			raise ex

		for currentIndex, item in enumerate(self._parameterItems):
			if item is parameterItem:
				break
		else:
			identifiers = ", ".join(parameterItem.Identifiers)
			raise NotAChildError(
				f"{getTypeName(parameterItem)} '{identifiers}' is not a parameter of this {getTypeName(self)}.",
				element=parameterItem,
				parent=self
			)

		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not (-len(self._parameterItems) <= index < len(self._parameterItems)):
			ex = ValueError(
				f"Parameter 'index' is out of range {-len(self._parameterItems)}..{len(self._parameterItems) - 1}."
			)
			ex.add_note(f"Got value '{index}'.")
			raise ex

		newIndex = index if index >= 0 else len(self._parameterItems) + index
		if newIndex == currentIndex:
			return

		del self._parameterItems[currentIndex]
		self._parameterItems.insert(newIndex, parameterItem)
		self._RemoveFromParameterGroup(parameterItem)
		self._AddToParameterGroup(newIndex, parameterItem)
		self._ParameterItemsChanged()

	def SplitParameterItem(
		self,
		parameterItem: ParameterInterfaceItemMixin
	) -> tuple[ParameterInterfaceItemMixin, ...]:
		"""
		Split a parameter with an identifier list into one parameter per identifier.

		The parameter keeps its first identifier. For every other identifier, a new parameter is created by its
		``Copy()`` and inserted right after it, in list order, in the parameter list and in the parameter's parameter
		group; its parent is set to this language construct. If the language construct has a namespace, the entries of the
		other identifiers refer to the new parameters. A parameter declaring one identifier is unchanged.

		:param parameterItem:        The parameter to split.
		:returns:                    A tuple containing the parameters, one per identifier in list order, starting with the
		                             split parameter.
		:raises ValueError:          If parameter 'parameterItem' is ``None``.
		:raises TypeError:           If parameter 'parameterItem' is not of type
		                             :class:`~pyVHDLModel.Interface.ParameterInterfaceItemMixin`.
		:raises NotAChildError:      If parameter 'parameterItem' is not a parameter of this language construct.
		:raises NotInNamespaceError: If the namespace is indexed, and an identifier of the parameter refers to another
		                             element, e.g. a duplicate declaration.

		.. seealso::

		   :meth:`~pyVHDLModel.Base.MultipleNamedEntityMixin.Split`
		      |rarr| Split a declaration with an identifier list.
		   :meth:`RemoveParameterItem`
		      |rarr| Remove a parameter from the parameter list.
		"""
		from pyVHDLModel.Interface import ParameterInterfaceItemMixin

		if parameterItem is None:
			raise ValueError("Parameter 'parameterItem' is None.")
		elif not isinstance(parameterItem, ParameterInterfaceItemMixin):
			ex = TypeError("Parameter 'parameterItem' is not of type 'ParameterInterfaceItemMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parameterItem)}'.")
			raise ex

		for index, item in enumerate(self._parameterItems):
			if item is parameterItem:
				break
		else:
			identifiers = ", ".join(parameterItem.Identifiers)
			raise NotAChildError(
				f"{getTypeName(parameterItem)} '{identifiers}' is not a parameter of this {getTypeName(self)}.",
				element=parameterItem,
				parent=self
			)

		if not isinstance(parameterItem, MultipleNamedEntityMixin) or len(parameterItem._identifiers) == 1:
			return (parameterItem, )

		parameterGroup = parameterItem._group
		groupItems = parameterGroup._parameterItems
		for groupIndex, item in enumerate(groupItems):
			if item is parameterItem:
				break

		declarations = parameterItem._SplitCopies()
		self._RemoveFromNamespace(parameterItem)
		parameterItem._KeepIdentifier(0)
		self._parameterItems[index + 1:index + 1] = declarations
		groupItems[groupIndex + 1:groupIndex + 1] = declarations
		self._AddToNamespace(parameterItem)
		for declaration in declarations:
			declaration.Parent = self
			declaration._group = parameterGroup
			self._AddToNamespace(declaration)
		self._ParameterItemsChanged()

		return (parameterItem, *declarations)

	def _CopyParameterItems(self) -> tuple[list[ParameterInterfaceItemMixin], list[ParameterGroup]]:
		"""
		Create copies of the parameters, and parameter groups of the copies.

		Each group of the copies has the name and the documentation of its group.

		:returns: A 2-tuple consisting of:

		          * A list of the copied parameters, in the order of the parameters.
		          * A list of the parameter groups of the copies, in the order of the parameter groups.
		"""
		from pyVHDLModel.Interface import ParameterGroup

		parameterItems =  {item: item.Copy() for item in self._parameterItems}
		parameterGroups = [
			ParameterGroup([parameterItems[item] for item in group._parameterItems], group._identifier, group._documentation)
			for group in self._parameterGroups
		]

		return list(parameterItems.values()), parameterGroups

	@expects("_namespace")
	def _IndexParameterItems(self) -> None:
		"""Add the parameters to the host's namespace."""
		for item in self._parameterItems:
			for normalizedIdentifier in item.NormalizedIdentifiers:
				self._namespace.AddElement(normalizedIdentifier, item)

	def _VisitFormalParameterList(self, visitor: Visitor) -> None:
		"""
		Walk the formal parameter list, if there are parameters, with a visitor.

		The parameters are separated by semicolons.

		:param visitor: The visitor receiving the events.
		"""
		if len(self._parameterItems) == 0:
			return

		visitor.VisitFormalParameterList(self)
		for index, item in enumerate(self._parameterItems):
			if index > 0:
				visitor.VisitInterfaceListSeparator(self)

			item.Visit(visitor)

		visitor.DepartFormalParameterList(self)


@export
class DeclarativeRegionMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=(
		"_namespace",
		"_Declarations",
		"IndexDeclaredItems",
		"_Labels",
		"_IterateStatementRegions"
	)
):
	"""
	A mixin-class for language constructs forming a declarative region.

	A declarative region (IEEE Std 1076-2008, 12.1) has a namespace, nested in the namespace of the enclosing declarative
	region. It carries what all regions share: looking up names (:meth:`LookupName`, :meth:`ResolveTypeMark`), the
	declaration order (:meth:`Precedes`), the nested regions (:meth:`IterateDeclarationRegions`), and adding interface
	items to the region's namespace.

	The host class provides the namespace ``_namespace`` and the methods ``_Declarations()`` and
	``IndexDeclaredItems()``. A language construct with a declarative part gets them from
	:class:`DeclarationRegionMixin` and its derived region mixin-classes; a component declaration, a declarative region
	without a declarative part, provides them itself.

	An interface item shares the declarative region of the declarative part beside it - VHDL rejects
	``port (g : in bit)`` beside ``generic (g : integer)``, ``signal x`` beside ``port (x : in bit)``, and a
	subprogram variable named like one of its parameters, all as "identifier already used for a
	declaration". So they belong in the region's *own* namespace, not a separate one.

	Which of the three a region has is known statically by the class that declares them, so each derived
	class calls the ones it needs from its own ``IndexDeclaredItems()`` before delegating upwards.
	Interface items are added to the namespace only - ``GenericItems``/``PortItems``/``ParameterItems``
	already expose them as ordered lists, so no extra lookup table is needed.

	A statement label is declared implicitly in the declarative region enclosing the statement, so the host provides the
	labeled statements of the region by ``_Labels()``: a host with statements gets it from its statements mixin
	(e.g. :class:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin`), a host without statements from
	:class:`WithoutStatementsMixin`. The same holds for the declarative regions nested in the statements
	(``_IterateStatementRegions()``), which :meth:`IterateDeclarationRegions` walks.

	.. seealso::

	   * :class:`Declaration region mixin <pyVHDLModel.Regions.DeclarationRegionMixin>`
	   * :class:`Component <pyVHDLModel.DesignUnit.Component>`
	   * :class:`Namespace <pyVHDLModel.Namespace.Namespace>`
	"""
	_areDeclaredItemsIndexed: bool  #: ``True`` if ``IndexDeclaredItems()`` filled the namespace.

	def __init__(self) -> None:
		"""
		Initializes a declarative region, which isn't indexed yet.
		"""
		self._areDeclaredItemsIndexed = False

	def IterateDeclarationRegions(self) -> Generator[DeclarativeRegionMixin, None, None]:
		"""
		Iterate this declarative region and all declarative regions nested in it.

		Nested regions are declarations (e.g. subprograms, generic subprograms, protected types, packages) and concurrent
		statements (blocks, processes, generate statements and their branches), each followed by the regions nested in it.

		:returns: A generator to iterate the declarative regions, this region first.
		"""
		yield self

		for item in self._Declarations():
			if isinstance(item, DeclarativeRegionMixin):
				yield from item.IterateDeclarationRegions()

		yield from self._IterateStatementRegions()

	def Precedes(self, item: Nullable[ModelEntity], anchor: ModelEntity, inclusive: bool) -> bool:
		"""
		Check if an item precedes an anchor in this declarative region.

		An item, which isn't a declaration of this region (e.g. a use clause of the context clause), precedes every anchor.

		:param item:      The item in declaration order, or ``None`` for the implicit use clause.
		:param anchor:    A declaration of this region, e.g. the one containing the place of a lookup.
		:param inclusive: ``True``, if the anchor precedes itself, i.e. the place is nested inside the anchor.
		:returns:         ``True``, if the item precedes the anchor.
		"""
		itemIndex =   None
		anchorIndex = None
		for index, declaration in enumerate(self._Declarations()):
			if declaration is item:
				itemIndex = index

			if declaration is anchor:
				anchorIndex = index

		if itemIndex is None or anchorIndex is None:
			return True

		return itemIndex < anchorIndex or (inclusive and itemIndex == anchorIndex)

	def LookupName(
		self,
		place:       ModelEntity,
		symbol:      Symbol,
		name:        Name,
		warningType: type[UnresolvedNameWarning]
	) -> tuple[ModelEntity, ...]:
		"""
		Look up the declarations a simple name or an expanded name denotes at a place in this region.

		A simple name is looked up at the place (:meth:`~pyVHDLModel.Namespace.Namespace.Lookup`). An expanded name
		``pkg.T`` or ``lib.pkg.T`` resolves its prefix: ``pkg`` to a package visible at the place, else to an enclosing
		declarative region of that name (e.g. the package or entity containing the place); ``lib.pkg`` by the library
		(``work`` or a library whose name is visible in the design unit containing the place,
		:meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`) and the package's name. Then the suffix is searched
		among the declarations of the package (:meth:`~pyVHDLModel.DesignUnit.Package.FindMemberDeclarations`), e.g. of a
		package instantiation, or of the region (:meth:`~pyVHDLModel.Namespace.Namespace.FindDeclarations`). An
		operator symbol (:attr:`~pyVHDLModel.Name.Name.IsOperatorSymbol`) is looked up by the operator's designator, without
		the quotation marks, e.g. ``"="`` as ``=``.

		A failure is reported as a warning of the given type, whose label names the kind of name in the message
		(e.g. ``Type mark``); then no declaration is returned. A name, which is a part of the symbol's name (e.g. the prefix
		``s`` of the type mark ``s'subtype``), is reported as a prefix of the symbol's name.

		:param place:                          The declaration containing the name.
		:param symbol:                         The symbol containing the name.
		:param name:                           The simple name or expanded name: the symbol's name or a part of it.
		:param warningType:                    The warning class reporting a failure.
		:returns:                              A tuple containing the declarations the name denotes; empty, if a failure is
		                                       reported.
		:raises UnhandledCriticalWarningError: If the name isn't visible, is ambiguous, or has a prefix, which isn't a
		                                       visible package or an enclosing region, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the warning.
		"""
		from pyVHDLModel.DesignUnit import DesignUnit, Package

		namespace =            self._namespace
		label =                warningType._LABEL
		normalizedIdentifier = name._normalizedIdentifier[1:-1] if name.IsOperatorSymbol else name._normalizedIdentifier
		if name is symbol._name:
			subject = f"{label} '{name!s}'"
		else:
			subject = f"Prefix '{name!s}' of {label.lower()} '{symbol._name!s}'"

		if (prefix := name._prefix) is None:
			result = namespace.Lookup(normalizedIdentifier, place)
			if result.HasConflicts:
				WarningCollector.Raise(warningType(
					f"{subject} is ambiguous: use clauses import conflicting declarations.",
					symbol=symbol,
					place=place,
					namespaces=result._searchedNamespaces,
					conflicts=result._conflicts
				))
				return ()

			declarations =       result._declarations
			searchedNamespaces = result._searchedNamespaces
		else:
			searchedNamespaces = []
			searchedPackage =    None
			if prefix._prefix is None:
				result =   namespace.Lookup(prefix._normalizedIdentifier, place)
				packages = [declaration for declaration in result._declarations if isinstance(declaration, Package)]
				if len(packages) > 0:
					searchedPackage = packages[0]
					searchedNamespaces.append(searchedPackage._namespace)
				else:
					# An enclosing declarative region of that name, e.g. the package declaring the place.
					enclosingNamespace = namespace
					while enclosingNamespace is not None:
						namespaceName = enclosingNamespace._name
						if namespaceName is not None and namespaceName.lower() == prefix._normalizedIdentifier:
							searchedNamespaces.append(enclosingNamespace)

						enclosingNamespace = enclosingNamespace._parentNamespace
			elif prefix._prefix._prefix is None:
				libraryIdentifier = prefix._prefix._normalizedIdentifier
				designUnit =        place.GetAncestor(DesignUnit)
				if libraryIdentifier == "work":
					library = designUnit._parent
				elif designUnit.IsLibraryVisible(libraryIdentifier):
					library = designUnit._parent._parent._libraries.get(libraryIdentifier)
				else:
					library = None

				if library is not None and (package := library._packages.get(prefix._normalizedIdentifier)) is not None:
					searchedPackage = package
					searchedNamespaces.append(package._namespace)

			if len(searchedNamespaces) == 0:
				WarningCollector.Raise(warningType(
					f"Prefix '{prefix!s}' of {label.lower()} '{symbol._name!s}' isn't a visible package or an enclosing region.",
					symbol=symbol,
					place=place,
					namespaces=(namespace, )
				))
				return ()

			declarations = ()
			if searchedPackage is not None:
				declarations = searchedPackage.FindMemberDeclarations(normalizedIdentifier)
			else:
				for searchedNamespace in searchedNamespaces:
					if len(declarations := searchedNamespace.FindDeclarations(normalizedIdentifier)) > 0:
						break

		if len(declarations) == 0:
			# An unlabeled region (e.g. a process) has no name; a package body has the name of its package.
			names = []
			for searchedNamespace in searchedNamespaces:
				namespaceName = "?" if searchedNamespace._name is None else searchedNamespace._name
				if len(names) == 0 or names[-1] != namespaceName:
					names.append(namespaceName)

			WarningCollector.Raise(warningType(
				f"{subject} not found in: {', '.join(names)}.",
				symbol=symbol,
				place=place,
				namespaces=tuple(searchedNamespaces)
			))

		return declarations

	def ResolveTypeMark(
		self,
		place:  ModelEntity,
		symbol: SubtypeSymbol
	) -> None:
		"""
		Resolve a type mark at its place in this region and set the symbol's reference.

		.. rubric:: Algorithm

		1. Clear the symbol's reference.
		2. Look up the type mark's name (:meth:`LookupName`).
		3. An alias of a type is replaced by the type its name references, the copy of a generic type in a package
		   instantiation by its actual (:meth:`PackageInstantiation.MapToInstance
		   <pyVHDLModel.Instantiation.PackageInstantiation.MapToInstance>`).
		4. If the declaration is a type, a subtype or a generic type, it becomes the symbol's reference. A full type, which
		   follows the place in the same region, is visible by its incomplete type declaration only to an access type.

		An attribute name denoting a type (e.g. ``s'subtype``, ``A'element``) is resolved part by part
		(:meth:`~pyVHDLModel.Name.Name.Denote`); the type it denotes becomes the symbol's reference.

		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:raises UnhandledCriticalWarningError: If the type mark isn't visible, is ambiguous, has a prefix, which isn't a
		                                       visible package, denotes no type, or denotes an incomplete type outside of an
		                                       access type, and no :class:`~pyTooling.Warning.WarningCollector` collects
		                                       the :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel.Declaration import Alias
		from pyVHDLModel.Interface   import GenericTypeInterfaceItem
		from pyVHDLModel.Type        import AccessType, BaseType, FullType

		symbol._reference = None
		name =              symbol._name
		if isinstance(name, AttributeName):
			if (typeOrSubtype := name.Denote(self, place, symbol)) is not None:
				symbol._reference = typeOrSubtype

			return

		if len(declarations := self.LookupName(place, symbol, name, UnresolvedTypeMarkWarning)) == 0:
			return

		declaration = declarations[0]
		if isinstance(declaration, Alias) and isinstance(declaration._name._reference, BaseType):
			declaration = declaration._name._reference
		elif isinstance(declaration, GenericTypeInterfaceItem) and declaration._original is not None:
			# The copy of a generic type in a package instantiation denotes the actual (IEEE Std 1076-2008, 4.9).
			declaration = declaration._parent.MapToInstance(declaration)

		if not isinstance(declaration, BaseType):
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Type mark '{name!s}' doesn't denote a type or subtype (found: {declaration.__class__.__name__}).",
				symbol=symbol,
				place=place,
				namespaces=(self._namespace, )
			))
			return
		elif (
			isinstance(declaration, FullType) and not isinstance(place, AccessType)
			and declaration._parent is (region := place._parent)
		):
			if isinstance(region, DeclarativeRegionMixin):
				for item in region._Declarations():
					if item is declaration:
						break
					elif item is place:
						WarningCollector.Raise(UnresolvedTypeMarkWarning(
							f"Type mark '{name!s}' denotes an incomplete type, which only an access type may use.",
							symbol=symbol,
							place=place,
							namespaces=(self._namespace, )
						))
						return

		symbol._reference = declaration

	def ResolveModeView(
		self,
		place:  ModelEntity,
		symbol: ModeViewSymbol
	) -> None:
		"""
		Resolve a mode view name at its place in this region and set the symbol's reference (VHDL-2019).

		.. rubric:: Algorithm

		1. Clear the symbol's reference.
		2. An attribute name ``V'converse`` (IEEE Std 1076-2019, 16.2.8) denotes the converse of the mode view its prefix
		   denotes: the attribute name's kind becomes :attr:`~pyVHDLModel.Name.AttributeKind.ModeView`, its prefix is looked
		   up. The prefix can be such an attribute name itself, e.g. ``V'converse'converse``.
		3. Look up the simple name or selected name, e.g. ``work.pkg.V`` (:meth:`LookupName`).
		4. An alias is replaced by what its name references, until it is no alias: the mode view of ``alias A is V;``, the
		   converse of a mode view (:class:`~pyVHDLModel.Interface.ConverseModeView`) of ``alias A is V'converse;``
		   (:meth:`Alias.ResolveReferences <pyVHDLModel.Declaration.Alias.ResolveReferences>`), or another alias.
		5. If it is a mode view (:class:`~pyVHDLModel.Interface.ModeViewMixin`), a mode view declaration or a converse of a
		   mode view, it becomes the symbol's reference; for ``'converse``, a new converse of it
		   (:meth:`ModeViewMixin.Converse <pyVHDLModel.Interface.ModeViewMixin.Converse>`) does, one level per
		   ``'converse``.

		:param place:                          The declaration containing the mode view name, e.g. a port.
		:param symbol:                         The mode view name.
		:raises UnhandledCriticalWarningError: If the mode view name is an attribute name of another attribute than
		                                       ``'converse``, isn't a simple or a selected name, isn't visible, is
		                                       ambiguous, has a prefix, which isn't a visible package, denotes an alias,
		                                       whose name isn't resolved, or denotes no mode view, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedModeViewWarning`.
		"""
		from pyVHDLModel.Declaration import Alias
		from pyVHDLModel.Interface   import ModeViewMixin

		symbol._reference = None
		name =              symbol._name
		converseCount =     0
		while isinstance(name, AttributeName):
			if name._predefinedAttribute is not PredefinedAttribute.Converse:
				WarningCollector.Raise(UnresolvedModeViewWarning(
					f"Mode view '{symbol._name!s}' isn't a mode view name or its attribute 'converse.",
					symbol=symbol,
					place=place,
					namespaces=(self._namespace, )
				))
				return

			name._kind =     AttributeKind.ModeView
			converseCount += 1
			name =           name._prefix

		if not isinstance(name, (SimpleName, SelectedName)):
			WarningCollector.Raise(UnresolvedModeViewWarning(
				f"Mode view '{symbol._name!s}' isn't a simple name or a selected name.",
				symbol=symbol,
				place=place,
				namespaces=(self._namespace, )
			))
			return
		elif len(declarations := self.LookupName(place, symbol, name, UnresolvedModeViewWarning)) == 0:
			return

		declaration = declarations[0]
		while isinstance(declaration, Alias):
			if (aliased := declaration._name._reference) is None:
				WarningCollector.Raise(UnresolvedModeViewWarning(
					f"Name of alias '{declaration._identifier}' of mode view '{symbol._name!s}' isn't resolved.",
					symbol=symbol,
					place=place,
					namespaces=(self._namespace, )
				))
				return

			declaration = aliased

		if not isinstance(declaration, ModeViewMixin):
			WarningCollector.Raise(UnresolvedModeViewWarning(
				f"Mode view '{symbol._name!s}' doesn't denote a mode view (found: {declaration.__class__.__name__}).",
				symbol=symbol,
				place=place,
				namespaces=(self._namespace, )
			))
			return

		for _ in range(converseCount):
			declaration = declaration.Converse()

		symbol._reference = declaration

	def _ConnectParentNamespace(self, parent: ModelEntity) -> None:
		"""
		Connect this region's namespace to the namespace of the enclosing declarative region.

		A declaration of this region then hides a same-named declaration of the enclosing region. A parent, which isn't a
		declarative region (e.g. a subprogram of an interface list), has no namespace to connect to.

		:param parent: The new parent of this region.
		"""
		if isinstance(parent, DeclarativeRegionMixin):
			self._namespace.ParentNamespace = parent._namespace

	def _AddToNamespace(self, element: NamedEntityMixin | MultipleNamedEntityMixin) -> None:
		"""
		Add an element's identifiers to this region's namespace.

		Nothing is added to a region not indexed yet: :meth:`IndexDeclaredItems` adds the element later. A generic
		subprogram is an overload (:meth:`_AddOverloadToNamespace`).

		:param element: The named element to add, e.g. an interface item.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure

		if not self._areDeclaredItemsIndexed:
			return
		elif isinstance(element, (Function, Procedure)):
			self._AddOverloadToNamespace(element)
			return

		for normalizedIdentifier in element.NormalizedIdentifiers:
			self._namespace.AddElement(normalizedIdentifier, element)

	def _RemoveFromNamespace(self, element: NamedEntityMixin | MultipleNamedEntityMixin) -> None:
		"""
		Remove an element's identifiers from this region's namespace.

		Nothing is removed from a region not indexed yet, as its namespace doesn't contain the element. A generic
		subprogram is an overload (:meth:`_RemoveOverloadFromNamespace`). The namespace is checked for every identifier
		before it's changed.

		:param element:              The named element to remove, e.g. an interface item.
		:raises NotInNamespaceError: If the region is indexed, and an identifier of the element isn't declared in the
		                             namespace.
		:raises NotInNamespaceError: If the region is indexed, and an identifier of the element refers to another element,
		                             e.g. a duplicate declaration.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure

		if not self._areDeclaredItemsIndexed:
			return
		elif isinstance(element, (Function, Procedure)):
			self._RemoveOverloadFromNamespace(element)
			return

		normalizedIdentifiers = element.NormalizedIdentifiers
		elements =              self._namespace.Elements
		for normalizedIdentifier in normalizedIdentifiers:
			if elements.get(normalizedIdentifier) is not element:
				# raises NotInNamespaceError, naming the reason
				self._namespace.RemoveElement(normalizedIdentifier, element)

		for normalizedIdentifier in normalizedIdentifiers:
			self._namespace.RemoveElement(normalizedIdentifier, element)

	def _AddOverloadToNamespace(self, item: NamedEntityMixin | MultipleNamedEntityMixin) -> None:
		"""
		Add a function or procedure to the namespace, if it's the overload declared last.

		The namespace keeps one entry per identifier: the overload declared last, as after :meth:`IndexDeclaredItems`, which
		adds interface items first, then declared items (:meth:`_Declarations`).

		:param item: The function or procedure, already an interface item or declared item of this region.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure

		normalizedIdentifier = item._normalizedIdentifier
		overloads = [
			declaration for declaration in self._Declarations()
			if isinstance(declaration, (Function, Procedure)) and declaration._normalizedIdentifier == normalizedIdentifier
		]
		if overloads[-1] is item:
			self._namespace.AddElement(normalizedIdentifier, item, overloadable=True)

	def _RemoveOverloadFromNamespace(self, item: NamedEntityMixin | MultipleNamedEntityMixin) -> None:
		"""
		Remove a function or procedure from the namespace.

		Removing the overload the namespace refers to, the namespace refers to the remaining overload declared last
		(:meth:`_Declarations`), or the identifier is removed, if no overload remains. Removing another overload leaves the
		namespace unchanged. The namespace is checked before it's changed.

		:param item:                 The function or procedure, still an interface item or declared item of this region.
		:raises NotInNamespaceError: If the identifier isn't declared in the namespace.
		:raises NotInNamespaceError: If the identifier refers to an element, which is no overload, e.g. a duplicate
		                             declaration.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure

		normalizedIdentifier = item._normalizedIdentifier
		entry =                self._namespace.Elements.get(normalizedIdentifier)
		if entry is item:
			remaining = [
				declaration for declaration in self._Declarations()
				if declaration is not item
				and isinstance(declaration, (Function, Procedure))
				and declaration._normalizedIdentifier == normalizedIdentifier
			]
			if len(remaining) == 0:
				self._namespace.RemoveElement(normalizedIdentifier, item)
			else:
				self._namespace.AddElement(normalizedIdentifier, remaining[-1], overloadable=True)
		elif entry is None or not entry.IsOverloadable:
			# raises NotInNamespaceError, naming the reason
			self._namespace.RemoveElement(normalizedIdentifier, item)

	def _SharedRegions(self) -> tuple[DeclarativeRegionMixin, ...]:
		"""
		Return the other language constructs forming one declarative region with this one.

		An entity and each of its architectures form one declarative region, as do a package and its body. Derived classes
		override it.

		:returns: An empty tuple.
		"""
		return ()

	def _MayShareIdentifier(self, item: ModelEntity, existing: ModelEntity) -> bool:
		"""
		Check if two declarations may share an identifier in one declarative region.

		Subprograms are overloadable. A protected type body completes its protected type, a full type completes its
		incomplete type, and a constant completes its deferred constant.

		:param item:     The new declaration.
		:param existing: The existing declaration.
		:returns:        ``True``, if both declarations may share an identifier.
		"""
		from pyVHDLModel.Interface import InterfaceItemMixin
		from pyVHDLModel.Type      import FullType, AnonymousType, ProtectedType, ProtectedTypeBody

		return (
			(item.IsOverloadable and existing.IsOverloadable)
			or (isinstance(item, ProtectedTypeBody) and isinstance(existing, ProtectedType))
			or (isinstance(item, ProtectedType) and isinstance(existing, ProtectedTypeBody))
			or (isinstance(item, FullType) and isinstance(existing, AnonymousType))
			or (isinstance(item, AnonymousType) and isinstance(existing, FullType))
			or (
				isinstance(item, Constant) and not isinstance(item, InterfaceItemMixin)
				and isinstance(existing, DeferredConstant)
			)
			or (
				isinstance(item, DeferredConstant)
				and isinstance(existing, Constant) and not isinstance(existing, InterfaceItemMixin)
			)
		)

	def _ClashingDeclarations(self, item: ModelEntity) -> tuple[ModelEntity, ...]:
		"""
		Return the declarations sharing an identifier with the given item, which may not share it.

		The declarations (:meth:`_Declarations`) and the labeled statements (``_Labels()``) of this declarative region and
		of the language constructs sharing it (:meth:`_SharedRegions`) are searched: a statement label is declared
		implicitly. Items imported into the namespace (e.g. by a use clause) are no declarations.

		:param item: The new declaration, or the new labeled statement.
		:returns:    A tuple containing the clashing declarations of this region, then those of the regions sharing it; of
		             each region the interface items first, then the declared items in declaration order, then the labeled
		             statements.
		"""
		if len(names := set(normalizedDeclaredNamesOf(item))) == 0:
			return ()

		return tuple(
			declaration
			for region in (self, *self._SharedRegions())
			for declaration in region._DeclarationsNamed(names)
			if declaration is not item and not self._MayShareIdentifier(item, declaration)
		)

	def _DeclarationsNamed(self, names: set[str]) -> list[ModelEntity]:
		"""
		Return the declarations (:meth:`_Declarations`) and the labeled statements (``_Labels()``) of this declarative
		region declaring one of the given names.

		A region with a declarative part finds its declared items by an index (:class:`DeclarationRegionMixin`).

		:param names: The normalized names.
		:returns:     List of declarations, in the order of :meth:`_Declarations`, then labeled statements.
		"""
		return [
			declaration
			for declaration in (*self._Declarations(), *self._Labels())
			if not names.isdisjoint(normalizedDeclaredNamesOf(declaration))
		]


@export
class DeclarativePartMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=(
		"_namespace",
		"_functions",
		"_procedures",
		"_declaredItems",
		"_areDeclaredItemsIndexed",
		"_Declarations",
		"_IndexDeclaredItem",
		"_UnindexDeclaredItem",
		"IndexDeclaredItems",
		"_ClashingDeclarations",
		"_AddOverloadToNamespace",
		"_RemoveOverloadFromNamespace"
	)
):
	"""
	A mixin-class for language constructs with a declarative part.

	A declarative part lists the declared items of a declarative region, e.g. the declarations of an architecture before
	its ``begin``. It carries the mutators for declared items (e.g. :meth:`AddDeclaredItem`) and the hooks for declared
	items no region handles itself.

	The host class provides the declared items ``_declaredItems``, the lookup tables ``_functions`` and ``_procedures``,
	and the methods ``_IndexDeclaredItem(item)``, ``_UnindexDeclaredItem(item)`` and ``IndexDeclaredItems()``. The
	declarative region the declared items belong to (:class:`DeclarativeRegionMixin`) provides the namespace and the
	checks for clashing declarations.

	.. seealso::

	   * :class:`Declaration region mixin <pyVHDLModel.Regions.DeclarationRegionMixin>`
	   * :class:`Declarative region mixin <pyVHDLModel.Regions.DeclarativeRegionMixin>`
	"""
	_DECLARED_ITEM_TYPES: ClassVar[tuple[type, ...]]  #: Accepted classes of declared items (:mod:`pyVHDLModel`).

	_declaredItemsByName: Nullable[dict[str, list[ModelEntity]]]  #: Declared items by normalized name, or ``None``.

	def __init__(self) -> None:
		"""
		Initializes a declarative part: its index of declared items by name is built on first use.
		"""
		self._declaredItemsByName = None

	def _InterfaceDeclarations(self) -> tuple[ModelEntity, ...]:
		"""
		Return the interface items sharing the declarative region of this declarative part.

		Host classes with interface items override this method, e.g. an entity returns its generics and ports;
		:meth:`_Declarations` lists them first.

		:returns: An empty tuple.
		"""
		return ()

	def _DeclaredItemsNamed(self, names: Collection[str]) -> list[ModelEntity]:
		"""
		Return the declared items declaring one of the given names, found by an index (:attr:`_declaredItemsByName`).

		The index is built from the declared items on first use. Appending a declared item extends it; inserting one
		elsewhere, removing, moving or splitting one drops it, so it's built again on the next use.

		:param names: The normalized names, each once.
		:returns:     List of declared items, in declaration order.
		"""
		if (index := self._declaredItemsByName) is None:
			self._declaredItemsByName = index = {}
			for item in self._declaredItems:
				for name in normalizedDeclaredNamesOf(item):
					if (items := index.get(name)) is None:
						index[name] = [item]
					else:
						items.append(item)

		if len(names) == 1:
			return list(index.get(next(iter(names)), ()))

		found = {id(item) for name in names for item in index.get(name, ())}
		if len(found) == 0:
			return []

		return [item for item in self._declaredItems if id(item) in found]

	def _IndexOtherDeclaredItem(self, item: ModelEntity) -> None:
		"""
		Hook for declared items the region doesn't handle itself. Derived classes may override it.

		An alias, an attribute declaration, a mode view declaration and a package (also a package instantiation) declared in
		the region are added to the namespace, without a lookup table.

		:param item: The declared item.
		"""
		from pyVHDLModel.Declaration import Alias, Attribute
		from pyVHDLModel.DesignUnit  import Package
		from pyVHDLModel.Interface   import ModeViewDeclaration

		if isinstance(item, (Alias, Attribute, ModeViewDeclaration, Package)):
			self._namespace.AddElement(item._normalizedIdentifier, item, overloadable=item.IsOverloadable)

	def _UnindexOtherDeclaredItem(self, item: ModelEntity) -> None:
		"""
		Hook to remove declared items the region doesn't handle itself. Derived classes may override it.

		An alias, an attribute declaration, a mode view declaration and a package are removed from the namespace.

		:param item:                 The declared item.
		:raises NotInNamespaceError: If the item is an alias, an attribute declaration, a mode view declaration or a
		                             package, which isn't declared in the namespace.
		"""
		from pyVHDLModel.Declaration import Alias, Attribute
		from pyVHDLModel.DesignUnit  import Package
		from pyVHDLModel.Interface   import ModeViewDeclaration

		if isinstance(item, (Alias, Attribute, ModeViewDeclaration, Package)):
			self._namespace.RemoveElement(item._normalizedIdentifier, item)

	def _RemoveDeclaredItemsFromNamespace(self) -> None:
		"""
		Remove all declared items of this region from its namespace.

		Interface items of this region and items imported from elsewhere (e.g. by a use clause) are kept.
		"""
		from pyVHDLModel.Interface import InterfaceItemMixin

		for normalizedIdentifier, element in list(self._namespace.Elements.items()):
			if not isinstance(element, InterfaceItemMixin) and element._parent is self:
				self._namespace.RemoveElement(normalizedIdentifier, element)

	def _RemoveDeclaredItemEntries(
		self,
		lookupTable: dict[str, Any],
		item:        NamedEntityMixin | MultipleNamedEntityMixin
	) -> None:
		"""
		Remove a declared item's entries from a lookup table and from the namespace.

		Every identifier is checked before anything is removed.

		:param lookupTable:          The lookup table matching the declared item's kind.
		:param item:                 The declared item.
		:raises NotInNamespaceError: If an identifier of the declared item isn't declared in the namespace.
		:raises NotInNamespaceError: If an identifier of the declared item refers to another element, e.g. a duplicate
		                             declaration.
		"""
		normalizedIdentifiers = item.NormalizedIdentifiers
		elements =              self._namespace.Elements
		for normalizedIdentifier in normalizedIdentifiers:
			if elements.get(normalizedIdentifier) is not item:
				# raises NotInNamespaceError, naming the reason
				self._namespace.RemoveElement(normalizedIdentifier, item)

		for normalizedIdentifier in normalizedIdentifiers:
			del lookupTable[normalizedIdentifier]
			self._namespace.RemoveElement(normalizedIdentifier, item)

	def _IndexOverload(self, item: NamedEntityMixin | MultipleNamedEntityMixin) -> None:
		"""
		Add an inserted function or procedure to its lookup table and to the namespace.

		The list of overloads follows the declaration order. The namespace is updated by :meth:`_AddOverloadToNamespace`.

		:param item: The inserted function or procedure.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure

		kind =                 Function if isinstance(item, Function) else Procedure
		lookupTable =          self._functions if kind is Function else self._procedures
		normalizedIdentifier = item._normalizedIdentifier
		lookupTable[normalizedIdentifier] = [
			declaration for declaration in self._declaredItems
			if isinstance(declaration, kind) and declaration._normalizedIdentifier == normalizedIdentifier
		]

		self._AddOverloadToNamespace(item)

	def _UnindexOverload(self, item: NamedEntityMixin | MultipleNamedEntityMixin) -> None:
		"""
		Remove a function or procedure from its lookup table and from the namespace.

		The namespace is updated first, by :meth:`_RemoveOverloadFromNamespace`.

		:param item:                 The function or procedure to remove, still a declared item of this region.
		:raises NotInNamespaceError: If the identifier isn't declared in the namespace.
		:raises NotInNamespaceError: If the identifier refers to an element, which is no overload, e.g. a duplicate
		                             declaration.
		"""
		from pyVHDLModel.Subprogram import Function

		self._RemoveOverloadFromNamespace(item)

		normalizedIdentifier = item._normalizedIdentifier
		lookupTable =          self._functions if isinstance(item, Function) else self._procedures
		overloads =            lookupTable[normalizedIdentifier]
		overloads.remove(item)
		if len(overloads) == 0:
			del lookupTable[normalizedIdentifier]

	def _DeclaredItemsSharingIdentifiers(self, declaredItem: ModelEntity) -> list[ModelEntity]:
		"""
		Return the other declared items of this region sharing an identifier with the given declared item.

		:param declaredItem: The declared item.
		:returns:            List of declared items, in declaration order.
		"""
		if not isinstance(declaredItem, (NamedEntityMixin, MultipleNamedEntityMixin)):
			return []

		return [
			item for item in self._DeclaredItemsNamed(declaredItem.NormalizedIdentifiers)
			if item is not declaredItem and isinstance(item, (NamedEntityMixin, MultipleNamedEntityMixin))
		]

	def AddDeclaredItem(self, declaredItem: ModelEntity) -> None:
		"""
		Add a declared item at the end of the declarative region.

		The declared item's parent is set to this declarative region. If the region is indexed, its identifiers are added
		to the region's namespace and to the lookup table matching its kind.

		:param declaredItem:               The declared item to add.
		:raises ValueError:                If parameter 'declaredItem' is ``None``.
		:raises TypeError:                 If parameter 'declaredItem' is not a declaration allowed in this declarative
		                                   region.
		:raises AlreadyInDesignError:      If parameter 'declaredItem' already has a parent.
		:raises DuplicateDeclarationError: If an existing declaration of the declarative region shares an
		                                   identifier with the declared item.

		.. seealso::

		   :meth:`InsertDeclaredItem`
		      |rarr| Insert a declared item at a position of the declarative region.
		   :meth:`RemoveDeclaredItem`
		      |rarr| Remove a declared item from the declarative region.
		"""
		self.InsertDeclaredItem(len(self._declaredItems), declaredItem)

	def InsertDeclaredItem(self, index: int, declaredItem: ModelEntity) -> None:
		"""
		Insert a declared item at a position of the declarative region.

		The declared item's parent is set to this declarative region. If the region is indexed, its identifiers are added
		to the region's namespace and to the lookup table matching its kind.

		An identifier is declared once per declarative region: interface items and declared items count, including those of
		the language construct sharing the declarative region (an entity and its architecture, a package and its body).
		Subprograms are overloadable: a subprogram may share its identifier with other subprograms. A protected type body
		may share its identifier with its protected type, a full type with its incomplete type declaration, and a constant
		with its deferred constant. Items imported into the namespace (e.g. by a use clause) are hidden.

		:param index:                      Position, from ``0`` (first) to the number of declared items (append).
		                                   A negative index counts from the end, as for :meth:`list.insert`: ``-1``
		                                   inserts before the last declared item.
		:param declaredItem:               The declared item to insert.
		:raises ValueError:                If parameter 'index' is ``None``.
		:raises TypeError:                 If parameter 'index' is not of type :class:`int`.
		:raises ValueError:                If parameter 'index' is out of range.
		:raises ValueError:                If parameter 'declaredItem' is ``None``.
		:raises TypeError:                 If parameter 'declaredItem' is not a declaration allowed in this declarative
		                                   region.
		:raises AlreadyInDesignError:      If parameter 'declaredItem' already has a parent.
		:raises DuplicateDeclarationError: If an existing declaration of the declarative region shares an
		                                   identifier with the declared item.

		.. seealso::

		   :meth:`AddDeclaredItem`
		      |rarr| Add a declared item at the end of the declarative region.
		   :meth:`InsertDeclaredItemBefore`
		      |rarr| Insert a declared item before another declared item.
		   :meth:`InsertDeclaredItemAfter`
		      |rarr| Insert a declared item after another declared item.
		   :meth:`RemoveDeclaredItem`
		      |rarr| Remove a declared item from the declarative region.
		   :meth:`MoveDeclaredItem`
		      |rarr| Move a declared item to a position of the declarative region.
		"""
		from pyVHDLModel.DesignUnit import Component
		from pyVHDLModel.Interface  import InterfaceItemMixin
		from pyVHDLModel.Subprogram import Function, Procedure
		from pyVHDLModel.Type       import BaseType, Subtype

		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not (-len(self._declaredItems) <= index <= len(self._declaredItems)):
			ex = ValueError(f"Parameter 'index' is out of range {-len(self._declaredItems)}..{len(self._declaredItems)}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		if declaredItem is None:
			raise ValueError("Parameter 'declaredItem' is None.")
		elif not isinstance(declaredItem, self._DECLARED_ITEM_TYPES) or isinstance(declaredItem, InterfaceItemMixin):
			ex = TypeError(f"Parameter 'declaredItem' is not a declaration allowed in {getTypeName(self)}.")
			ex.add_note(f"Got type '{getFullyQualifiedName(declaredItem)}'.")
			raise ex
		elif declaredItem._parent is not None:
			identifiers = ""
			if isinstance(declaredItem, (NamedEntityMixin, MultipleNamedEntityMixin)):
				identifiers = f" '{', '.join(declaredItem.Identifiers)}'"
			ex = AlreadyInDesignError(
				f"{getTypeName(declaredItem)}{identifiers} already has a parent.",
				element=declaredItem,
				parent=declaredItem._parent
			)
			ex.add_note(f"Remove it from its {getTypeName(declaredItem._parent)} first.")
			raise ex

		if len(clashes := self._ClashingDeclarations(declaredItem)) > 0:
			existingIdentifiers = normalizedDeclaredNamesOf(clashes[0])
			newIdentifiers =      zip(declaredItem.Identifiers, declaredItem.NormalizedIdentifiers)
			identifier = next(
				name for name, normalizedName in newIdentifiers if normalizedName in existingIdentifiers
			)

			if isinstance(declaredItem, Subtype):
				errorClass = DuplicateSubtypeError
			elif isinstance(declaredItem, BaseType):
				errorClass = DuplicateTypeError
			elif isinstance(declaredItem, (Function, Procedure)):
				errorClass = DuplicateSubprogramError
			elif isinstance(declaredItem, BaseConstant):
				errorClass = DuplicateConstantError
			elif isinstance(declaredItem, Signal):
				errorClass = DuplicateSignalError
			elif isinstance(declaredItem, (Variable, SharedVariable)):
				errorClass = DuplicateVariableError
			elif isinstance(declaredItem, File):
				errorClass = DuplicateFileError
			elif isinstance(declaredItem, Component):
				errorClass = DuplicateComponentError
			else:
				errorClass = DuplicateDeclarationError
			region = clashes[0]._parent
			while not isinstance(region, DeclarativeRegionMixin):
				region = region._parent
			ex = errorClass(
				f"{getTypeName(region)} already declares '{identifier}'.",
				identifier=identifier,
				namespace=self._namespace,
				element=declaredItem,
				existing=clashes[0]
			)
			ex.add_note(f"Existing declaration is of type '{getFullyQualifiedName(clashes[0])}'.")
			raise ex

		if (byName := self._declaredItemsByName) is not None:
			if index == len(self._declaredItems):
				for name in normalizedDeclaredNamesOf(declaredItem):
					if (items := byName.get(name)) is None:
						byName[name] = [declaredItem]
					else:
						items.append(declaredItem)
			else:
				self._declaredItemsByName = None

		self._declaredItems.insert(index, declaredItem)
		declaredItem.Parent = self
		if self._areDeclaredItemsIndexed:
			if isinstance(declaredItem, (Function, Procedure)):
				self._IndexOverload(declaredItem)
			else:
				self._IndexDeclaredItem(declaredItem)

	def InsertDeclaredItemBefore(self, declaredItem: ModelEntity, before: ModelEntity) -> None:
		"""
		Insert a declared item before another declared item.

		The declared item's parent is set to this declarative region. If the region is indexed, its identifiers are added
		to the region's namespace and to the lookup table matching its kind.

		:param declaredItem:               The declared item to insert.
		:param before:                     The declared item of this declarative region to insert before.
		:raises ValueError:                If parameter 'declaredItem' is ``None``.
		:raises TypeError:                 If parameter 'declaredItem' is not a declaration allowed in this declarative
		                                   region.
		:raises AlreadyInDesignError:      If parameter 'declaredItem' already has a parent.
		:raises ValueError:                If parameter 'before' is ``None``.
		:raises TypeError:                 If parameter 'before' is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises NotAChildError:            If parameter 'before' is not a declared item of this declarative region.
		:raises DuplicateDeclarationError: If an existing declaration of the declarative region shares an
		                                   identifier with the declared item.

		.. seealso::

		   :meth:`InsertDeclaredItem`
		      |rarr| Insert a declared item at a position of the declarative region.
		   :meth:`InsertDeclaredItemAfter`
		      |rarr| Insert a declared item after another declared item.
		"""
		if before is None:
			raise ValueError("Parameter 'before' is None.")
		elif not isinstance(before, ModelEntity):
			ex = TypeError("Parameter 'before' is not of type 'ModelEntity'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(before)}'.")
			raise ex

		for index, item in enumerate(self._declaredItems):
			if item is before:
				break
		else:
			identifiers = ""
			if isinstance(before, (NamedEntityMixin, MultipleNamedEntityMixin)):
				identifiers = f" '{', '.join(before.Identifiers)}'"
			raise NotAChildError(
				f"{getTypeName(before)}{identifiers} is not a declared item of this {getTypeName(self)}.",
				element=before,
				parent=self
			)

		self.InsertDeclaredItem(index, declaredItem)

	def InsertDeclaredItemAfter(self, declaredItem: ModelEntity, after: ModelEntity) -> None:
		"""
		Insert a declared item after another declared item.

		The declared item's parent is set to this declarative region. If the region is indexed, its identifiers are added
		to the region's namespace and to the lookup table matching its kind.

		:param declaredItem:               The declared item to insert.
		:param after:                      The declared item of this declarative region to insert after.
		:raises ValueError:                If parameter 'declaredItem' is ``None``.
		:raises TypeError:                 If parameter 'declaredItem' is not a declaration allowed in this declarative
		                                   region.
		:raises AlreadyInDesignError:      If parameter 'declaredItem' already has a parent.
		:raises ValueError:                If parameter 'after' is ``None``.
		:raises TypeError:                 If parameter 'after' is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises NotAChildError:            If parameter 'after' is not a declared item of this declarative region.
		:raises DuplicateDeclarationError: If an existing declaration of the declarative region shares an
		                                   identifier with the declared item.

		.. seealso::

		   :meth:`InsertDeclaredItem`
		      |rarr| Insert a declared item at a position of the declarative region.
		   :meth:`InsertDeclaredItemBefore`
		      |rarr| Insert a declared item before another declared item.
		"""
		if after is None:
			raise ValueError("Parameter 'after' is None.")
		elif not isinstance(after, ModelEntity):
			ex = TypeError("Parameter 'after' is not of type 'ModelEntity'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(after)}'.")
			raise ex

		for index, item in enumerate(self._declaredItems):
			if item is after:
				break
		else:
			identifiers = ""
			if isinstance(after, (NamedEntityMixin, MultipleNamedEntityMixin)):
				identifiers = f" '{', '.join(after.Identifiers)}'"
			raise NotAChildError(
				f"{getTypeName(after)}{identifiers} is not a declared item of this {getTypeName(self)}.",
				element=after,
				parent=self
			)

		self.InsertDeclaredItem(index + 1, declaredItem)

	def RemoveDeclaredItem(self, declaredItem: ModelEntity) -> None:
		"""
		Remove a declared item from the declarative region.

		The declared item is detached: its parent is cleared. If the region is indexed, the declared item's identifiers are
		removed from the region's namespace and from the lookup table matching its kind first; they are checked before
		anything is changed. The declared item itself is unchanged and can be added to another declarative region, or
		inserted at another position.

		The namespace refers to the overload declared last: removing it, the namespace refers to the remaining overload
		declared last. If another declaration shares an identifier with the declared item (e.g. a duplicate declaration
		read by a parser), the region is indexed again (:meth:`IndexDeclaredItems`) after the removal.

		:param declaredItem:         The declared item to remove.
		:raises ValueError:          If parameter 'declaredItem' is ``None``.
		:raises TypeError:           If parameter 'declaredItem' is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises NotAChildError:      If parameter 'declaredItem' is not a declared item of this declarative region.
		:raises NotInNamespaceError: If the region is indexed, and an identifier of the declared item isn't declared in
		                             its namespace.
		:raises NotInNamespaceError: If the region is indexed, and an identifier of the declared item refers to another
		                             declaration, e.g. a duplicate declaration.

		.. seealso::

		   :meth:`AddDeclaredItem`
		      |rarr| Add a declared item at the end of the declarative region.
		   :meth:`InsertDeclaredItem`
		      |rarr| Insert a declared item at a position of the declarative region.
		   :meth:`MoveDeclaredItem`
		      |rarr| Move a declared item to a position of the declarative region.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure

		if declaredItem is None:
			raise ValueError("Parameter 'declaredItem' is None.")
		elif not isinstance(declaredItem, ModelEntity):
			ex = TypeError("Parameter 'declaredItem' is not of type 'ModelEntity'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(declaredItem)}'.")
			raise ex

		for index, item in enumerate(self._declaredItems):
			if item is declaredItem:
				break
		else:
			identifiers = ""
			if isinstance(declaredItem, (NamedEntityMixin, MultipleNamedEntityMixin)):
				identifiers = f" '{', '.join(declaredItem.Identifiers)}'"
			raise NotAChildError(
				f"{getTypeName(declaredItem)}{identifiers} is not a declared item of this {getTypeName(self)}.",
				element=declaredItem,
				parent=self
			)

		reindex = False
		if self._areDeclaredItemsIndexed:
			isOverload = isinstance(declaredItem, (Function, Procedure))
			reindex = any(
				not (isOverload and isinstance(item, (Function, Procedure)))
				for item in self._DeclaredItemsSharingIdentifiers(declaredItem)
			)
			self._UnindexDeclaredItem(declaredItem)

		del self._declaredItems[index]
		self._declaredItemsByName = None
		declaredItem._parent =      None

		if reindex:
			self.IndexDeclaredItems()

	def MoveDeclaredItem(self, declaredItem: ModelEntity, index: int) -> None:
		"""
		Move a declared item to a position of the declarative region.

		The declared item stays a declared item of this declarative region: only the order of the declared items changes.

		If the region is indexed, the lookup tables and the namespace follow the new order: a list of overloads (e.g. in
		``Functions``) follows the declaration order, and the namespace refers to the overload declared last. If
		another declaration shares an identifier with the declared item (e.g. a duplicate declaration read by a parser),
		the region is indexed again (:meth:`IndexDeclaredItems`) after the move.

		:param declaredItem:    The declared item to move.
		:param index:           Position of the declared item after the move, from ``0`` (first) to the number of
		                        declared items minus one (last). A negative index counts from the end, as for a
		                        :class:`list` index: ``-1`` moves the declared item to the end.
		:raises ValueError:     If parameter 'declaredItem' is ``None``.
		:raises TypeError:      If parameter 'declaredItem' is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises NotAChildError: If parameter 'declaredItem' is not a declared item of this declarative region.
		:raises ValueError:     If parameter 'index' is ``None``.
		:raises TypeError:      If parameter 'index' is not of type :class:`int`.
		:raises ValueError:     If parameter 'index' is out of range.

		.. seealso::

		   :meth:`MoveDeclaredItemBefore`
		      |rarr| Move a declared item before another declared item.
		   :meth:`MoveDeclaredItemAfter`
		      |rarr| Move a declared item after another declared item.
		   :meth:`InsertDeclaredItem`
		      |rarr| Insert a declared item at a position of the declarative region.
		   :meth:`RemoveDeclaredItem`
		      |rarr| Remove a declared item from the declarative region.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure

		if declaredItem is None:
			raise ValueError("Parameter 'declaredItem' is None.")
		elif not isinstance(declaredItem, ModelEntity):
			ex = TypeError("Parameter 'declaredItem' is not of type 'ModelEntity'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(declaredItem)}'.")
			raise ex

		for currentIndex, item in enumerate(self._declaredItems):
			if item is declaredItem:
				break
		else:
			identifiers = ""
			if isinstance(declaredItem, (NamedEntityMixin, MultipleNamedEntityMixin)):
				identifiers = f" '{', '.join(declaredItem.Identifiers)}'"
			raise NotAChildError(
				f"{getTypeName(declaredItem)}{identifiers} is not a declared item of this {getTypeName(self)}.",
				element=declaredItem,
				parent=self
			)

		if index is None:
			raise ValueError("Parameter 'index' is None.")
		elif not isinstance(index, int):
			ex = TypeError("Parameter 'index' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex
		elif not (-len(self._declaredItems) <= index < len(self._declaredItems)):
			ex = ValueError(f"Parameter 'index' is out of range {-len(self._declaredItems)}..{len(self._declaredItems) - 1}.")
			ex.add_note(f"Got value '{index}'.")
			raise ex

		newIndex = index if index >= 0 else len(self._declaredItems) + index
		if newIndex == currentIndex:
			return

		reindex =   False
		overloads = False
		if self._areDeclaredItemsIndexed and len(sharingItems := self._DeclaredItemsSharingIdentifiers(declaredItem)) > 0:
			isOverload = isinstance(declaredItem, (Function, Procedure))
			reindex =    any(not (isOverload and isinstance(item, (Function, Procedure))) for item in sharingItems)
			overloads =  not reindex

		if overloads:
			self._RemoveOverloadFromNamespace(declaredItem)

		del self._declaredItems[currentIndex]
		self._declaredItems.insert(newIndex, declaredItem)
		self._declaredItemsByName = None

		if reindex:
			self.IndexDeclaredItems()
		elif overloads:
			self._IndexOverload(declaredItem)

	def MoveDeclaredItemBefore(self, declaredItem: ModelEntity, before: ModelEntity) -> None:
		"""
		Move a declared item before another declared item.

		The declared item stays a declared item of this declarative region: only the order of the declared items changes,
		as for :meth:`MoveDeclaredItem`. Moving a declared item before itself keeps it in place.

		:param declaredItem:    The declared item to move.
		:param before:          The declared item of this declarative region to move before.
		:raises ValueError:     If parameter 'declaredItem' is ``None``.
		:raises TypeError:      If parameter 'declaredItem' is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises NotAChildError: If parameter 'declaredItem' is not a declared item of this declarative region.
		:raises ValueError:     If parameter 'before' is ``None``.
		:raises TypeError:      If parameter 'before' is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises NotAChildError: If parameter 'before' is not a declared item of this declarative region.

		.. seealso::

		   :meth:`MoveDeclaredItem`
		      |rarr| Move a declared item to a position of the declarative region.
		   :meth:`MoveDeclaredItemAfter`
		      |rarr| Move a declared item after another declared item.
		"""
		if before is None:
			raise ValueError("Parameter 'before' is None.")
		elif not isinstance(before, ModelEntity):
			ex = TypeError("Parameter 'before' is not of type 'ModelEntity'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(before)}'.")
			raise ex

		for index, item in enumerate(self._declaredItems):
			if item is before:
				break
		else:
			identifiers = ""
			if isinstance(before, (NamedEntityMixin, MultipleNamedEntityMixin)):
				identifiers = f" '{', '.join(before.Identifiers)}'"
			raise NotAChildError(
				f"{getTypeName(before)}{identifiers} is not a declared item of this {getTypeName(self)}.",
				element=before,
				parent=self
			)

		precedes = any(item is declaredItem for item in self._declaredItems[:index])
		self.MoveDeclaredItem(declaredItem, index - 1 if precedes else index)

	def MoveDeclaredItemAfter(self, declaredItem: ModelEntity, after: ModelEntity) -> None:
		"""
		Move a declared item after another declared item.

		The declared item stays a declared item of this declarative region: only the order of the declared items changes,
		as for :meth:`MoveDeclaredItem`. Moving a declared item after itself keeps it in place.

		:param declaredItem:    The declared item to move.
		:param after:           The declared item of this declarative region to move after.
		:raises ValueError:     If parameter 'declaredItem' is ``None``.
		:raises TypeError:      If parameter 'declaredItem' is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises NotAChildError: If parameter 'declaredItem' is not a declared item of this declarative region.
		:raises ValueError:     If parameter 'after' is ``None``.
		:raises TypeError:      If parameter 'after' is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises NotAChildError: If parameter 'after' is not a declared item of this declarative region.

		.. seealso::

		   :meth:`MoveDeclaredItem`
		      |rarr| Move a declared item to a position of the declarative region.
		   :meth:`MoveDeclaredItemBefore`
		      |rarr| Move a declared item before another declared item.
		"""
		if after is None:
			raise ValueError("Parameter 'after' is None.")
		elif not isinstance(after, ModelEntity):
			ex = TypeError("Parameter 'after' is not of type 'ModelEntity'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(after)}'.")
			raise ex

		for index, item in enumerate(self._declaredItems):
			if item is after:
				break
		else:
			identifiers = ""
			if isinstance(after, (NamedEntityMixin, MultipleNamedEntityMixin)):
				identifiers = f" '{', '.join(after.Identifiers)}'"
			raise NotAChildError(
				f"{getTypeName(after)}{identifiers} is not a declared item of this {getTypeName(self)}.",
				element=after,
				parent=self
			)

		precedes = any(item is declaredItem for item in self._declaredItems[:index + 1])
		self.MoveDeclaredItem(declaredItem, index if precedes else index + 1)

	def SplitDeclaredItem(self, declaredItem: ModelEntity) -> tuple[ModelEntity, ...]:
		"""
		Split a declared item with an identifier list into one declaration per identifier.

		The declared item keeps its first identifier. For every other identifier, a new declaration is created by its
		``Copy()`` and inserted right after it, in list order; its parent is set to this declarative region. If the region
		is indexed, the namespace and lookup table entries of the other identifiers refer to the new declarations; they
		are checked before anything is changed. A declared item declaring one identifier is unchanged.

		:param declaredItem:         The declared item to split.
		:returns:                    A tuple containing the declarations, one per identifier in list order, starting with
		                             the split declared item.
		:raises ValueError:          If parameter 'declaredItem' is ``None``.
		:raises TypeError:           If parameter 'declaredItem' is not of type :class:`~pyVHDLModel.Base.ModelEntity`.
		:raises NotAChildError:      If parameter 'declaredItem' is not a declared item of this declarative region.
		:raises NotInNamespaceError: If the region is indexed, and an identifier of the declared item refers to another
		                             declaration, e.g. a duplicate declaration.

		.. seealso::

		   :meth:`~pyVHDLModel.Base.MultipleNamedEntityMixin.Split`
		      |rarr| Split a declaration with an identifier list.
		   :meth:`RemoveDeclaredItem`
		      |rarr| Remove a declared item from the declarative region.
		"""
		if declaredItem is None:
			raise ValueError("Parameter 'declaredItem' is None.")
		elif not isinstance(declaredItem, ModelEntity):
			ex = TypeError("Parameter 'declaredItem' is not of type 'ModelEntity'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(declaredItem)}'.")
			raise ex

		for index, item in enumerate(self._declaredItems):
			if item is declaredItem:
				break
		else:
			identifiers = ""
			if isinstance(declaredItem, (NamedEntityMixin, MultipleNamedEntityMixin)):
				identifiers = f" '{', '.join(declaredItem.Identifiers)}'"
			raise NotAChildError(
				f"{getTypeName(declaredItem)}{identifiers} is not a declared item of this {getTypeName(self)}.",
				element=declaredItem,
				parent=self
			)

		if not isinstance(declaredItem, MultipleNamedEntityMixin) or len(declaredItem._identifiers) == 1:
			return (declaredItem, )

		if self._areDeclaredItemsIndexed:
			self._UnindexDeclaredItem(declaredItem)

		declarations = declaredItem._SplitCopies()
		declaredItem._KeepIdentifier(0)
		self._declaredItems[index + 1:index + 1] = declarations
		for declaration in declarations:
			declaration.Parent = self

		self._declaredItemsByName = None

		if self._areDeclaredItemsIndexed:
			self._IndexDeclaredItem(declaredItem)
			for declaration in declarations:
				self._IndexDeclaredItem(declaration)

		return (declaredItem, *declarations)

	def _VisitDeclaredItems(self, visitor: Visitor) -> None:
		"""
		Walk the declared items in declaration order with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		for item in self._declaredItems:
			item.Visit(visitor)


@export
class DeclarationRegionMixin(DeclarativeRegionMixin, DeclarativePartMixin, mixin=True):
	"""
	A base-class for the concurrent, sequential and protected type declaration region mixins.

	It combines a declarative region (:class:`DeclarativeRegionMixin`) with its declarative part
	(:class:`DeclarativePartMixin`).

	The derived region mixin-class provides the namespace ``_namespace``, the declared items ``_declaredItems`` and the
	lookup tables ``_functions`` and ``_procedures``; it or the host class provides the methods ``_Declarations()``,
	``_IndexDeclaredItem(item)``, ``_UnindexDeclaredItem(item)`` and ``IndexDeclaredItems()``.

	.. seealso::

	   * :class:`Concurrent declaration region mixin <pyVHDLModel.Regions.ConcurrentDeclarationRegionMixin>`
	   * :class:`Sequential declaration region mixin <pyVHDLModel.Regions.SequentialDeclarationRegionMixin>`
	   * :class:`Protected type declaration region mixin <pyVHDLModel.Regions.ProtectedTypeDeclarationRegionMixin>`
	"""

	def __init__(self) -> None:
		"""
		Initializes a declaration region: a declarative region, which isn't indexed yet, and its declarative part.
		"""
		DeclarativeRegionMixin.__init__(self)
		DeclarativePartMixin.__init__(self)

	def _DeclarationsNamed(self, names: set[str]) -> list[ModelEntity]:
		"""
		Return the declarations and the labeled statements of this declaration region declaring one of the given names.

		The interface items (:meth:`~DeclarativePartMixin._InterfaceDeclarations`) and the labeled statements are searched,
		the declared items are found by their index (:meth:`~DeclarativePartMixin._DeclaredItemsNamed`), so a check for a
		new declaration doesn't visit every declared item.

		:param names: The normalized names.
		:returns:     List of declarations, interface items first, then declared items in declaration order, then labeled
		              statements.
		"""
		return [
			*(
				declaration
				for declaration in self._InterfaceDeclarations()
				if not names.isdisjoint(normalizedDeclaredNamesOf(declaration))
			),
			*self._DeclaredItemsNamed(names),
			*(
				statement
				for statement in self._Labels()
				if not names.isdisjoint(normalizedDeclaredNamesOf(statement))
			)
		]


@export
class WithoutStatementsMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin-class for language constructs with a declarative region, but without statements.

	It provides the labeled statements ``_Labels()`` and the nested declarative regions ``_IterateStatementRegions()`` the
	declaration region expects from its host class: none.

	.. seealso::

	   * :class:`Package <pyVHDLModel.DesignUnit.Package>`
	   * :class:`Package body <pyVHDLModel.DesignUnit.PackageBody>`
	   * :class:`Protected type <pyVHDLModel.Type.ProtectedType>`
	   * :class:`Protected type body <pyVHDLModel.Type.ProtectedTypeBody>`
	   * :class:`Component <pyVHDLModel.DesignUnit.Component>`
	"""

	def _Labels(self) -> tuple[ModelEntity, ...]:
		"""
		Return the labeled statements, whose labels are declared in this declarative region.

		:returns: An empty tuple.
		"""
		return ()

	def _IterateStatementRegions(self) -> Generator[DeclarativeRegionMixin, None, None]:
		"""
		Iterate the declarative regions nested in the statements of this declarative region.

		:returns: An empty generator.
		"""
		yield from ()


@export
class ConcurrentDeclarationRegionMixin(DeclarationRegionMixin, mixin=True):
	# FIXME: define list prefix type e.g. via Union
	"""
	A mixin-class for concurrent declaration regions.

	Entities, architectures, packages, blocks and generate bodies declare items concurrently. Beside
	the namespace, the region keeps a lookup table per kind of declared item (:data:`Types`,
	:data:`Signals`, :data:`Constants`, ...).

	.. seealso::

	   * :class:`Concurrent block statement <pyVHDLModel.Concurrent.ConcurrentBlockStatement>`
	   * :class:`Generate branch <pyVHDLModel.Concurrent.GenerateBranch>`
	   * :class:`Concurrent case <pyVHDLModel.Concurrent.ConcurrentCase>`
	   * :class:`For generate statement <pyVHDLModel.Concurrent.ForGenerateStatement>`
	   * :class:`Package <pyVHDLModel.DesignUnit.Package>`
	   * :class:`Package body <pyVHDLModel.DesignUnit.PackageBody>`
	   * :class:`Entity <pyVHDLModel.DesignUnit.Entity>`
	   * :class:`Architecture <pyVHDLModel.DesignUnit.Architecture>`
	   * :class:`Sequential declaration region <pyVHDLModel.Regions.SequentialDeclarationRegionMixin>`
	   * :class:`Namespace <pyVHDLModel.Namespace.Namespace>`
	"""
	_declaredItems:   list                        #: List of all declared items in this concurrent declaration region.
	_namespace:       Namespace                   #: The namespace of this concurrent declaration region.

	# _attributes:     dict[str, Attribute]
	# _aliases:        dict[str, Alias]
	_types:           dict[str, FullType]         #: Dictionary of all types declared in this concurrent declaration region.
	_subtypes:        dict[str, Subtype]          #: Dictionary of all subtypes declared in this concurrent declaration region.
	# _objects:        dict[str, Union[Constant, Variable, Signal]]
	_constants:       dict[str, Constant]         #: Dictionary of all constants declared in this concurrent declaration region.
	_signals:         dict[str, Signal]           #: Dictionary of all signals declared in this concurrent declaration region.
	_sharedVariables: dict[str, SharedVariable]   #: Dictionary of all shared variables declared in this concurrent declaration region.
	_files:           dict[str, File]             #: Dictionary of all files declared in this concurrent declaration region.
	# _subprograms:     dict[str, list[Subprogram]]  #: Dictionary of all subprograms declared in this concurrent declaration region.
	# FIXME: overloads are only collected into a list, not matched/resolved by signature.
	_functions:       dict[str, list[Function]]   #: Dictionary of all functions declared in this concurrent declaration region, indexed by name; each entry is a list of overloads.
	_procedures:      dict[str, list[Procedure]]  #: Dictionary of all procedures declared in this concurrent declaration region, indexed by name; each entry is a list of overloads.
	_components:      dict[str, Any]              #: Dictionary of all components declared in this concurrent declaration region.

	def __init__(
		self,
		namespaceName:          Nullable[str] = None,
		declaredItems:          Nullable[Iterable] = None,
		sharesRegionWithParent: bool = False
	) -> None:
		# TODO: extract to mixin
		"""
		Initializes a concurrent declaration region.

		:param namespaceName:          Optional, name of this region's namespace, usually the host's label or identifier.
		                               Default: ``None``.
		:param declaredItems:          Optional, list of all declared items in this concurrent declaration region.
		                               Default: ``None``, no declared items.
		:param sharesRegionWithParent: Optional, ``True`` if this region continues its parent's declarative region (an
		                               architecture its entity's, a package body its package's). Default: ``False``.
		"""
		DeclarationRegionMixin.__init__(self)

		self._namespace = Namespace(namespaceName, sharesRegionWithParent=sharesRegionWithParent)

		self._declaredItems = declaredItemList = []  # TODO: convert to dict
		if declaredItems is not None:
			for item in declaredItems:
				declaredItemList.append(item)
				item.Parent = self

		self._types =       {}
		self._subtypes =    {}
		# self._objects =     {}
		self._constants =   {}
		self._signals =     {}
		self._sharedVariables = {}
		self._files =       {}
		# self._subprograms = {}
		self._functions =   {}
		self._procedures =  {}
		self._components =  {}

	@readonly
	def DeclaredItems(self) -> list:
		"""
		Read-only property to access the declared items (:attr:`_declaredItems`).

		:returns: List of declared items.
		"""
		return self._declaredItems

	@readonly
	def Types(self) -> dict[str, FullType]:
		"""
		Read-only property to access the types (:attr:`_types`).

		:returns: Dictionary of types, indexed by normalized identifier.
		"""
		return self._types

	@readonly
	def Subtypes(self) -> dict[str, Subtype]:
		"""
		Read-only property to access the subtypes (:attr:`_subtypes`).

		:returns: Dictionary of subtypes, indexed by normalized identifier.
		"""
		return self._subtypes

	# @readonly
	# def Objects(self) -> dict[str, Union[Constant, SharedVariable, Signal, File]]:
	# 	return self._objects

	@readonly
	def Constants(self) -> dict[str, Constant]:
		"""
		Read-only property to access the constants (:attr:`_constants`).

		:returns: Dictionary of constants, indexed by normalized identifier.
		"""
		return self._constants

	@readonly
	def Signals(self) -> dict[str, Signal]:
		"""
		Read-only property to access the signals (:attr:`_signals`).

		:returns: Dictionary of signals, indexed by normalized identifier.
		"""
		return self._signals

	@readonly
	def SharedVariables(self) -> dict[str, SharedVariable]:
		"""
		Read-only property to access the shared variables (:attr:`_sharedVariables`).

		:returns: Dictionary of shared variables, indexed by normalized identifier.
		"""
		return self._sharedVariables

	@readonly
	def Files(self) -> dict[str, File]:
		"""
		Read-only property to access the files (:attr:`_files`).

		:returns: Dictionary of files, indexed by normalized identifier.
		"""
		return self._files

	# @readonly
	# def Subprograms(self) -> dict[str, Subprogram]:
	# 	return self._subprograms

	@readonly
	def Functions(self) -> dict[str, list[Function]]:
		"""
		Read-only property to access the functions (:attr:`_functions`).

		:returns: Dictionary of functions, indexed by normalized identifier; each entry is a list of overloads.
		"""
		return self._functions

	@readonly
	def Procedures(self) -> dict[str, list[Procedure]]:
		"""
		Read-only property to access the procedures (:attr:`_procedures`).

		:returns: Dictionary of procedures, indexed by normalized identifier; each entry is a list of overloads.
		"""
		return self._procedures

	@readonly
	def Components(self) -> dict[str, Any]:
		"""
		Read-only property to access the components (:attr:`_components`).

		:returns: Dictionary of components, indexed by normalized identifier.
		"""
		return self._components

	def _Declarations(self) -> tuple[ModelEntity, ...]:
		"""
		Return all declarations of this declarative region.

		A host class with interface items provides them (:meth:`~DeclarativePartMixin._InterfaceDeclarations`); they are
		listed first.

		:returns: A tuple containing the declarations: the interface items, then the declared items in declaration order.
		"""
		return (*self._InterfaceDeclarations(), *self._declaredItems)

	def IndexDeclaredItems(self) -> None:
		"""
		Index declared items listed in the concurrent declaration region.

		.. rubric:: Algorithm

		1. Clear all lookup tables and remove all declared items from :attr:`_namespace`. Interface items and imported
		   items stay in the namespace.
		2. Iterate all declared items:

		   * Every declared item is added to :attr:`_namespace`, except a protected type body.
		   * If the declared item is a :class:`~pyVHDLModel.Type.ProtectedTypeBody`, skip it: it completes its protected
		     type.
		   * If the declared item is a :class:`~pyVHDLModel.Type.FullType`, then add an entry to :attr:`_types`.
		   * If the declared item is a :class:`~pyVHDLModel.Type.Subtype`, then add an entry to :attr:`_subtypes`.
		   * If the declared item is a :class:`~pyVHDLModel.Subprogram.Function`, then add an entry to :attr:`_functions`.
		   * If the declared item is a :class:`~pyVHDLModel.Subprogram.Procedure`, then add an entry to :attr:`_procedures`.
		   * If the declared item is a :class:`~pyVHDLModel.Object.Constant`, then add an entry to :attr:`_constants`.
		   * If the declared item is a :class:`~pyVHDLModel.Object.Signal`, then add an entry to :attr:`_signals`.
		   * If the declared item is a :class:`~pyVHDLModel.Object.Variable`, TODO.
		   * If the declared item is a :class:`~pyVHDLModel.Object.SharedVariable`, then add an entry to :attr:`_sharedVariables`.
		   * If the declared item is a :class:`~pyVHDLModel.Object.File`, then add an entry to :attr:`_files`.
		   * If the declared item is neither of these types, call :meth:`_IndexOtherDeclaredItem`. |br|
		     Derived classes may override this virtual function.

		Indexing again yields the same lookup tables and namespace.

		.. seealso::

		   :meth:`pyVHDLModel.Design.IndexPackages`
		     Iterate all packages in the design and index declared items.
		   :meth:`pyVHDLModel.Library.IndexPackages`
		     Iterate all packages in the library and index declared items.
		   :meth:`pyVHDLModel.DesignUnit.Package._IndexOtherDeclaredItem`
		     Index the deferred constants of a package.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		self._types.clear()
		self._subtypes.clear()
		self._constants.clear()
		self._signals.clear()
		self._sharedVariables.clear()
		self._files.clear()
		self._functions.clear()
		self._procedures.clear()
		self._components.clear()
		self._RemoveDeclaredItemsFromNamespace()

		for item in self._declaredItems:
			self._IndexDeclaredItem(item)

		self._areDeclaredItemsIndexed = True

	def _IndexDeclaredItem(self, item: ModelEntity) -> None:
		"""
		Add a declared item to the namespace and to the lookup table matching its kind.

		:param item: The declared item.
		"""
		from pyVHDLModel.DesignUnit import Component
		from pyVHDLModel.Subprogram import Function, Procedure
		from pyVHDLModel.Type       import Subtype, FullType, ProtectedTypeBody

		if isinstance(item, ProtectedTypeBody):
			# A protected type body completes its protected type.
			pass
		elif isinstance(item, FullType):
			self._types[item._normalizedIdentifier] = item
			self._namespace.AddElement(item._normalizedIdentifier, item)
		elif isinstance(item, Subtype):
			self._subtypes[item._normalizedIdentifier] = item
			self._namespace.AddElement(item._normalizedIdentifier, item)
		elif isinstance(item, Function):
			# FIXME: overloads are only appended to a list, not matched/resolved by signature (no
			#        real overload resolution yet).
			if (overloads := self._functions.get(item._normalizedIdentifier)) is None:
				self._functions[item._normalizedIdentifier] = [item]
			else:
				overloads.append(item)

			self._namespace.AddElement(item._normalizedIdentifier, item, overloadable=True)
		elif isinstance(item, Procedure):
			# FIXME: overloads are only appended to a list, not matched/resolved by signature (no
			#        real overload resolution yet).
			if (overloads := self._procedures.get(item._normalizedIdentifier)) is None:
				self._procedures[item._normalizedIdentifier] = [item]
			else:
				overloads.append(item)

			self._namespace.AddElement(item._normalizedIdentifier, item, overloadable=True)
		elif isinstance(item, Constant):
			for normalizedIdentifier in item._normalizedIdentifiers:
				self._constants[normalizedIdentifier] = item
				self._namespace.AddElement(normalizedIdentifier, item)
				# self._objects[normalizedIdentifier] = item
		elif isinstance(item, Signal):
			for normalizedIdentifier in item._normalizedIdentifiers:
				self._signals[normalizedIdentifier] = item
				self._namespace.AddElement(normalizedIdentifier, item)
		elif isinstance(item, Variable):
			# TODO: variables declared in a concurrent declaration region (e.g. shared variables outside a
			#       protected type) are not yet indexed into a dedicated namespace/lookup table.
			identifiers = ", ".join(f"'{i}'" for i in item._identifiers)
			WarningCollector.Raise(
				NotImplementedWarning(f"IndexDeclaredItems: variable(s) {identifiers} are not yet indexed.", item=item)
			)
		elif isinstance(item, SharedVariable):
			for normalizedIdentifier in item._normalizedIdentifiers:
				self._sharedVariables[normalizedIdentifier] = item
				self._namespace.AddElement(normalizedIdentifier, item)
		elif isinstance(item, File):
			for normalizedIdentifier in item._normalizedIdentifiers:
				self._files[normalizedIdentifier] = item
				self._namespace.AddElement(normalizedIdentifier, item)
		elif isinstance(item, Component):
			self._components[item._normalizedIdentifier] = item
			self._namespace.AddElement(item._normalizedIdentifier, item)
		else:
			self._IndexOtherDeclaredItem(item)

	def _UnindexDeclaredItem(self, item: ModelEntity) -> None:
		"""
		Remove a declared item from the namespace and from the lookup table matching its kind.

		:param item: The declared item.
		"""
		from pyVHDLModel.DesignUnit import Component
		from pyVHDLModel.Subprogram import Function, Procedure
		from pyVHDLModel.Type       import Subtype, FullType, ProtectedTypeBody

		if isinstance(item, ProtectedTypeBody):
			pass
		elif isinstance(item, FullType):
			self._RemoveDeclaredItemEntries(self._types, item)
		elif isinstance(item, Subtype):
			self._RemoveDeclaredItemEntries(self._subtypes, item)
		elif isinstance(item, (Function, Procedure)):
			self._UnindexOverload(item)
		elif isinstance(item, Constant):
			self._RemoveDeclaredItemEntries(self._constants, item)
		elif isinstance(item, Signal):
			self._RemoveDeclaredItemEntries(self._signals, item)
		elif isinstance(item, Variable):
			pass
		elif isinstance(item, SharedVariable):
			self._RemoveDeclaredItemEntries(self._sharedVariables, item)
		elif isinstance(item, File):
			self._RemoveDeclaredItemEntries(self._files, item)
		elif isinstance(item, Component):
			self._RemoveDeclaredItemEntries(self._components, item)
		else:
			self._UnindexOtherDeclaredItem(item)


@export
class SequentialDeclarationRegionMixin(DeclarationRegionMixin, mixin=True):
	"""
	A mixin-class for sequential declaration regions: process statements and subprogram bodies.

	.. note::

	   VHDL's ``process_declarative_item`` and ``subprogram_declarative_item`` rules are identical, so both
	   regions share this implementation. Compared to a concurrent region
	   (:class:`ConcurrentDeclarationRegionMixin`, ``block_declarative_item``), a sequential region can
	   declare a **variable**, but no signal, shared variable, component or mode view, and none of the
	   specifications.

	.. seealso::

	   * :class:`Process statement <pyVHDLModel.Concurrent.ProcessStatement>`
	   * :class:`Subprogram body <pyVHDLModel.Subprogram.SubprogramBodyMixin>`
	   * :class:`Concurrent declaration region <pyVHDLModel.Regions.ConcurrentDeclarationRegionMixin>`
	   * :class:`Namespace <pyVHDLModel.Namespace.Namespace>`
	"""

	_declaredItems: list                        #: List of all declared items in this sequential declaration region.
	_namespace:     Namespace                   #: The namespace of this sequential declaration region.

	_types:         dict[str, FullType]         #: Dictionary of all types declared in this sequential declaration region.
	_subtypes:      dict[str, Subtype]          #: Dictionary of all subtypes declared in this sequential declaration region.
	_constants:     dict[str, Constant]         #: Dictionary of all constants declared in this sequential declaration region.
	_variables:     dict[str, Variable]         #: Dictionary of all variables declared in this sequential declaration region.
	_files:         dict[str, File]             #: Dictionary of all files declared in this sequential declaration region.
	# FIXME: overloads are only collected into a list, not matched/resolved by signature.
	_functions:     dict[str, list[Function]]   #: Dictionary of all functions declared in this sequential declaration region, indexed by name; each entry is a list of overloads.
	_procedures:    dict[str, list[Procedure]]  #: Dictionary of all procedures declared in this sequential declaration region, indexed by name; each entry is a list of overloads.

	def __init__(self, namespaceName: Nullable[str] = None, declaredItems: Nullable[Iterable] = None) -> None:
		"""
		Initialize a sequential declaration region.

		:param namespaceName: Optional, name of this region's namespace, usually the host's label or identifier.
		                      Default: ``None``.
		:param declaredItems: Optional, the items declared in this region. Default: ``None``, no declared items.
		"""
		DeclarationRegionMixin.__init__(self)

		self._namespace = Namespace(namespaceName)

		self._declaredItems = declaredItemList = []  # TODO: convert to dict
		if declaredItems is not None:
			for item in declaredItems:
				declaredItemList.append(item)
				item.Parent = self

		self._types =      {}
		self._subtypes =   {}
		self._constants =  {}
		self._variables =  {}
		self._files =      {}
		self._functions =  {}
		self._procedures = {}

	@readonly
	def DeclaredItems(self) -> list:
		"""
		Read-only property to access the declared items (:attr:`_declaredItems`).

		:returns: List of declared items.
		"""
		return self._declaredItems

	@readonly
	def Namespace(self) -> Namespace:
		"""
		Read-only property to access this region's namespace (:attr:`_namespace`).

		:returns: The namespace.
		"""
		return self._namespace

	@readonly
	def Types(self) -> dict[str, FullType]:
		"""
		Read-only property to access the declared types (:attr:`_types`).

		:returns: Dictionary of types, indexed by normalized identifier.
		"""
		return self._types

	@readonly
	def Subtypes(self) -> dict[str, Subtype]:
		"""
		Read-only property to access the declared subtypes (:attr:`_subtypes`).

		:returns: Dictionary of subtypes, indexed by normalized identifier.
		"""
		return self._subtypes

	@readonly
	def Constants(self) -> dict[str, Constant]:
		"""
		Read-only property to access the declared constants (:attr:`_constants`).

		:returns: Dictionary of constants, indexed by normalized identifier.
		"""
		return self._constants

	@readonly
	def Variables(self) -> dict[str, Variable]:
		"""
		Read-only property to access the declared variables (:attr:`_variables`).

		:returns: Dictionary of variables, indexed by normalized identifier.
		"""
		return self._variables

	@readonly
	def Files(self) -> dict[str, File]:
		"""
		Read-only property to access the declared files (:attr:`_files`).

		:returns: Dictionary of files, indexed by normalized identifier.
		"""
		return self._files

	@readonly
	def Functions(self) -> dict[str, list[Function]]:
		"""
		Read-only property to access the declared functions (:attr:`_functions`).

		:returns: Dictionary of functions, indexed by normalized identifier; each entry is a list of overloads.
		"""
		return self._functions

	@readonly
	def Procedures(self) -> dict[str, list[Procedure]]:
		"""
		Read-only property to access the declared procedures (:attr:`_procedures`).

		:returns: Dictionary of procedures, indexed by normalized identifier; each entry is a list of overloads.
		"""
		return self._procedures

	def _Declarations(self) -> tuple[ModelEntity, ...]:
		"""
		Return all declarations of this declarative region.

		A host class with interface items provides them (:meth:`~DeclarativePartMixin._InterfaceDeclarations`); they are
		listed first.

		:returns: A tuple containing the declarations: the interface items, then the declared items in declaration order.
		"""
		return (*self._InterfaceDeclarations(), *self._declaredItems)

	def IndexDeclaredItems(self) -> None:
		"""
		Index declared items listed in the sequential declaration region.

		All lookup tables are cleared and all declared items are removed from :attr:`_namespace` first. Then every declared
		item is added to :attr:`_namespace`, and additionally to the lookup table matching its kind. Items of an unhandled
		kind are passed to :meth:`_IndexOtherDeclaredItem`. A protected type body completes its protected type, so it's
		skipped. Indexing again yields the same lookup tables and namespace.

		.. seealso::

		   :meth:`~pyVHDLModel.Regions.ConcurrentDeclarationRegionMixin.IndexDeclaredItems`
		     The same algorithm for a concurrent declaration region.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		self._types.clear()
		self._subtypes.clear()
		self._constants.clear()
		self._variables.clear()
		self._files.clear()
		self._functions.clear()
		self._procedures.clear()
		self._RemoveDeclaredItemsFromNamespace()

		for item in self._declaredItems:
			self._IndexDeclaredItem(item)

		self._areDeclaredItemsIndexed = True

	def _IndexDeclaredItem(self, item: ModelEntity) -> None:
		"""
		Add a declared item to the namespace and to the lookup table matching its kind.

		:param item: The declared item.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure
		from pyVHDLModel.Type       import Subtype, FullType, ProtectedTypeBody

		if isinstance(item, ProtectedTypeBody):
			# A protected type body completes its protected type.
			pass
		elif isinstance(item, FullType):
			self._types[item._normalizedIdentifier] = item
			self._namespace.AddElement(item._normalizedIdentifier, item)
		elif isinstance(item, Subtype):
			self._subtypes[item._normalizedIdentifier] = item
			self._namespace.AddElement(item._normalizedIdentifier, item)
		elif isinstance(item, Function):
			# FIXME: overloads are only appended to a list, not matched/resolved by signature (no
			#        real overload resolution yet).
			if (overloads := self._functions.get(item._normalizedIdentifier)) is None:
				self._functions[item._normalizedIdentifier] = [item]
			else:
				overloads.append(item)

			self._namespace.AddElement(item._normalizedIdentifier, item, overloadable=True)
		elif isinstance(item, Procedure):
			# FIXME: overloads are only appended to a list, not matched/resolved by signature (no
			#        real overload resolution yet).
			if (overloads := self._procedures.get(item._normalizedIdentifier)) is None:
				self._procedures[item._normalizedIdentifier] = [item]
			else:
				overloads.append(item)

			self._namespace.AddElement(item._normalizedIdentifier, item, overloadable=True)
		elif isinstance(item, Constant):
			for normalizedIdentifier in item._normalizedIdentifiers:
				self._constants[normalizedIdentifier] = item
				self._namespace.AddElement(normalizedIdentifier, item)
		elif isinstance(item, Variable):
			for normalizedIdentifier in item._normalizedIdentifiers:
				self._variables[normalizedIdentifier] = item
				self._namespace.AddElement(normalizedIdentifier, item)
		elif isinstance(item, File):
			for normalizedIdentifier in item._normalizedIdentifiers:
				self._files[normalizedIdentifier] = item
				self._namespace.AddElement(normalizedIdentifier, item)
		else:
			self._IndexOtherDeclaredItem(item)

	def _UnindexDeclaredItem(self, item: ModelEntity) -> None:
		"""
		Remove a declared item from the namespace and from the lookup table matching its kind.

		:param item: The declared item.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure
		from pyVHDLModel.Type       import Subtype, FullType, ProtectedTypeBody

		if isinstance(item, ProtectedTypeBody):
			pass
		elif isinstance(item, FullType):
			self._RemoveDeclaredItemEntries(self._types, item)
		elif isinstance(item, Subtype):
			self._RemoveDeclaredItemEntries(self._subtypes, item)
		elif isinstance(item, (Function, Procedure)):
			self._UnindexOverload(item)
		elif isinstance(item, Constant):
			self._RemoveDeclaredItemEntries(self._constants, item)
		elif isinstance(item, Variable):
			self._RemoveDeclaredItemEntries(self._variables, item)
		elif isinstance(item, File):
			self._RemoveDeclaredItemEntries(self._files, item)
		else:
			self._UnindexOtherDeclaredItem(item)


@export
class ProtectedTypeDeclarationRegionMixin(DeclarationRegionMixin, mixin=True):
	"""
	A mixin-class for the declarative region of a protected type declaration.

	VHDL's ``protected_type_declarative_item`` rule admits subprogram declarations and instantiations, but no subprogram
	bodies, making this the narrowest declarative region in the language. A protected type *body* differs: its
	declarative part matches a subprogram body's, so it uses :class:`SequentialDeclarationRegionMixin`.

	.. seealso::

	   * :class:`Protected type <pyVHDLModel.Type.ProtectedType>`
	   * :class:`Protected type body <pyVHDLModel.Type.ProtectedTypeBody>`
	   * :class:`Sequential declaration region <pyVHDLModel.Regions.SequentialDeclarationRegionMixin>`
	   * :class:`Namespace <pyVHDLModel.Namespace.Namespace>`
	"""

	_declaredItems: list                        #: List of all declared items in this protected type declaration.
	_namespace:     Namespace                   #: The namespace of this protected type declaration.

	# FIXME: overloads are only collected into a list, not matched/resolved by signature.
	_functions:     dict[str, list[Function]]   #: All declared functions, indexed by name; each is a list of overloads.
	_procedures:    dict[str, list[Procedure]]  #: All declared procedures by name; each is a list of overloads.

	def __init__(self, namespaceName: Nullable[str] = None, declaredItems: Nullable[Iterable] = None) -> None:
		"""
		Initialize a protected type declaration region.

		:param namespaceName: Optional, name of this region's namespace, usually the protected type's identifier.
		                      Default: ``None``.
		:param declaredItems: Optional, the items declared in this region. Default: ``None``, no declared items.
		"""
		DeclarationRegionMixin.__init__(self)

		self._namespace = Namespace(namespaceName)

		self._declaredItems = declaredItemList = []  # TODO: convert to dict
		if declaredItems is not None:
			for item in declaredItems:
				declaredItemList.append(item)
				item.Parent = self

		self._functions =  {}
		self._procedures = {}

	@readonly
	def DeclaredItems(self) -> list:
		"""
		Read-only property to access the declared items (:attr:`_declaredItems`).

		:returns: List of all declared items.
		"""
		return self._declaredItems

	@readonly
	def Functions(self) -> dict[str, list[Function]]:
		"""
		Read-only property to access the declared functions (:attr:`_functions`).

		:returns: Dictionary of all functions, indexed by name; each entry is a list of overloads.
		"""
		return self._functions

	@readonly
	def Procedures(self) -> dict[str, list[Procedure]]:
		"""
		Read-only property to access the declared procedures (:attr:`_procedures`).

		:returns: Dictionary of all procedures, indexed by name; each entry is a list of overloads.
		"""
		return self._procedures

	def _Declarations(self) -> tuple[ModelEntity, ...]:
		"""
		Return all declarations of this declarative region.

		A host class with interface items provides them (:meth:`~DeclarativePartMixin._InterfaceDeclarations`); they are
		listed first.

		:returns: A tuple containing the declarations: the interface items, then the declared items in declaration order.
		"""
		return (*self._InterfaceDeclarations(), *self._declaredItems)

	def IndexDeclaredItems(self) -> None:
		"""
		Index declared items listed in the protected type declaration.

		Both lookup tables are cleared and all declared items are removed from :attr:`_namespace` first. Only subprogram
		declarations are legal here, so anything else is passed to :meth:`_IndexOtherDeclaredItem`. Indexing again yields
		the same lookup tables and namespace.

		.. seealso::

		   :meth:`~pyVHDLModel.Regions.SequentialDeclarationRegionMixin.IndexDeclaredItems`
		     The same algorithm for the protected type's body.

		:raises UnhandledCriticalWarningError: If an identifier is declared twice in a declarative region and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`.
		"""
		self._functions.clear()
		self._procedures.clear()
		self._RemoveDeclaredItemsFromNamespace()

		for item in self._declaredItems:
			self._IndexDeclaredItem(item)

		self._areDeclaredItemsIndexed = True

	def _IndexDeclaredItem(self, item: ModelEntity) -> None:
		"""
		Add a declared item to the namespace and to the lookup table matching its kind.

		:param item: The declared item.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure

		if isinstance(item, Function):
			# FIXME: overloads are only appended to a list, not matched/resolved by signature (no
			#        real overload resolution yet).
			if (overloads := self._functions.get(item._normalizedIdentifier)) is None:
				self._functions[item._normalizedIdentifier] = [item]
			else:
				overloads.append(item)

			self._namespace.AddElement(item._normalizedIdentifier, item, overloadable=True)
		elif isinstance(item, Procedure):
			# FIXME: overloads are only appended to a list, not matched/resolved by signature (no
			#        real overload resolution yet).
			if (overloads := self._procedures.get(item._normalizedIdentifier)) is None:
				self._procedures[item._normalizedIdentifier] = [item]
			else:
				overloads.append(item)

			self._namespace.AddElement(item._normalizedIdentifier, item, overloadable=True)
		else:
			self._IndexOtherDeclaredItem(item)

	def _UnindexDeclaredItem(self, item: ModelEntity) -> None:
		"""
		Remove a declared item from the namespace and from the lookup table matching its kind.

		:param item: The declared item.
		"""
		from pyVHDLModel.Subprogram import Function, Procedure

		if isinstance(item, (Function, Procedure)):
			self._UnindexOverload(item)
		else:
			self._UnindexOtherDeclaredItem(item)
