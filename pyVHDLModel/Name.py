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

VHDL uses *names* to express cross-references from *usage locations* to *declarations*. Here, *names* are single or
combined identifiers. :mod:`Symbols <pyVHDLModel.Symbol>` are structures representing a *name* and a reference
(pointer) to the referenced vhdl language entity.
"""
from __future__            import annotations

from enum                  import Enum, unique
from typing                import TYPE_CHECKING, ClassVar, Iterable, Optional as Nullable, Self

from pyTooling.Common      import StringEnum, getFullyQualifiedName
from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import abstractclass
from pyTooling.Warning     import WarningCollector

from pyVHDLModel.Base      import ModelEntity, ExpressionUnion, Range, ReservedWord
if TYPE_CHECKING:
	from pyVHDLModel.Regions    import DeclarativeRegionMixin
	from pyVHDLModel.Subprogram import SubprogramSignature
	from pyVHDLModel.Symbol     import Symbol
	from pyVHDLModel.Type       import ArrayType, BaseType
	from pyVHDLModel.Visitor    import Visitor


@export
@unique
class AttributeKind(Enum):
	"""
	An ``AttributeKind`` is an enumeration of the kinds of VHDL's predefined attributes (IEEE Std 1076-2019, 16.2.1).

	A predefined attribute denotes a value, a function, a type, a subtype, a range, a signal or a mode view. For some
	attributes denoting a function, Clause 16 states a pure or an impure function.
	"""

	Value =          0  #: A value, e.g. ``E'SIMPLE_NAME``.
	Function =       1  #: A function, e.g. ``S'EVENT``.
	PureFunction =   2  #: A pure function, e.g. ``T'IMAGE(X)``.
	ImpureFunction = 3  #: An impure function, e.g. ``T'REFLECT``.
	Type =           4  #: A type, e.g. ``T'BASE``.
	Subtype =        5  #: A subtype, e.g. ``O'SUBTYPE``.
	Range =          6  #: A range, e.g. ``A'RANGE``.
	Signal =         7  #: A signal, e.g. ``S'DELAYED``.
	ModeView =       8  #: A mode view, e.g. ``M'CONVERSE``.


@export
class PredefinedAttribute(StringEnum):
	"""
	A ``PredefinedAttribute`` is an enumeration of VHDL's predefined attributes (IEEE Std 1076-2019, 16.2).

	A member is a :class:`str`: its value is the attribute's designator in lower case, e.g.
	``PredefinedAttribute.ReverseRange == "reverse_range"``. An attribute name (:class:`AttributeName`) of a predefined
	attribute references its member (:attr:`AttributeName.PredefinedAttribute`).

	Each member states the revision of IEEE Std 1076 that first defined it. VHDL-87 defined ``'behavior`` and
	``'structure``, which later revisions don't.
	"""

	Active =            "active"              #: Attribute since VHDL-87.
	Ascending =         "ascending"           #: Attribute since VHDL-93.
	Base =              "base"                #: Attribute since VHDL-87.
	Behavior =          "behavior"            #: Attribute of VHDL-87 only.
	Converse =          "converse"            #: Attribute since VHDL-2019.
	Delayed =           "delayed"             #: Attribute since VHDL-87.
	DesignatedSubtype = "designated_subtype"  #: Attribute since VHDL-2019.
	Driving =           "driving"             #: Attribute since VHDL-93.
	DrivingValue =      "driving_value"       #: Attribute since VHDL-93.
	Element =           "element"             #: Attribute since VHDL-2008.
	Event =             "event"               #: Attribute since VHDL-87.
	High =              "high"                #: Attribute since VHDL-87.
	Image =             "image"               #: Attribute since VHDL-93.
	Index =             "index"               #: Attribute since VHDL-2019.
	InstanceName =      "instance_name"       #: Attribute since VHDL-93.
	LastActive =        "last_active"         #: Attribute since VHDL-87.
	LastEvent =         "last_event"          #: Attribute since VHDL-87.
	LastValue =         "last_value"          #: Attribute since VHDL-87.
	Left =              "left"                #: Attribute since VHDL-87.
	LeftOf =            "leftof"              #: Attribute since VHDL-87.
	Length =            "length"              #: Attribute since VHDL-87.
	Low =               "low"                 #: Attribute since VHDL-87.
	PathName =          "path_name"           #: Attribute since VHDL-93.
	Pos =               "pos"                 #: Attribute since VHDL-87.
	Pred =              "pred"                #: Attribute since VHDL-87.
	Quiet =             "quiet"               #: Attribute since VHDL-87.
	Range =             "range"               #: Attribute since VHDL-87.
	Record =            "record"              #: Attribute since VHDL-2019.
	Reflect =           "reflect"             #: Attribute since VHDL-2019.
	ReverseRange =      "reverse_range"       #: Attribute since VHDL-87.
	Right =             "right"               #: Attribute since VHDL-87.
	RightOf =           "rightof"             #: Attribute since VHDL-87.
	SimpleName =        "simple_name"         #: Attribute since VHDL-93.
	Stable =            "stable"              #: Attribute since VHDL-87.
	Structure =         "structure"           #: Attribute of VHDL-87 only.
	Subtype =           "subtype"             #: Attribute since VHDL-2008.
	Succ =              "succ"                #: Attribute since VHDL-87.
	Transaction =       "transaction"         #: Attribute since VHDL-87.
	Val =               "val"                 #: Attribute since VHDL-87.
	Value =             "value"               #: Attribute since VHDL-93.

	__KINDS: ClassVar[dict[str, frozenset[AttributeKind]]] = {
		Active:            frozenset((AttributeKind.Function, )),
		Ascending:         frozenset((AttributeKind.Value, AttributeKind.Function)),
		Base:              frozenset((AttributeKind.Type, )),
		Behavior:          frozenset((AttributeKind.Value, )),
		Converse:          frozenset((AttributeKind.ModeView, )),
		Delayed:           frozenset((AttributeKind.Signal, )),
		DesignatedSubtype: frozenset((AttributeKind.Subtype, )),
		Driving:           frozenset((AttributeKind.Function, )),
		DrivingValue:      frozenset((AttributeKind.Function, )),
		Element:           frozenset((AttributeKind.Subtype, )),
		Event:             frozenset((AttributeKind.Function, )),
		High:              frozenset((AttributeKind.Value, AttributeKind.Function)),
		Image:             frozenset((AttributeKind.PureFunction, )),
		Index:             frozenset((AttributeKind.Subtype, )),
		InstanceName:      frozenset((AttributeKind.Value, )),
		LastActive:        frozenset((AttributeKind.Function, )),
		LastEvent:         frozenset((AttributeKind.Function, )),
		LastValue:         frozenset((AttributeKind.Function, )),
		Left:              frozenset((AttributeKind.Value, AttributeKind.Function)),
		LeftOf:            frozenset((AttributeKind.PureFunction, )),
		Length:            frozenset((AttributeKind.PureFunction, AttributeKind.Function)),
		Low:               frozenset((AttributeKind.Value, AttributeKind.Function)),
		PathName:          frozenset((AttributeKind.Value, )),
		Pos:               frozenset((AttributeKind.PureFunction, )),
		Pred:              frozenset((AttributeKind.PureFunction, )),
		Quiet:             frozenset((AttributeKind.Signal, )),
		Range:             frozenset((AttributeKind.Range, )),
		Record:            frozenset((AttributeKind.Type, )),
		Reflect:           frozenset((AttributeKind.ImpureFunction, )),
		ReverseRange:      frozenset((AttributeKind.Range, )),
		Right:             frozenset((AttributeKind.Value, AttributeKind.Function)),
		RightOf:           frozenset((AttributeKind.PureFunction, )),
		SimpleName:        frozenset((AttributeKind.Value, )),
		Stable:            frozenset((AttributeKind.Signal, )),
		Structure:         frozenset((AttributeKind.Value, )),
		Subtype:           frozenset((AttributeKind.Subtype, )),
		Succ:              frozenset((AttributeKind.PureFunction, )),
		Transaction:       frozenset((AttributeKind.Signal, )),
		Val:               frozenset((AttributeKind.PureFunction, )),
		Value:             frozenset((AttributeKind.PureFunction, AttributeKind.Value))
	}  #: The possible kinds of each attribute, by value.

	__WITH_PARAMETER: ClassVar[frozenset[str]] = frozenset((
		Delayed, Index, Quiet, Range, ReverseRange, Stable
	))  #: Values of the attributes, whose attribute name may have a parameter expression.

	@readonly
	def Kinds(self) -> frozenset[AttributeKind]:
		"""
		Read-only property to return the possible kinds of this attribute (IEEE Std 1076-2019, 16.2).

		Most attributes have one kind. For some, the prefix decides the kind of an attribute name
		(:attr:`AttributeName.Kind`), e.g. ``T'left`` of a scalar type is a value, ``A'left`` of an array a function.

		:returns: Set of the possible kinds of this attribute.
		"""
		return self.__KINDS[self.value]

	@readonly
	def AcceptsParameter(self) -> bool:
		"""
		Check if an attribute name of this attribute may have a parameter expression (IEEE Std 1076-2019, 8.6).

		Only an attribute of kind range, subtype or signal (:attr:`Kinds`) may have one, e.g. ``A'range(2)`` or
		``S'delayed(5 ns)``, but not each of them, e.g. ``O'subtype`` or ``S'transaction``. For an attribute of kind
		function, a parenthesized expression following the attribute designator is part of a function call (9.3.4), e.g.
		``A'length(2)`` or ``T'image(x)``. The predefined attributes taking a parameter:

		===============================================================  =============  ====================
		Attribute                                                        Kind (16.2)    Parameter written as
		===============================================================  =============  ====================
		``A'LEFT``, ``A'RIGHT``, ``A'HIGH``, ``A'LOW`` with ``[(N)]``    Function       function call
		``A'LENGTH [(N)]``, ``A'ASCENDING [(N)]``                        Function       function call
		``T'IMAGE(X)``, ``T'VALUE(X)``, ``T'POS(X)``, ``T'VAL(X)``, ...  Pure function  function call
		``A'RANGE [(N)]``, ``A'REVERSE_RANGE [(N)]``                     Range          parameter expression
		``A'INDEX [(N)]``                                                Subtype        parameter expression
		``S'DELAYED [(T)]``, ``S'STABLE [(T)]``, ``S'QUIET [(T)]``       Signal         parameter expression
		===============================================================  =============  ====================

		:returns: ``True``, if an attribute name of this attribute may have a parameter expression.
		"""
		return self.value in self.__WITH_PARAMETER


@export
@abstractclass
class Name(ModelEntity):
	"""
	``Name`` is the base-class for all *names* in the VHDL language model.

	.. seealso::

	   * :class:`Simple name <pyVHDLModel.Name.SimpleName>`
	   * :class:`Parenthesis name <pyVHDLModel.Name.ParenthesisName>`
	   * :class:`Indexed name <pyVHDLModel.Name.IndexedName>`
	   * :class:`Sliced name <pyVHDLModel.Name.SlicedName>`
	   * :class:`Selected name <pyVHDLModel.Name.SelectedName>`
	   * :class:`Attribute name <pyVHDLModel.Name.AttributeName>`
	   * :class:`Open name <pyVHDLModel.Name.OpenName>`
	   * :class:`External name <pyVHDLModel.Name.ExternalName>`
	"""

	_DENOTES_OBJECT: ClassVar[bool] = False  #: ``True``, if :meth:`Denote` returns the subtype of the denoted object.

	_identifier: str            #: The name's identifier.
	_normalizedIdentifier: str  #: The normalized (lower case) identifier.
	# TODO: seams to be unused. There is no reverse linking, or?
	_root: Nullable[Name]       #: Reference to the root of the name chain.
	_prefix: Nullable[Name]     #: Reference to the name's prefix, or ``None`` for a simple name.

	def __init__(self, identifier: str, prefix: Nullable[Name] = None, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a name.

		:param identifier: The name's identifier.
		:param prefix:     Optional, reference to the name's prefix. Default: ``None``, a simple name.
		:param parent:     Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises TypeError: If parameter 'prefix' is not of type :class:`Name`.
		"""
		super().__init__(parent)

		self._identifier = identifier
		self._normalizedIdentifier = identifier.lower()

		if prefix is None:
			self._prefix = None
			self._root = self
		elif not isinstance(prefix, Name):
			ex = TypeError("Parameter 'prefix' is not of type 'Name'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(prefix)}'.")
			raise ex
		else:
			self._prefix =  prefix
			self._root =    prefix._root
			prefix.Parent = self

	@readonly
	def Identifier(self) -> str:
		"""
		Read-only property to access the identifier this name references (:attr:`_identifier`).

		:returns: The referenced identifier.
		"""
		return self._identifier

	@readonly
	def NormalizedIdentifier(self) -> str:
		"""
		Read-only property to access the normalized identifier this name references (:attr:`_normalizedIdentifier`).

		.. seealso::

		   * :term:`Normalized`

		:returns: The referenced identifier (normalized).
		"""
		return self._normalizedIdentifier

	@readonly
	def Root(self) -> Name:
		"""
		Read-only property to access the root (left-most) element in a chain of names (:attr:`_root`).

		In case the name is a :class:`simple name <SimpleName>`, the root points to the name itself.

		:returns: The name's root element.
		"""
		return self._root

	@readonly
	def Prefix(self) -> Nullable[Name]:
		"""
		Read-only property to access the name's prefix in a chain of names (:attr:`_prefix`).

		:returns: The name left from current name, if not a simple name, otherwise ``None``.
		"""
		return self._prefix

	@readonly
	def HasPrefix(self) -> bool:
		"""
		Check if the name has a prefix, i.e. :attr:`_prefix` is set.

		This is true for all names except :class:`simple names <SimpleName>`.

		:returns: ``True``, if the name has a prefix.
		"""
		return self._prefix is not None

	@readonly
	def IsOperatorSymbol(self) -> bool:
		"""
		Check if the name is an operator symbol (:attr:`_identifier` in quotation marks).

		An operator symbol names an operator function, e.g. ``"and"`` in an alias declaration.

		:returns: ``True``, if the name is an operator symbol.
		"""
		return self._identifier.startswith('"')

	@readonly
	def IsExpandedName(self) -> bool:
		"""
		Check if the name is an expanded name ``library.package.item``.

		A selected name ``x.y`` may also select an element of a record object, so only a selected name, whose prefix is a
		selected name of a simple name, is an expanded name here. Selected names override this property.

		:returns: ``True``, if the name is an expanded name ``library.package.item``.
		"""
		return False

	def Copy(self) -> Self:
		"""
		Create a copy of this name.

		The copy has no parent. Its prefix, if any, is a copy of this name's prefix.

		:returns: The new name.
		"""
		prefix = None if self._prefix is None else self._prefix.Copy()
		return self._ModelClass()(self._identifier, prefix)

	def Denote(
		self,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the model entity this name denotes as a part of a type mark, which is an attribute name.

		The type mark is an attribute name like ``rec.f'subtype``. A name resolves its prefix first and applies itself to
		the entity the prefix denotes, which must be of a kind the name can be applied to. A name denoting an object without
		a declaration (e.g. the element ``m(0)``) returns the subtype of that object (:attr:`_DENOTES_OBJECT`). A kind of
		name, which can't be a part of a type mark (e.g. ``open``), is reported.

		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The denoted model entity, or ``None`` if it can't be resolved (reported as a
		                                       warning).
		:raises UnhandledCriticalWarningError: If this kind of name isn't supported as a part of a type mark, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel.Exception import UnresolvedTypeMarkWarning

		WarningCollector.Raise(UnresolvedTypeMarkWarning(
			f"Prefix '{self!s}' of type mark '{symbol._name!s}' isn't supported: {self.__class__.__name__}.",
			symbol=symbol,
			place=place,
			namespaces=(region._namespace, )
		))
		return None

	def _TypeOfObject(self, entity: ModelEntity) -> Nullable[BaseType]:
		"""
		Return the base type of the object, which this name denotes as a part of a type mark.

		An object is an object declaration, a record element, an object alias (an alias with a subtype indication), or an
		object without a declaration, whose subtype a name like ``m(0)`` returns (:attr:`_DENOTES_OBJECT`).

		:param entity: The model entity this name denotes (:meth:`Denote`).
		:returns:      The base type, or ``None`` if the entity isn't an object, or its subtype isn't resolved.
		"""
		from pyVHDLModel.Declaration import Alias
		from pyVHDLModel.Object      import Obj
		from pyVHDLModel.Type        import RecordTypeElement

		if self._DENOTES_OBJECT:
			return entity.BaseType
		elif isinstance(entity, (Obj, RecordTypeElement, Alias)) and (subtype := entity._subtype._reference) is not None:
			return subtype.BaseType

		return None

	def _AppropriateType(self, entity: ModelEntity) -> Nullable[BaseType]:
		"""
		Return the base type, for which the object this name denotes as a part of a type mark is appropriate (IEEE Std
		1076-2008, 8.1).

		It's the base type of the object (:meth:`_TypeOfObject`), or, for an object of an access type, the base type of the
		designated subtype: the prefix of an indexed, a slice or a selected name dereferences an access value implicitly,
		e.g. ``ptr(0)`` is ``ptr.all(0)``.

		:param entity: The model entity this name denotes (:meth:`Denote`).
		:returns:      The base type, or ``None`` if the entity isn't an object, or a subtype isn't resolved.
		"""
		from pyVHDLModel.Type import AccessType

		if isinstance(baseType := self._TypeOfObject(entity), AccessType):
			if (designatedSubtype := baseType._designatedSubtype._reference) is None:
				return None

			return designatedSubtype.BaseType

		return baseType

	def ResetKinds(self) -> None:
		"""
		Reset the kinds of the attribute names among this name's prefixes, which :meth:`Denote` derived
		(:attr:`AttributeName.Kind <pyVHDLModel.Name.AttributeName.Kind>`).
		"""
		if self._prefix is not None:
			self._prefix.ResetKinds()

	def __repr__(self) -> str:
		"""
		Formats a representation of the name.

		**Format:** ``Name: 'sig'``

		:returns: String representation of the name.
		"""
		return f"Name: '{self.__str__()}'"

	def __str__(self) -> str:
		"""
		Formats the name.

		**Format:** ``sig``

		:returns: Formatted name.
		"""
		return self._identifier


@export
class SimpleName(Name):
	"""
	A *simple name* is a name made from a single word.

	For example, the entity name in an architecture declaration is a simple name, while the name of the architecture
	itself is an identifier. The simple name references is again an identifier in the entity declaration, thus names
	reference other (already) declared language entities.
	"""

	def Denote(
		self,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the model entity this simple name denotes as a part of a type mark, which is an attribute name.

		The type mark is an attribute name like ``s'subtype``. The logical name of a library visible in the design unit
		containing the place (``work`` or a library clause, :meth:`~pyVHDLModel.DesignUnit.DesignUnit.IsLibraryVisible`)
		denotes the library; the dependency analysis
		(:meth:`~pyVHDLModel.Design.LinkLibraryReferences`) ensured it exists in the design. Otherwise, the name is looked
		up at the place (:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.LookupName`) and the declaration says what it
		denotes (:meth:`~pyVHDLModel.Base.ModelEntity.DenoteBy`).

		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The denoted model entity, or ``None`` if it can't be resolved (reported as a
		                                       warning).
		:raises UnhandledCriticalWarningError: If the name isn't visible, is ambiguous, or denotes neither an object, a type
		                                       nor a package, and no :class:`~pyTooling.Warning.WarningCollector` collects
		                                       the :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel.DesignUnit import DesignUnit
		from pyVHDLModel.Exception  import UnresolvedTypeMarkWarning

		normalizedIdentifier = self._normalizedIdentifier
		designUnit =           place.GetAncestor(DesignUnit)
		if normalizedIdentifier == "work":
			return designUnit._parent
		elif designUnit.IsLibraryVisible(normalizedIdentifier):
			return designUnit._parent._parent._libraries[normalizedIdentifier]

		if len(declarations := region.LookupName(place, symbol, self, UnresolvedTypeMarkWarning)) == 0:
			return None

		return declarations[0].DenoteBy(self, region, place, symbol)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this simple name with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitSimpleName(self)
		visitor.DepartSimpleName(self)


@export
class ParenthesisName(Name):
	"""
	Represents a name followed by a parenthesized association list.

	Used where indexing and a function call are indistinguishable before resolution.
	"""
	_DENOTES_OBJECT: ClassVar[bool] = True  #: An element or a slice of an array object.

	_associations: list  #: List of all associations in the parenthesis.

	def __init__(self, prefix: Name, associations: Iterable, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a name followed by a parenthesized association list.

		:param prefix:       Reference to the name's prefix, or ``None`` for a simple name.
		:param associations: List of all associations in the parenthesis.
		:param parent:       Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__("", prefix, parent)

		self._associations = associationList = []
		for association in associations:
			associationList.append(association)
			association.Parent = self

	@readonly
	def Associations(self) -> list:
		"""
		Read-only property to access the associations (:attr:`_associations`).

		:returns: List of associations.
		"""
		return self._associations

	def Copy(self) -> Self:
		"""
		Create a copy of this parenthesis name.

		The copy has no parent. Its prefix and associations are copies of this name's prefix and associations.

		:returns: The new parenthesis name.
		"""
		return self._ModelClass()(self._prefix.Copy(), [association.Copy() for association in self._associations])

	def Denote(
		self,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the subtype of the array element or slice this parenthesis name denotes as a part of a type mark.

		The type mark is an attribute name like ``m(0)'subtype`` or ``v(3 downto 0)'subtype``. The prefix denotes an array
		object, or an access object designating an array (:meth:`_AppropriateType`). A single association, which is a range
		(a range expression, or a ``'range`` or ``'reverse_range`` attribute name), selects a slice of a one-dimensional
		array (IEEE Std 1076-2008, 8.5): this name denotes the base type of the array type, the type of the slice.
		Otherwise, the associations are index values (8.4), one per dimension: this name denotes the element subtype of the
		array type. A function call or a type conversion denotes a value, not an object, and is reported.

		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The subtype of the denoted element or slice, or ``None`` if it can't be
		                                       resolved (reported as a warning).
		:raises UnhandledCriticalWarningError: If the prefix isn't an array object, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the prefix of a slice isn't a one-dimensional array, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the number of index values differs from the array's number of
		                                       dimensions, and no :class:`~pyTooling.Warning.WarningCollector` collects
		                                       the :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the array's element type isn't resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel.Exception  import UnresolvedTypeMarkWarning
		from pyVHDLModel.Expression import RangeExpression
		from pyVHDLModel.Symbol     import Symbol
		from pyVHDLModel.Type       import ArrayType

		if (prefix := self._prefix.Denote(region, place, symbol)) is None:
			return None
		elif not isinstance(arrayType := self._prefix._AppropriateType(prefix), ArrayType):
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't an array object.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
			return None

		associations = self._associations
		dimensions =   arrayType._dimensions
		if len(associations) == 1 and (
			isinstance(association := associations[0], (Range, RangeExpression)) or (
				isinstance(association, Symbol) and isinstance(rangeName := association._name, AttributeName) and (
					rangeName._predefinedAttribute is PredefinedAttribute.Range
					or rangeName._predefinedAttribute is PredefinedAttribute.ReverseRange
				)
			)
		):
			if len(dimensions) == 1:
				return arrayType

			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{self._prefix!s}' of slice '{self!s}' in type mark '{symbol._name!s}' isn't a one-dimensional array.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		elif len(associations) != len(dimensions):
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Name '{self!s}' of type mark '{symbol._name!s}' doesn't have one index value per dimension of array type "
				f"'{arrayType._identifier}'.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		elif (elementType := arrayType._elementType._reference) is None:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Element type of prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't resolved.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		else:
			return elementType

		return None

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this parenthesis name, its prefix and its associations with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitParenthesisName(self)
		self._prefix.Visit(visitor)
		visitor.VisitAssociationList(self)
		for position, association in enumerate(self._associations):
			if position > 0:
				visitor.VisitAssociationListSeparator(self)

			association.Visit(visitor)

		visitor.DepartAssociationList(self)
		visitor.DepartParenthesisName(self)

	def __str__(self) -> str:
		"""
		Formats the parenthesis name.

		**Format:** ``func(a, b)``

		:returns: Formatted parenthesis name.
		"""
		return f"{self._prefix!s}({', '.join(str(a) for a in self._associations)})"


@export
class IndexedName(Name):
	"""
	Represents a name indexing an array by one or more values.

	.. admonition:: Example

	   .. code-block:: VHDL

	      s <= v(0);
	      --   ^^^^    <- the indexed name
	"""
	_DENOTES_OBJECT: ClassVar[bool] = True  #: An element of an array object.

	_indices: list[ExpressionUnion]  #: List of all index expressions, one per dimension.

	def __init__(self, prefix: Name, indices: Iterable[ExpressionUnion], parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a name indexing an array by one or more values.

		:param prefix:  Reference to the name's prefix, or ``None`` for a simple name.
		:param indices: List of all index expressions, one per dimension.
		:param parent:  Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__("", prefix, parent)

		self._indices = indexList = []
		for index in indices:
			indexList.append(index)
			index.Parent = self

	@readonly
	def Indices(self) -> list[ExpressionUnion]:
		"""
		Read-only property to access the indices (:attr:`_indices`).

		:returns: List of indices.
		"""
		return self._indices

	def Copy(self) -> Self:
		"""
		Create a copy of this indexed name.

		The copy has no parent. Its prefix and indices are copies of this name's prefix and indices.

		:returns: The new indexed name.
		"""
		return self._ModelClass()(self._prefix.Copy(), [index.Copy() for index in self._indices])

	def Denote(
		self,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the subtype of the array element this indexed name denotes as a part of a type mark (IEEE Std 1076-2008,
		8.4).

		The type mark is an attribute name like ``m(0)'subtype``. The prefix denotes an array object, or an access object
		designating an array (:meth:`_AppropriateType`); this name denotes the element subtype of the array type. The index
		expressions aren't evaluated, there is one per dimension of the array.

		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The element subtype, or ``None`` if it can't be resolved (reported as a
		                                       warning).
		:raises UnhandledCriticalWarningError: If the prefix isn't an array object, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the number of indices differs from the array's number of dimensions, and
		                                       no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the array's element type isn't resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel.Exception import UnresolvedTypeMarkWarning
		from pyVHDLModel.Type      import ArrayType

		if (prefix := self._prefix.Denote(region, place, symbol)) is None:
			return None
		elif not isinstance(arrayType := self._prefix._AppropriateType(prefix), ArrayType):
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't an array object.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		elif len(self._indices) != len(arrayType._dimensions):
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Name '{self!s}' of type mark '{symbol._name!s}' doesn't have one index value per dimension of array type "
				f"'{arrayType._identifier}'.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		elif (elementType := arrayType._elementType._reference) is None:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Element type of prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't resolved.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		else:
			return elementType

		return None

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this indexed name, its prefix and its indices with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitIndexedName(self)
		self._prefix.Visit(visitor)
		visitor.VisitIndexList(self)
		for position, index in enumerate(self._indices):
			if position > 0:
				visitor.VisitElementSeparator(self)

			index.Visit(visitor)

		visitor.DepartIndexList(self)
		visitor.DepartIndexedName(self)

	def __str__(self) -> str:
		"""
		Formats the indexed name.

		**Format:** ``arr(0)``

		:returns: Formatted indexed name.
		"""
		return f"{self._prefix!s}({', '.join(str(i) for i in self._indices)})"


@export
class SlicedName(Name):
	"""
	Represents a name selecting a slice of an array by a discrete range.

	The discrete range is available as :data:`Range`: a range given by its bounds
	(:class:`~pyVHDLModel.Base.SimpleRange`) or a range denoted by a name (:class:`~pyVHDLModel.Base.RangeFromName`),
	e.g. ``v(r'range)``.

	.. admonition:: Example

	   .. code-block:: VHDL

	      vres := v(3 downto 0);
	      --      ^^^^^^^^^^^^^    <- the sliced name
	      --        ^^^^^^^^^^     <- Range
	"""
	_DENOTES_OBJECT: ClassVar[bool] = True  #: A slice of an array object.

	_range: Range  #: The discrete range selecting the slice.

	def __init__(self, prefix: Name, rng: Range, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a name selecting a slice of an array by a discrete range.

		:param prefix:      Reference to the name's prefix, which denotes the array.
		:param rng:         The discrete range selecting the slice. |br|
		                    The range becomes a child of this name.
		:param parent:      Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError: If parameter 'prefix' is None.
		:raises TypeError:  If parameter 'prefix' is not of type :class:`Name`.
		:raises ValueError: If parameter 'rng' is None.
		:raises TypeError:  If parameter 'rng' is not of type :class:`~pyVHDLModel.Base.Range`.
		"""
		super().__init__("", prefix, parent)

		if prefix is None:
			raise ValueError("Parameter 'prefix' is None.")

		if rng is None:
			raise ValueError("Parameter 'rng' is None.")
		elif not isinstance(rng, Range):
			ex = TypeError("Parameter 'rng' is not of type 'Range'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(rng)}'.")
			raise ex

		self._range = rng
		rng.Parent =  self

	@readonly
	def Range(self) -> Range:
		"""
		Read-only property to access the discrete range selecting the slice (:attr:`_range`).

		:returns: The discrete range.
		"""
		return self._range

	def Copy(self) -> Self:
		"""
		Create a copy of this sliced name.

		The copy has no parent. Its prefix and range are copies of this name's prefix and range.

		:returns: The new sliced name.
		"""
		return self._ModelClass()(self._prefix.Copy(), self._range.Copy())

	def Denote(
		self,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the type of the slice this sliced name denotes as a part of a type mark (IEEE Std 1076-2008, 8.5).

		The type mark is an attribute name like ``v(3 downto 0)'subtype``. The prefix denotes a one-dimensional array
		object, or an access object designating one (:meth:`_AppropriateType`); this name denotes the base type of the
		array type, the type of the slice. The index constraint of the slice (:attr:`Range`) isn't represented.

		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The array type, or ``None`` if it can't be resolved (reported as a
		                                       warning).
		:raises UnhandledCriticalWarningError: If the prefix isn't an array object, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the prefix isn't a one-dimensional array, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel.Exception import UnresolvedTypeMarkWarning
		from pyVHDLModel.Type      import ArrayType

		if (prefix := self._prefix.Denote(region, place, symbol)) is None:
			return None
		elif not isinstance(arrayType := self._prefix._AppropriateType(prefix), ArrayType):
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't an array object.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		elif len(arrayType._dimensions) != 1:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{self._prefix!s}' of slice '{self!s}' in type mark '{symbol._name!s}' isn't a one-dimensional array.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		else:
			return arrayType

		return None

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this sliced name, its prefix and its range in parentheses with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitSlicedName(self)
		self._prefix.Visit(visitor)
		visitor.VisitLeftParenthesis(self)
		self._range.Visit(visitor)
		visitor.VisitRightParenthesis(self)
		visitor.DepartSlicedName(self)

	def __str__(self) -> str:
		"""
		Formats the sliced name.

		**Format:** ``v(3 downto 0)``

		:returns: Formatted sliced name.
		"""
		return f"{self._prefix!s}({self._range!s})"


@export
class SelectedName(Name):
	"""
	A *selected name* is a name made from multiple words separated by a dot (``.``).

	For example, the library and entity name in a direct entity instantiation is a selected name. Here the entity
	identifier is a selected name. The library identifier is a :class:`simple name <SimpleName>`, which is
	referenced by the selected name via the :attr:`~pyVHDLModel.Name.Name.Prefix` property.

	.. seealso::

	   * :class:`All name <pyVHDLModel.Name.AllName>`
	"""

	def __init__(self, identifier: str, prefix: Name, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a selected name.

		:param identifier: The name's identifier.
		:param prefix:     Reference to the name's prefix, or ``None`` for a simple name.
		:param parent:     Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(identifier, prefix, parent)

	@readonly
	def IsExpandedName(self) -> bool:
		"""
		Check if the name is an expanded name ``library.package.item``: its prefix is a selected name of a simple name.

		:returns: ``True``, if the name is an expanded name ``library.package.item``.
		"""
		return isinstance(self._prefix, SelectedName) and isinstance(self._prefix._prefix, SimpleName)

	def Copy(self) -> Self:
		"""
		Create a copy of this selected name.

		The copy has no parent. Its prefix is a copy of this name's prefix.

		:returns: The new selected name.
		"""
		return self._ModelClass()(self._identifier, self._prefix.Copy())

	def Denote(
		self,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the model entity this selected name denotes as a part of a type mark, which is an attribute name.

		The type mark is an attribute name like ``p.c'subtype`` or ``rec.f'subtype``. Depending on the entity the prefix
		denotes, this name denotes:

		* a library: the package of this name in the library.
		* a package: the declaration of this name in the package
		  (:meth:`~pyVHDLModel.DesignUnit.Package.FindMemberDeclarations`); the declaration says what it denotes
		  (:meth:`~pyVHDLModel.Base.ModelEntity.DenoteBy`).
		* an object of a record type, or an access object designating a record (:meth:`_AppropriateType`): the record
		  element of this name (:attr:`~pyVHDLModel.Type.RecordType.ElementsByIdentifier`).

		A simple name as prefix, which denotes neither a library nor a visible declaration, makes this name an expanded name
		of an enclosing declarative region (IEEE Std 1076-2008, 8.3), e.g. ``e.x'subtype`` of a port ``x`` of the entity
		``e`` or ``proc.v'subtype`` of a variable ``v`` of the process ``proc``: the name is looked up by the region
		(:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.LookupName`) and the declaration says what it denotes.

		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The denoted model entity, or ``None`` if it can't be resolved (reported as a
		                                       warning).
		:raises UnhandledCriticalWarningError: If the prefix is neither visible nor an enclosing region, or the region
		                                       declares nothing of this name, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the library has no package of this name, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the package declares nothing of this name, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the prefix isn't an object of a record type with an element of this
		                                       name, and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel            import Library
		from pyVHDLModel.DesignUnit import DesignUnit, Package
		from pyVHDLModel.Exception  import UnresolvedTypeMarkWarning
		from pyVHDLModel.Type       import RecordType

		if isinstance(prefixName := self._prefix, SimpleName):
			normalizedIdentifier = prefixName._normalizedIdentifier
			result =               region._namespace.Lookup(normalizedIdentifier, place)
			if (
				len(result._declarations) == 0 and not result.HasConflicts and normalizedIdentifier != "work"
				and not place.GetAncestor(DesignUnit).IsLibraryVisible(normalizedIdentifier)
			):
				if len(declarations := region.LookupName(place, symbol, self, UnresolvedTypeMarkWarning)) == 0:
					return None

				return declarations[0].DenoteBy(self, region, place, symbol)

		if (prefix := prefixName.Denote(region, place, symbol)) is None:
			return None

		if isinstance(prefix, Library):
			if (package := prefix._packages.get(self._normalizedIdentifier)) is not None:
				return package

			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{self!s}' of type mark '{symbol._name!s}' isn't a package of library '{prefix._identifier}'.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
			return None
		elif isinstance(prefix, Package):
			if len(declarations := prefix.FindMemberDeclarations(self._normalizedIdentifier)) > 0:
				return declarations[0].DenoteBy(self, region, place, symbol)

			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{self!s}' of type mark '{symbol._name!s}' not found in: {prefix._namespace._name}.",
				symbol=symbol,
				place=place,
				namespaces=(prefix._namespace, )
			))
			return None
		elif isinstance(recordType := prefixName._AppropriateType(prefix), RecordType):
			if (element := recordType._elementsByIdentifier.get(self._normalizedIdentifier)) is not None:
				return element

		WarningCollector.Raise(UnresolvedTypeMarkWarning(
			f"Prefix '{self._prefix!s}' of type mark '{symbol._name!s}' has no record element '{self._identifier}'.",
			symbol=symbol,
			place=place,
			namespaces=(region._namespace, )
		))
		return None

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this selected name and its prefix with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitSelectedName(self)
		self._prefix.Visit(visitor)
		visitor.DepartSelectedName(self)

	def __str__(self) -> str:
		"""
		Formats the selected name.

		**Format:** ``rec.elem``

		:returns: Formatted selected name.
		"""
		return f"{self._prefix!s}.{self._identifier}"


@export
class AttributeName(Name):
	"""
	Represents a name selecting an attribute of its prefix.

	An attribute name may have a signature after its prefix, which selects an overload of the subprogram or enumeration
	literal the prefix denotes, and a parameter expression after its attribute designator (IEEE Std 1076-2008, 8.6),
	e.g. the dimension of ``A'range(2)``. For an attribute of kind function, a parenthesized expression following the
	attribute designator is part of a function call
	(:attr:`PredefinedAttribute.AcceptsParameter <pyVHDLModel.Name.PredefinedAttribute.AcceptsParameter>`).

	.. admonition:: Example

	   .. code-block:: VHDL

	      for i in v'range loop
	      --       ^^^^^^^        <- the attribute name

	      for i in m'range(2) loop
	      --       ^^^^^^^^^^     <- an attribute name with a parameter

	      constant p : string := f[integer return bit]'path_name;
	      --                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^  <- an attribute name with a signature
	"""

	_predefinedAttribute: Nullable[PredefinedAttribute]  #: The predefined attribute, or ``None`` if user-defined.
	_kind:                Nullable[AttributeKind]        #: The kind, or ``None`` if not resolved or user-defined.
	_signature:           Nullable[SubprogramSignature]  #: The signature after the prefix, or ``None`` if none was given.
	_parameter:           Nullable[ExpressionUnion]      #: The parameter expression, or ``None`` if none was given.

	def __init__(
		self,
		identifier: str,
		prefix:     Name,
		parent:     Nullable[ModelEntity] =         None,
		*,
		signature:  Nullable[SubprogramSignature] = None,
		parameter:  Nullable[ExpressionUnion] =     None
	) -> None:
		"""
		Initializes a name selecting an attribute of its prefix.

		:param identifier: The name's identifier.
		:param prefix:     Reference to the name's prefix, or ``None`` for a simple name.
		:param parent:     Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param signature:  Optional, the signature selecting an overload of the subprogram or enumeration literal the
		                   prefix denotes. Default: ``None``, no signature. |br|
		                   The signature becomes a child of this name, its type marks children of the signature.
		:param parameter:  Optional, the parameter expression after the attribute designator. Default: ``None``, no
		                   parameter. |br|
		                   The expression becomes a child of this name.
		:raises TypeError: If parameter 'signature' is not of type :class:`~pyVHDLModel.Subprogram.SubprogramSignature`.
		:raises TypeError: If parameter 'parameter' is not an expression.
		"""
		super().__init__(identifier, prefix, parent)

		from pyVHDLModel.Expression import BaseExpression
		from pyVHDLModel.Subprogram import SubprogramSignature
		from pyVHDLModel.Symbol     import Symbol

		if signature is not None and not isinstance(signature, SubprogramSignature):
			ex = TypeError("Parameter 'signature' is not of type 'SubprogramSignature'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(signature)}'.")
			raise ex

		if parameter is not None and not isinstance(parameter, (BaseExpression, Symbol)):
			ex = TypeError("Parameter 'parameter' is not an expression.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parameter)}'.")
			raise ex

		self._predefinedAttribute = PredefinedAttribute._value2member_map_.get(self._normalizedIdentifier)
		self._kind =                None

		self._signature = signature
		if signature is not None:
			signature.Parent = self
			for typeMark in signature._parameterTypes:
				typeMark.Parent = signature

			if signature._returnType is not None:
				signature._returnType.Parent = signature

		self._parameter = parameter
		if parameter is not None:
			parameter.Parent = self

	@readonly
	def PredefinedAttribute(self) -> Nullable[PredefinedAttribute]:
		"""
		Read-only property to access the predefined attribute this name selects (:attr:`_predefinedAttribute`).

		:returns: The predefined attribute, or ``None`` for a user-defined attribute.
		"""
		return self._predefinedAttribute

	@readonly
	def Kind(self) -> Nullable[AttributeKind]:
		"""
		Read-only property to access the kind of this attribute name (:attr:`_kind`).

		The kind is one of the possible kinds of the predefined attribute
		(:attr:`PredefinedAttribute.Kinds <pyVHDLModel.Name.PredefinedAttribute.Kinds>`). The analysis sets it, once it
		resolved the prefix and the attribute name denotes what the attribute defines for this prefix (:meth:`Denote`).
		The analysis resolves the attribute names of type marks only.

		:returns: The kind, or ``None`` if not resolved by the analysis or if the attribute is user-defined.
		"""
		return self._kind

	@readonly
	def Signature(self) -> Nullable[SubprogramSignature]:
		"""
		Read-only property to access the signature after the prefix (:attr:`_signature`).

		:returns: The signature, or ``None`` if not set.
		"""
		return self._signature

	@readonly
	def Parameter(self) -> Nullable[ExpressionUnion]:
		"""
		Read-only property to access the parameter expression after the attribute designator (:attr:`_parameter`).

		:returns: The parameter expression, or ``None`` if not set.
		"""
		return self._parameter

	def Copy(self) -> Self:
		"""
		Create a copy of this attribute name.

		The copy has no parent. Its prefix, signature and parameter expression are copies of this name's prefix, signature
		and parameter expression.

		:returns: The new attribute name.
		"""
		signature = None if self._signature is None else self._signature.Copy()
		parameter = None if self._parameter is None else self._parameter.Copy()
		return self._ModelClass()(self._identifier, self._prefix.Copy(), signature=signature, parameter=parameter)

	def Denote(
		self,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the type or subtype this attribute name denotes as a type mark or as a part of one (IEEE Std 1076-2008,
		16.2).

		Depending on the predefined attribute (:attr:`PredefinedAttribute`), this name denotes:

		* ``'subtype``: the subtype of the object its prefix denotes.
		* ``'element``: the element subtype of the array type or subtype, or of the array object, its prefix denotes.
		* ``'index``: the index subtype of the dimension its parameter selects (:attr:`Parameter`, default: ``1``) of the
		  array type or subtype, or of the array object, its prefix denotes (IEEE Std 1076-2019, 16.2.3).
		* ``'designated_subtype``: the designated subtype of the access or file type or subtype, or of the object of such a
		  type, its prefix denotes (IEEE Std 1076-2019, 16.2.2).
		* ``'base``: the base type of the type or subtype its prefix denotes; only allowed as the prefix of another
		  attribute.
		* ``'record``: the range record (:attr:`~pyVHDLModel.Type.ScalarType.RangeRecord`) of the base type of the range
		  its prefix denotes, ``'range`` or ``'reverse_range`` (IEEE Std 1076-2019, 16.2.6): of a scalar type or subtype,
		  or of an object of a scalar subtype; or of the index subtype of the dimension the range attribute's parameter
		  selects of an array type or subtype, or of an array object.

		An object is an object declaration, a record element, an object alias (an alias with a subtype indication), or an
		object without a declaration, whose subtype a name like ``m(0)`` or ``ptr.all`` denotes; a type is a type or subtype
		declaration. The constraint of a subtype indication isn't represented: ``s'subtype`` of
		``signal s : bit_vector(3 downto 0)`` denotes ``bit_vector``, ``s'index`` denotes the index subtype ``natural``
		of ``bit_vector``. The parameter selecting a dimension is an integer literal.

		If this name denotes a type or subtype, its kind (:attr:`Kind`) is set. The kind of the range attribute ``'record``
		is applied to is set, once it denotes the range of a scalar type.

		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The denoted type or subtype, or ``None`` if it can't be resolved (reported as
		                                       a warning).
		:raises UnhandledCriticalWarningError: If the prefix of ``'subtype`` isn't an object, or the object's subtype isn't
		                                       resolved, and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the prefix of ``'element`` or ``'index`` isn't an array, or the array's
		                                       element type isn't resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the prefix of ``'designated_subtype`` isn't of an access or a file type,
		                                       or the designated subtype isn't resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the parameter of ``'index`` or of the range attribute of ``'record``
		                                       isn't an integer literal, or doesn't select a dimension, or the
		                                       dimension's index subtype isn't a resolved type mark, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If ``'base`` is the type mark itself, or its prefix isn't a type, or its
		                                       base type isn't resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the prefix of ``'record`` isn't ``'range`` or ``'reverse_range`` of a
		                                       scalar type, an array type, or of an object of such a subtype, or the range
		                                       attribute of a scalar type has a parameter, or the scalar type has no range
		                                       record, and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the attribute denotes no type, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel.Declaration import Alias
		from pyVHDLModel.Exception   import UnresolvedTypeMarkWarning
		from pyVHDLModel.Object      import Obj
		from pyVHDLModel.Type        import AccessType, ArrayType, BaseType, FileType, RecordTypeElement, ScalarType

		self._kind = None
		attribute =  self._predefinedAttribute
		if attribute is PredefinedAttribute.Record:
			rangeName = self._prefix
			if not isinstance(rangeName, AttributeName) or rangeName._predefinedAttribute not in (
				PredefinedAttribute.Range,
				PredefinedAttribute.ReverseRange
			):
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Prefix '{rangeName!s}' of type mark '{symbol._name!s}' isn't a range attribute.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
				return None

			rangeName._kind = None
			if (prefix := rangeName._prefix.Denote(region, place, symbol)) is None:
				return None

			if isinstance(prefix, (Obj, RecordTypeElement, Alias)):
				prefixType = prefix._subtype._reference
			elif isinstance(prefix, BaseType):
				prefixType = prefix
			else:
				prefixType = None

			if prefixType is not None and isinstance(arrayType := prefixType.BaseType, ArrayType):
				if (prefixType := rangeName._DenoteIndexSubtype(arrayType, region, place, symbol)) is None:
					return None
			elif rangeName._parameter is not None:
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Prefix '{rangeName._prefix!s}' of type mark '{symbol._name!s}' isn't an array, which a parameter requires.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
				return None

			if prefixType is None or not isinstance(scalarType := prefixType.BaseType, ScalarType):
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Prefix '{rangeName._prefix!s}' of type mark '{symbol._name!s}' isn't of a scalar or an array type.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
				return None

			rangeName._kind = AttributeKind.Range
			if (rangeRecord := scalarType.RangeRecord) is None:
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Scalar type '{scalarType._identifier}' of type mark '{symbol._name!s}' has no range record (VHDL-2019).",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
				return None

			self._kind = AttributeKind.Type
			return rangeRecord
		elif (prefix := self._prefix.Denote(region, place, symbol)) is None:
			return None

		if attribute is PredefinedAttribute.Subtype:
			if self._prefix._DENOTES_OBJECT:
				self._kind = AttributeKind.Subtype
				return prefix
			elif not isinstance(prefix, (Obj, RecordTypeElement, Alias)):
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't an object.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
			elif (subtype := prefix._subtype._reference) is None:
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Subtype of prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't resolved.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
			else:
				self._kind = AttributeKind.Subtype
				return subtype
		elif (
			attribute is PredefinedAttribute.Element or attribute is PredefinedAttribute.Index
			or attribute is PredefinedAttribute.DesignatedSubtype
		):
			if isinstance(prefix, (Obj, RecordTypeElement, Alias)):
				prefixType = prefix._subtype._reference
			elif isinstance(prefix, BaseType):
				prefixType = prefix
			else:
				prefixType = None

			if attribute is PredefinedAttribute.DesignatedSubtype:
				if prefixType is None or not isinstance(accessType := prefixType.BaseType, (AccessType, FileType)):
					WarningCollector.Raise(UnresolvedTypeMarkWarning(
						f"Prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't of an access or a file type.",
						symbol=symbol,
						place=place,
						namespaces=(region._namespace, )
					))
				elif (designatedSubtype := accessType._designatedSubtype._reference) is None:
					WarningCollector.Raise(UnresolvedTypeMarkWarning(
						f"Designated subtype of prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't resolved.",
						symbol=symbol,
						place=place,
						namespaces=(region._namespace, )
					))
				else:
					self._kind = AttributeKind.Subtype
					return designatedSubtype
			elif prefixType is None or not isinstance(arrayType := prefixType.BaseType, ArrayType):
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't an array.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
			elif attribute is PredefinedAttribute.Index:
				if (indexSubtype := self._DenoteIndexSubtype(arrayType, region, place, symbol)) is not None:
					self._kind = AttributeKind.Subtype

				return indexSubtype
			elif (elementType := arrayType._elementType._reference) is None:
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Element type of prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't resolved.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
			else:
				self._kind = AttributeKind.Subtype
				return elementType
		elif attribute is PredefinedAttribute.Base:
			if self is symbol._name:
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Attribute name '{self!s}' isn't allowed as type mark: 'base is only a prefix of an attribute.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
			elif self._prefix._DENOTES_OBJECT or not isinstance(prefix, BaseType):
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't a type.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
			elif (baseType := prefix.BaseType) is None:
				WarningCollector.Raise(UnresolvedTypeMarkWarning(
					f"Base type of prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't resolved.",
					symbol=symbol,
					place=place,
					namespaces=(region._namespace, )
				))
			else:
				self._kind = AttributeKind.Type
				return baseType
		else:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Attribute name '{self!s}' doesn't denote a type.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))

		return None

	def _DenoteIndexSubtype(
		self,
		arrayType: ArrayType,
		region:    DeclarativeRegionMixin,
		place:     ModelEntity,
		symbol:    Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the index subtype of the dimension of an array type, which the parameter of this attribute name selects.

		The parameter is an integer literal, the number of the dimension (IEEE Std 1076-2019, 16.2.3); without a
		parameter, it's the first dimension.

		:param arrayType:                      The array type the prefix of this attribute name denotes.
		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The index subtype, or ``None`` if it can't be resolved (reported as a
		                                       warning).
		:raises UnhandledCriticalWarningError: If the parameter isn't an integer literal, or doesn't select a dimension,
		                                       or the dimension's index subtype isn't a resolved type mark, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel.Exception  import UnresolvedTypeMarkWarning
		from pyVHDLModel.Expression import IntegerLiteral
		from pyVHDLModel.Symbol     import SubtypeSymbol

		if (parameter := self._parameter) is None:
			dimension = 1
		elif isinstance(parameter, IntegerLiteral):
			dimension = parameter._value
		else:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Parameter '{parameter!s}' of '{self!s}' in type mark '{symbol._name!s}' isn't an integer literal.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
			return None

		dimensions = arrayType._dimensions
		if not 1 <= dimension <= len(dimensions):
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Parameter '{dimension}' of '{self!s}' in type mark '{symbol._name!s}' is out of range 1..{len(dimensions)} "
				f"of array type '{arrayType._identifier}'.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		elif not isinstance(indexSubtype := dimensions[dimension - 1], SubtypeSymbol):
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Index range {dimension} of array type '{arrayType._identifier}' of type mark '{symbol._name!s}' isn't a "
				"type mark.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		elif (reference := indexSubtype._reference) is None:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Index subtype {dimension} of array type '{arrayType._identifier}' of type mark '{symbol._name!s}' isn't "
				"resolved.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		else:
			return reference

		return None

	def ResetKinds(self) -> None:
		"""
		Reset the kind of this attribute name (:attr:`Kind`) and the kinds of the attribute names among its prefixes, which
		:meth:`Denote` derived.
		"""
		self._kind = None
		super().ResetKinds()

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this attribute name, its prefix, its signature (if any) and its parameter expression (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitAttributeName(self)
		self._prefix.Visit(visitor)
		if self._signature is not None:
			self._signature.Visit(visitor)

		visitor.VisitAttributeDesignator(self)
		if self._parameter is not None:
			visitor.VisitLeftParenthesis(self)
			self._parameter.Visit(visitor)
			visitor.VisitRightParenthesis(self)

		visitor.DepartAttributeName(self)

	def __str__(self) -> str:
		"""
		Formats the attribute name.

		**Format:** ``v'range``, ``m'range(2)`` or ``f[integer return bit]'path_name``

		:returns: Formatted attribute name.
		"""
		signature = "" if self._signature is None else str(self._signature)
		parameter = "" if self._parameter is None else f"({self._parameter!s})"
		return f"{self._prefix!s}{signature}'{self._identifier}{parameter}"


@export
class AllName(SelectedName):
	"""
	The *all name* represents the reserved word ``all`` used in names.

	Most likely this name is used in use-statements.
	"""
	_DENOTES_OBJECT: ClassVar[bool] = True  #: The object an access value designates.

	def __init__(self, prefix: Name, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes an ``all`` name.

		:param prefix: Reference to the name's prefix, or ``None`` for a simple name.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__("all", prefix, parent)  # TODO: the case of 'ALL' is not preserved

	@readonly
	def IsExpandedName(self) -> bool:
		"""
		Check if the name is an expanded name ``library.package.item``: a name ending in ``all`` isn't one.

		:returns: ``False``
		"""
		return False

	def Copy(self) -> Self:
		"""
		Create a copy of this ``all`` name.

		The copy has no parent. Its prefix is a copy of this name's prefix.

		:returns: The new ``all`` name.
		"""
		return self._ModelClass()(self._prefix.Copy())

	def Denote(
		self,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the designated subtype of the object this ``all`` name denotes as a part of a type mark (IEEE Std
		1076-2008, 8.3).

		The type mark is an attribute name like ``ptr.all'subtype``. The prefix denotes an object of an access type
		(:meth:`_TypeOfObject`); this name denotes the object the access value designates, an object without a declaration
		represented by the designated subtype of the access type.

		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The designated subtype, or ``None`` if it can't be resolved (reported as a
		                                       warning).
		:raises UnhandledCriticalWarningError: If the prefix isn't an object of an access type, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the designated subtype isn't resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedTypeMarkWarning`.
		"""
		from pyVHDLModel.Exception import UnresolvedTypeMarkWarning
		from pyVHDLModel.Type      import AccessType

		if (prefix := self._prefix.Denote(region, place, symbol)) is None:
			return None
		elif not isinstance(accessType := self._prefix._TypeOfObject(prefix), AccessType):
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't an object of an access type.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		elif (designatedSubtype := accessType._designatedSubtype._reference) is None:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Designated subtype of prefix '{self._prefix!s}' of type mark '{symbol._name!s}' isn't resolved.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
		else:
			return designatedSubtype

		return None

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this ``all`` name and its prefix (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitAllName(self)
		if self._prefix is not None:
			self._prefix.Visit(visitor)

		visitor.DepartAllName(self)


@export
class OpenName(Name):
	"""
	The *open name* represents the reserved word ``open``.

	Most likely this name is used in port associations.
	"""
	def __init__(self, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes an ``open`` name.

		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__("open", parent=parent)  # TODO: the case of 'OPEN' is not preserved

	def Copy(self) -> Self:
		"""
		Create a copy of this ``open`` name.

		The copy has no parent.

		:returns: The new ``open`` name.
		"""
		return self._ModelClass()()

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this ``open`` name with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitOpenName(self)
		visitor.DepartOpenName(self)

	def __str__(self) -> str:
		"""
		Formats the open name.

		**Format:** ``open``

		:returns: Formatted open name.
		"""
		return "open"


@export
class PathnameElement(ModelEntity):
	"""
	Represents a pathname element of an external pathname (IEEE Std 1076-2008, 8.7).

	A pathname element is an entity simple name, a component instantiation label, a block label, a generate statement
	label or a package simple name. The label of a for generate statement has an index (:data:`Index`), a static
	expression selecting an iteration.

	.. admonition:: Example

	   .. code-block:: VHDL

	      alias s is <<signal .tb.gen(3).dut.s : bit>>;
	      --                      ^^^^^^              <- a pathname element with an index
	"""

	_identifier:           str                        #: The simple name or label.
	_normalizedIdentifier: str                        #: The normalized (lower case) simple name or label.
	_index:                Nullable[ExpressionUnion]  #: The index of a for generate statement, or ``None``.

	def __init__(
		self,
		identifier: str,
		index:      Nullable[ExpressionUnion] = None,
		parent:     Nullable[ModelEntity] =     None
	) -> None:
		"""
		Initializes a pathname element of an external pathname.

		:param identifier:  The simple name or label.
		:param index:       Optional, the static expression selecting an iteration of a for generate statement. Default:
		                    ``None``, no index. |br|
		                    The expression becomes a child of this pathname element.
		:param parent:      Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError: If parameter 'identifier' is None.
		:raises TypeError:  If parameter 'identifier' is not of type :class:`str`.
		:raises ValueError: If parameter 'identifier' is empty.
		:raises TypeError:  If parameter 'index' is not an expression.
		"""
		super().__init__(parent)

		from pyVHDLModel.Expression import BaseExpression
		from pyVHDLModel.Symbol     import Symbol

		if identifier is None:
			raise ValueError("Parameter 'identifier' is None.")
		elif not isinstance(identifier, str):
			ex = TypeError("Parameter 'identifier' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(identifier)}'.")
			raise ex
		elif identifier == "":
			raise ValueError("Parameter 'identifier' is empty.")

		if index is not None and not isinstance(index, (BaseExpression, Symbol)):
			ex = TypeError("Parameter 'index' is not an expression.")
			ex.add_note(f"Got type '{getFullyQualifiedName(index)}'.")
			raise ex

		self._identifier =           identifier
		self._normalizedIdentifier = identifier.lower()
		self._index =                index
		if index is not None:
			index.Parent = self

	@readonly
	def Identifier(self) -> str:
		"""
		Read-only property to access the simple name or label (:attr:`_identifier`).

		:returns: The simple name or label.
		"""
		return self._identifier

	@readonly
	def NormalizedIdentifier(self) -> str:
		"""
		Read-only property to access the normalized simple name or label (:attr:`_normalizedIdentifier`).

		:returns: The simple name or label (normalized).
		"""
		return self._normalizedIdentifier

	@readonly
	def Index(self) -> Nullable[ExpressionUnion]:
		"""
		Read-only property to access the index of a for generate statement (:attr:`_index`).

		:returns: The index, or ``None`` if not set.
		"""
		return self._index

	def Copy(self) -> Self:
		"""
		Create a copy of this pathname element.

		The copy has no parent. Its index, if any, is a copy of this element's index.

		:returns: The new pathname element.
		"""
		index = None if self._index is None else self._index.Copy()
		return self._ModelClass()(self._identifier, index)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this pathname element and its index in parentheses (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitPathnameElement(self)
		if self._index is not None:
			visitor.VisitLeftParenthesis(self)
			self._index.Visit(visitor)
			visitor.VisitRightParenthesis(self)

		visitor.DepartPathnameElement(self)

	def __str__(self) -> str:
		"""
		Formats the pathname element.

		**Format:** ``dut`` or ``gen(3)``

		:returns: Formatted pathname element.
		"""
		if self._index is None:
			return self._identifier

		return f"{self._identifier}({self._index!s})"


@export
@abstractclass
class ExternalPathname(ModelEntity):
	"""
	Base-class of the external pathnames of an external name (IEEE Std 1076-2008, 8.7).

	An external pathname is a sequence of names (:data:`Elements`), each followed by a dot, ending in the simple name of
	the denoted object (:data:`ObjectIdentifier`). The pathname isn't resolved: the elaborated design hierarchy, which it
	names, isn't part of the model.

	.. seealso::

	   :class:`~pyVHDLModel.Name.AbsolutePathname`
	      |rarr| A pathname starting at the root of the design hierarchy: ``.tb.dut.s``.
	   :class:`~pyVHDLModel.Name.RelativePathname`
	      |rarr| A pathname starting at the innermost concurrent region: ``^.dut.s``.
	   :class:`~pyVHDLModel.Name.PackagePathname`
	      |rarr| A pathname of an object in a package: ``@lib.pkg.c``.
	"""

	_elements:                   list[PathnameElement]  #: List of the pathname elements, before the object simple name.
	_objectIdentifier:           str                    #: The simple name of the denoted object.
	_normalizedObjectIdentifier: str                    #: The normalized (lower case) simple name of the denoted object.

	def __init__(
		self,
		elements:         Iterable[PathnameElement],
		objectIdentifier: str,
		parent:           Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes an external pathname.

		:param elements:         The pathname elements, before the object simple name. |br|
		                         Each element becomes a child of this pathname.
		:param objectIdentifier: The simple name of the denoted object.
		:param parent:           Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError:      If parameter 'elements' is None.
		:raises TypeError:       If parameter 'elements' is not iterable.
		:raises TypeError:       If an element of parameter 'elements' is not of type :class:`PathnameElement`.
		:raises ValueError:      If parameter 'objectIdentifier' is None.
		:raises TypeError:       If parameter 'objectIdentifier' is not of type :class:`str`.
		:raises ValueError:      If parameter 'objectIdentifier' is empty.
		"""
		super().__init__(parent)

		if elements is None:
			raise ValueError("Parameter 'elements' is None.")
		elif not isinstance(elements, Iterable):
			ex = TypeError("Parameter 'elements' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(elements)}'.")
			raise ex

		self._elements = elementList = []
		for element in elements:
			if not isinstance(element, PathnameElement):
				ex = TypeError("Parameter 'elements' contains an element, which is not of type 'PathnameElement'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
				raise ex

			elementList.append(element)
			element.Parent = self

		if objectIdentifier is None:
			raise ValueError("Parameter 'objectIdentifier' is None.")
		elif not isinstance(objectIdentifier, str):
			ex = TypeError("Parameter 'objectIdentifier' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(objectIdentifier)}'.")
			raise ex
		elif objectIdentifier == "":
			raise ValueError("Parameter 'objectIdentifier' is empty.")

		self._objectIdentifier =           objectIdentifier
		self._normalizedObjectIdentifier = objectIdentifier.lower()

	@readonly
	def Elements(self) -> list[PathnameElement]:
		"""
		Read-only property to access the pathname elements before the object simple name (:attr:`_elements`).

		:returns: List of pathname elements.
		"""
		return self._elements

	@readonly
	def ObjectIdentifier(self) -> str:
		"""
		Read-only property to access the simple name of the denoted object (:attr:`_objectIdentifier`).

		:returns: The object simple name.
		"""
		return self._objectIdentifier

	@readonly
	def NormalizedObjectIdentifier(self) -> str:
		"""
		Read-only property to access the normalized simple name of the denoted object
		(:attr:`_normalizedObjectIdentifier`).

		:returns: The object simple name (normalized).
		"""
		return self._normalizedObjectIdentifier

	def _VisitElements(self, visitor: Visitor) -> None:
		"""
		Walk the pathname elements of this pathname with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		for element in self._elements:
			element.Visit(visitor)

	def _FormatElements(self) -> str:
		"""
		Format the pathname elements, each followed by a dot, and the object simple name.

		**Format:** ``tb.dut.s``

		:returns: Formatted pathname elements and object simple name.
		"""
		return "".join(f"{element!s}." for element in self._elements) + self._objectIdentifier


@export
class AbsolutePathname(ExternalPathname):
	"""
	Represents an absolute pathname (IEEE Std 1076-2008, 8.7): it starts at the root of the design hierarchy.

	The first pathname element is the entity simple name of the root of the design hierarchy.

	.. admonition:: Example

	   .. code-block:: VHDL

	      alias s is <<signal .tb.dut.s : bit>>;
	      --                  ^^^^^^^^^         <- the absolute pathname
	"""

	def Copy(self) -> Self:
		"""
		Create a copy of this absolute pathname.

		The copy has no parent. Its elements are copies of this pathname's elements.

		:returns: The new absolute pathname.
		"""
		return self._ModelClass()([element.Copy() for element in self._elements], self._objectIdentifier)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this absolute pathname and its elements with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitAbsolutePathname(self)
		self._VisitElements(visitor)
		visitor.DepartAbsolutePathname(self)

	def __str__(self) -> str:
		"""
		Formats the absolute pathname.

		**Format:** ``.tb.dut.s``

		:returns: Formatted absolute pathname.
		"""
		return f".{self._FormatElements()}"


@export
class RelativePathname(ExternalPathname):
	"""
	Represents a relative pathname (IEEE Std 1076-2008, 8.7): it starts at the innermost concurrent region.

	Each circumflex accent followed by a dot (``^.``) goes up to the enclosing concurrent region (:data:`ParentCount`).

	.. admonition:: Example

	   .. code-block:: VHDL

	      alias s is <<signal ^.^.dut.s : bit>>;
	      --                  ^^^^^^^^^         <- the relative pathname, parent count 2
	"""

	_parentCount: int  #: The number of circumflex accents followed by a dot.

	def __init__(
		self,
		parentCount:      int,
		elements:         Iterable[PathnameElement],
		objectIdentifier: str,
		parent:           Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a relative pathname.

		:param parentCount:      The number of circumflex accents followed by a dot (``^.``) at the beginning.
		:param elements:         The pathname elements, before the object simple name. |br|
		                         Each element becomes a child of this pathname.
		:param objectIdentifier: The simple name of the denoted object.
		:param parent:           Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError:      If parameter 'parentCount' is None.
		:raises TypeError:       If parameter 'parentCount' is not of type :class:`int`.
		:raises ValueError:      If parameter 'parentCount' is negative.
		"""
		super().__init__(elements, objectIdentifier, parent)

		if parentCount is None:
			raise ValueError("Parameter 'parentCount' is None.")
		elif not isinstance(parentCount, int) or isinstance(parentCount, bool):
			ex = TypeError("Parameter 'parentCount' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parentCount)}'.")
			raise ex
		elif parentCount < 0:
			ex = ValueError("Parameter 'parentCount' is negative.")
			ex.add_note(f"Got value '{parentCount}'.")
			raise ex

		self._parentCount = parentCount

	@readonly
	def ParentCount(self) -> int:
		"""
		Read-only property to access the number of circumflex accents followed by a dot (:attr:`_parentCount`).

		:returns: The number of concurrent regions to go up.
		"""
		return self._parentCount

	def Copy(self) -> Self:
		"""
		Create a copy of this relative pathname.

		The copy has no parent. Its elements are copies of this pathname's elements.

		:returns: The new relative pathname.
		"""
		return self._ModelClass()(self._parentCount, [element.Copy() for element in self._elements], self._objectIdentifier)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this relative pathname and its elements with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitRelativePathname(self)
		self._VisitElements(visitor)
		visitor.DepartRelativePathname(self)

	def __str__(self) -> str:
		"""
		Formats the relative pathname.

		**Format:** ``^.^.dut.s``

		:returns: Formatted relative pathname.
		"""
		return f"{'^.' * self._parentCount}{self._FormatElements()}"


@export
class PackagePathname(ExternalPathname):
	"""
	Represents a package pathname (IEEE Std 1076-2008, 8.7): an object declared in a package of a library.

	The library logical name (:data:`LibraryIdentifier`) is followed by one or more package simple names
	(:data:`~ExternalPathname.Elements`), the names of nested packages.

	.. admonition:: Example

	   .. code-block:: VHDL

	      alias c is <<constant @lib.pkg.c : natural>>;
	      --                    ^^^^^^^^^^             <- the package pathname
	"""

	_libraryIdentifier:           str  #: The library logical name.
	_normalizedLibraryIdentifier: str  #: The normalized (lower case) library logical name.

	def __init__(
		self,
		libraryIdentifier: str,
		packages:          Iterable[PathnameElement],
		objectIdentifier:  str,
		parent:            Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a package pathname.

		:param libraryIdentifier: The library logical name.
		:param packages:          The package simple names, the outermost package first. |br|
		                          Each element becomes a child of this pathname.
		:param objectIdentifier:  The simple name of the denoted object.
		:param parent:            Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError:       If parameter 'libraryIdentifier' is None.
		:raises TypeError:        If parameter 'libraryIdentifier' is not of type :class:`str`.
		:raises ValueError:       If parameter 'libraryIdentifier' is empty.
		:raises ValueError:       If parameter 'packages' is empty.
		:raises ValueError:       If a package simple name of parameter 'packages' has an index.
		"""
		super().__init__(packages, objectIdentifier, parent)

		if libraryIdentifier is None:
			raise ValueError("Parameter 'libraryIdentifier' is None.")
		elif not isinstance(libraryIdentifier, str):
			ex = TypeError("Parameter 'libraryIdentifier' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(libraryIdentifier)}'.")
			raise ex
		elif libraryIdentifier == "":
			raise ValueError("Parameter 'libraryIdentifier' is empty.")

		if len(self._elements) == 0:
			raise ValueError("Parameter 'packages' is empty.")

		for package in self._elements:
			if package._index is not None:
				ex = ValueError("Parameter 'packages' contains a package simple name with an index.")
				ex.add_note(f"Got value '{package!s}'.")
				raise ex

		self._libraryIdentifier =           libraryIdentifier
		self._normalizedLibraryIdentifier = libraryIdentifier.lower()

	@readonly
	def LibraryIdentifier(self) -> str:
		"""
		Read-only property to access the library logical name (:attr:`_libraryIdentifier`).

		:returns: The library logical name.
		"""
		return self._libraryIdentifier

	@readonly
	def NormalizedLibraryIdentifier(self) -> str:
		"""
		Read-only property to access the normalized library logical name (:attr:`_normalizedLibraryIdentifier`).

		:returns: The library logical name (normalized).
		"""
		return self._normalizedLibraryIdentifier

	def Copy(self) -> Self:
		"""
		Create a copy of this package pathname.

		The copy has no parent. Its package simple names are copies of this pathname's package simple names.

		:returns: The new package pathname.
		"""
		return self._ModelClass()(
			self._libraryIdentifier, [element.Copy() for element in self._elements], self._objectIdentifier
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this package pathname and its package simple names with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitPackagePathname(self)
		self._VisitElements(visitor)
		visitor.DepartPackagePathname(self)

	def __str__(self) -> str:
		"""
		Formats the package pathname.

		**Format:** ``@lib.pkg.c``

		:returns: Formatted package pathname.
		"""
		return f"@{self._libraryIdentifier}.{self._FormatElements()}"


@export
@abstractclass
class ExternalName(Name):
	"""
	Base-class of the external names (IEEE Std 1076-2008, 8.7): a name denoting an object declared in the design
	hierarchy by an external pathname (:data:`Pathname`).

	The object class (constant, signal or variable) is the class of the external name. The subtype indication
	(:data:`Subtype`) gives the subtype, by which the object is viewed. An external name has no prefix and no identifier
	of its own; the object simple name is the pathname's :data:`~ExternalPathname.ObjectIdentifier`.

	.. seealso::

	   :class:`~pyVHDLModel.Name.ExternalConstantName`
	      |rarr| An external constant name: ``<<constant .tb.c : natural>>``.
	   :class:`~pyVHDLModel.Name.ExternalSignalName`
	      |rarr| An external signal name: ``<<signal .tb.dut.s : bit>>``.
	   :class:`~pyVHDLModel.Name.ExternalVariableName`
	      |rarr| An external variable name: ``<<variable .tb.v : integer>>``.
	"""

	_OBJECT_KEYWORD: ClassVar[tuple[ReservedWord, ...]]  #: The reserved word of the object class.

	_pathname: ExternalPathname  #: The external pathname.
	_subtype:  Symbol            #: The subtype indication.

	def __init__(self, pathname: ExternalPathname, subtype: Symbol, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes an external name.

		:param pathname:    The external pathname. |br|
		                    The pathname becomes a child of this name.
		:param subtype:     The subtype indication. |br|
		                    The subtype indication becomes a child of this name.
		:param parent:      Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError: If parameter 'pathname' is None.
		:raises TypeError:  If parameter 'pathname' is not of type :class:`ExternalPathname`.
		:raises ValueError: If parameter 'subtype' is None.
		:raises TypeError:  If parameter 'subtype' is not of type :class:`~pyVHDLModel.Symbol.Symbol`.
		"""
		super().__init__("", parent=parent)

		from pyVHDLModel.Symbol import Symbol

		if pathname is None:
			raise ValueError("Parameter 'pathname' is None.")
		elif not isinstance(pathname, ExternalPathname):
			ex = TypeError("Parameter 'pathname' is not of type 'ExternalPathname'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(pathname)}'.")
			raise ex

		if subtype is None:
			raise ValueError("Parameter 'subtype' is None.")
		elif not isinstance(subtype, Symbol):
			ex = TypeError("Parameter 'subtype' is not of type 'Symbol'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(subtype)}'.")
			raise ex

		self._pathname =  pathname
		pathname.Parent = self
		self._subtype =   subtype
		subtype.Parent =  self

	@readonly
	def Pathname(self) -> ExternalPathname:
		"""
		Read-only property to access the external pathname (:attr:`_pathname`).

		:returns: The external pathname.
		"""
		return self._pathname

	@readonly
	def Subtype(self) -> Symbol:
		"""
		Read-only property to access the subtype indication (:attr:`_subtype`).

		:returns: The subtype indication.
		"""
		return self._subtype

	def Copy(self) -> Self:
		"""
		Create a copy of this external name.

		The copy has no parent. Its pathname and subtype indication are copies of this name's pathname and subtype
		indication.

		:returns: The new external name.
		"""
		return self._ModelClass()(self._pathname.Copy(), self._subtype.Copy())

	def _VisitParts(self, visitor: Visitor) -> None:
		"""
		Walk the pathname, the colon and the subtype indication of this external name with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		self._pathname.Visit(visitor)
		visitor.VisitColon(self)
		self._subtype.Visit(visitor)

	def __str__(self) -> str:
		"""
		Formats the external name.

		**Format:** ``<<signal .tb.dut.s : bit>>``

		:returns: Formatted external name.
		"""
		return f"<<{' '.join(self._OBJECT_KEYWORD)} {self._pathname!s} : {self._subtype!s}>>"


@export
class ExternalConstantName(ExternalName):
	"""
	Represents an external constant name (IEEE Std 1076-2008, 8.7).

	.. admonition:: Example

	   .. code-block:: VHDL

	      constant width : natural := <<constant .tb.dut.WIDTH : natural>>;
	      --                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^  <- the external constant name
	"""

	_OBJECT_KEYWORD: ClassVar[tuple[ReservedWord, ...]] = (ReservedWord.Constant, )  #: The reserved word ``constant``.

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this external constant name, its pathname and its subtype indication with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitExternalConstantName(self)
		self._VisitParts(visitor)
		visitor.DepartExternalConstantName(self)


@export
class ExternalSignalName(ExternalName):
	"""
	Represents an external signal name (IEEE Std 1076-2008, 8.7).

	.. admonition:: Example

	   .. code-block:: VHDL

	      alias s is <<signal .tb.dut.s : bit>>;
	      --         ^^^^^^^^^^^^^^^^^^^^^^^^^^  <- the external signal name
	"""

	_OBJECT_KEYWORD: ClassVar[tuple[ReservedWord, ...]] = (ReservedWord.Signal, )  #: The reserved word ``signal``.

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this external signal name, its pathname and its subtype indication with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitExternalSignalName(self)
		self._VisitParts(visitor)
		visitor.DepartExternalSignalName(self)


@export
class ExternalVariableName(ExternalName):
	"""
	Represents an external variable name (IEEE Std 1076-2008, 8.7), which denotes a shared variable.

	.. admonition:: Example

	   .. code-block:: VHDL

	      alias v is <<variable .tb.counter : natural>>;
	      --         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^  <- the external variable name
	"""

	_OBJECT_KEYWORD: ClassVar[tuple[ReservedWord, ...]] = (ReservedWord.Variable, )  #: The reserved word ``variable``.

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this external variable name, its pathname and its subtype indication with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitExternalVariableName(self)
		self._VisitParts(visitor)
		visitor.DepartExternalVariableName(self)
