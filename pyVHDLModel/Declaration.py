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

"""
from __future__               import annotations

from enum                     import unique, Enum
from typing                   import TYPE_CHECKING, ClassVar, Generator, Iterable, Optional as Nullable, Self, Union

from pyTooling.Common         import getFullyQualifiedName
from pyTooling.Decorators     import export, readonly
from pyTooling.MetaClasses    import abstractclass
from pyTooling.Warning        import WarningCollector

from pyVHDLModel.Base         import ExpressionUnion, ModelEntity, NamedEntityMixin, DocumentedEntityMixin, CopyMixin, \
                                     ReservedWord as _ReservedWord
from pyVHDLModel.Expression   import Literal
from pyVHDLModel.Warning      import UnresolvedNameWarning, UnresolvedTypeMarkWarning
from pyVHDLModel.Name         import Name, AttributeKind, AttributeName, PredefinedAttribute, SelectedName, SimpleName
from pyVHDLModel.Symbol       import PossibleReference, Symbol, SubtypeSymbol

if TYPE_CHECKING:
	from pyVHDLModel.DesignUnit    import DesignUnit
	from pyVHDLModel.Instantiation import PackageInstantiation
	from pyVHDLModel.Subprogram    import SubprogramSignature
	from pyVHDLModel.Regions       import DeclarativeRegionMixin
	from pyVHDLModel.Visitor       import Visitor


__all__ = ["EntityNameListUnion"]


@export
@unique
class EntityClass(Enum):
	"""An ``EntityClass`` is an enumeration. It represents a VHDL language entity class (``entity``, ``label``, ...)."""

	_reservedWord: Nullable[_ReservedWord]  #: The reserved word of the entity class, or ``None`` for ``Others``.

	def __new__(cls, value: int, reservedWord: Nullable[_ReservedWord]) -> Self:
		"""
		Create a member from its value and its reserved word.

		:param value:        The member's value.
		:param reservedWord: The reserved word of the entity class, or ``None`` for ``Others``.
		:returns:            The member.
		"""
		member =               object.__new__(cls)
		member._value_ =       value
		member._reservedWord = reservedWord

		return member

	Entity =        0,  _ReservedWord.Entity         #: Entity
	Architecture =  1,  _ReservedWord.Architecture   #: Architecture
	Configuration = 2,  _ReservedWord.Configuration  #: Configuration
	Procedure =     3,  _ReservedWord.Procedure      #: Procedure
	Function =      4,  _ReservedWord.Function       #: Function
	Package =       5,  _ReservedWord.Package        #: Package
	Type =          6,  _ReservedWord.Type           #: Type
	Subtype =       7,  _ReservedWord.Subtype        #: Subtype
	Constant =      8,  _ReservedWord.Constant       #: Constant
	Signal =        9,  _ReservedWord.Signal         #: Signal
	Variable =      10, _ReservedWord.Variable       #: Variable
	Component =     11, _ReservedWord.Component      #: Component
	Label =         12, _ReservedWord.Label          #: Label
	Literal =       13, _ReservedWord.Literal        #: Literal
	Units =         14, _ReservedWord.Units          #: Units
	Group =         15, _ReservedWord.Group          #: Group
	File =          16, _ReservedWord.File           #: File
	Property =      17, _ReservedWord.Property       #: Property
	Sequence =      18, _ReservedWord.Sequence       #: Sequence
	View =          19, _ReservedWord.View           #: View
	Others =        20, None                         #: Others

	@readonly
	def ReservedWord(self) -> Nullable[_ReservedWord]:
		"""
		Read-only property to access the reserved word of the entity class (:attr:`_reservedWord`).

		:returns: The reserved word, or ``None`` for ``EntityClass.Others``.
		"""
		return self._reservedWord


@export
class Attribute(ModelEntity, NamedEntityMixin, DocumentedEntityMixin, CopyMixin):
	"""
	Represents an attribute declaration.

	.. admonition:: Example

	   .. code-block:: VHDL

	      attribute TotalBits : natural;
	"""

	_subtype: Symbol  #: Reference to the attribute's subtype.

	def __init__(
		self,
		identifier: str,
		subtype: Symbol,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes an attribute declaration.

		:param identifier:    The identifier of a model entity.
		:param subtype:       Reference to the attribute's subtype.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(parent)
		NamedEntityMixin.__init__(self, identifier)
		DocumentedEntityMixin.__init__(self, documentation)
		CopyMixin.__init__(self)

		self._subtype = subtype
		subtype.Parent = self

	def Copy(self) -> Self:
		"""
		Create a copy of this attribute declaration.

		The copy has no parent. Its subtype is a copy of this attribute's subtype.

		:returns: The new attribute declaration.
		"""
		return self._ModelClass()(self._identifier, self._subtype.Copy(), self._documentation)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this attribute declaration and its subtype with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitAttribute(self)
		self._subtype.Visit(visitor)
		visitor.VisitTerminator(self)
		visitor.DepartAttribute(self)

	@readonly
	def Subtype(self) -> None:
		"""
		Read-only property to access the subtype (:attr:`_subtype`).

		:returns: The subtype.
		"""
		return self._subtype

	def IterateTypeMarks(
		self,
		region: DeclarativeRegionMixin
	) -> Generator[tuple[DeclarativeRegionMixin, ModelEntity, SubtypeSymbol], None, None]:
		"""
		Iterate the type marks of this attribute declaration: the type mark of its values.

		:param region: The declarative region declaring this attribute.
		:returns:      A generator to iterate the type marks, each as a 3-tuple of the region and the place to look it up,
		               and the type mark itself: the attribute's type mark.
		"""
		if isinstance(self._subtype, SubtypeSymbol):
			yield region, self, self._subtype

	def __str__(self) -> str:
		"""
		Formats the attribute declaration.

		**Format:** ``attribute myAttribute: bit``

		:returns: Formatted attribute declaration.
		"""
		return f"attribute {self._identifier}: {self._subtype}"


@export
@abstractclass
class EntityNameListMarker(ModelEntity):
	"""
	Represents the base-class of the entity name lists ``all`` and ``others``, which stand for the whole list of entity
	designators (IEEE Std 1076-2008, 7.2: ``entity_name_list ::= entity_designator { , entity_designator } | others |
	all``).

	.. seealso::

	   * :class:`All entity name list <pyVHDLModel.Declaration.AllEntityNameList>`
	   * :class:`Others entity name list <pyVHDLModel.Declaration.OthersEntityNameList>`
	"""

	_RESERVED_WORD: ClassVar[_ReservedWord]  #: The reserved word of this entity name list.

	def __str__(self) -> str:
		"""
		Formats the entity name list as its reserved word.

		**Format:** ``all`` or ``others``

		:returns: Formatted entity name list.
		"""
		return str(self._RESERVED_WORD)

	def Copy(self) -> Self:
		"""
		Create a copy of this entity name list.

		The copy has no parent.

		:returns: The new entity name list.
		"""
		return self._ModelClass()()


@export
class AllEntityNameList(EntityNameListMarker):
	"""
	Represents an entity name list naming ``all`` named entities of an entity class.

	.. admonition:: Example

	   .. code-block:: VHDL

	      attribute keep of all : signal is true;
	      --                ^^^                    <- the entity name list
	"""

	_RESERVED_WORD: ClassVar[_ReservedWord] = _ReservedWord.All  #: The reserved word of this entity name list.

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this ``all`` entity name list with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitAllEntityNameList(self)
		visitor.DepartAllEntityNameList(self)


@export
class OthersEntityNameList(EntityNameListMarker):
	"""
	Represents an entity name list naming the named entities of an entity class not named by a previous specification.

	.. admonition:: Example

	   .. code-block:: VHDL

	      attribute keep of others : signal is false;
	      --                ^^^^^^                    <- the entity name list
	"""

	_RESERVED_WORD: ClassVar[_ReservedWord] = _ReservedWord.Others  #: The reserved word of this entity name list.

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this ``others`` entity name list with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitOthersEntityNameList(self)
		visitor.DepartOthersEntityNameList(self)


EntityNameListUnion = Union[list[Name], EntityNameListMarker]
"""
Entity name list of an attribute specification: a list of names, or the reserved word ``all`` or ``others`` (IEEE Std
1076-2008, 7.2).
"""


@export
class AttributeSpecification(ModelEntity, DocumentedEntityMixin, CopyMixin):
	"""
	Represents an attribute specification.

	.. admonition:: Example

	   .. code-block:: VHDL

	      attribute TotalBits of BusType : subtype is 32;
	"""

	_identifiers: EntityNameListUnion  #: List of names, or the marker for ``all`` or ``others``.
	_attribute: Name                   #: Reference to the specified attribute.
	_entityClass: EntityClass          #: The entity class the named items belong to.
	_expression: ExpressionUnion       #: The value assigned to the attribute.

	def __init__(
		self,
		identifiers: Iterable[Name] | EntityNameListMarker,
		attribute: Name,
		entityClass: EntityClass,
		expression: ExpressionUnion,
		documentation: Nullable[str] = None,
		parent: Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes an attribute specification.

		:param identifiers:   The names the attribute is specified for, or the marker for ``all`` or ``others``.
		:param attribute:     Reference to the specified attribute.
		:param entityClass:   The entity class the named items belong to.
		:param expression:    The value assigned to the attribute.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError:   If parameter 'identifiers' is ``None``.
		:raises TypeError:    If parameter 'identifiers' is not iterable and not an :class:`EntityNameListMarker`
		                      (:class:`AllEntityNameList`, :class:`OthersEntityNameList`).
		:raises TypeError:    If an element of parameter 'identifiers' is not of type :class:`~pyVHDLModel.Name.Name`.
		"""
		super().__init__(parent)
		DocumentedEntityMixin.__init__(self, documentation)
		CopyMixin.__init__(self)

		if identifiers is None:
			raise ValueError("Parameter 'identifiers' is None.")
		elif isinstance(identifiers, EntityNameListMarker):
			self._identifiers =  identifiers
			identifiers.Parent = self
		elif not isinstance(identifiers, Iterable):
			ex = TypeError("Parameter 'identifiers' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(identifiers)}'.")
			ex.add_note("Use 'AllEntityNameList' or 'OthersEntityNameList' for 'all' or 'others'.")
			raise ex
		else:
			self._identifiers = identifierList = []  # TODO: convert to dict
			for identifier in identifiers:
				if not isinstance(identifier, Name):
					ex = TypeError("Element of parameter 'identifiers' is not of type 'Name'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(identifier)}'.")
					raise ex

				identifierList.append(identifier)
				identifier.Parent = self

		self._attribute = attribute
		attribute.Parent = self

		self._entityClass = entityClass

		self._expression = expression
		expression.Parent = self

	def Copy(self) -> Self:
		"""
		Create a copy of this attribute specification.

		The copy has no parent. Its names (or its ``all`` or ``others`` entity name list), its attribute name and its
		expression are copies of this specification's names, attribute name and expression.

		:returns: The new attribute specification.
		"""
		if isinstance(self._identifiers, list):
			identifiers = [name.Copy() for name in self._identifiers]
		else:
			identifiers = self._identifiers.Copy()

		return self._ModelClass()(
			identifiers,
			self._attribute.Copy(),
			self._entityClass,
			self._expression.Copy(),
			self._documentation
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this attribute specification, its attribute, its entity specification and its expression with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitAttributeSpecification(self)
		self._attribute.Visit(visitor)
		visitor.VisitEntitySpecification(self)
		if isinstance(self._identifiers, list):
			for index, name in enumerate(self._identifiers):
				if index > 0:
					visitor.VisitNameListSeparator(self)

				name.Visit(visitor)
		else:
			self._identifiers.Visit(visitor)

		visitor.DepartEntitySpecification(self)
		visitor.VisitIs(self)
		self._expression.Visit(visitor)
		visitor.VisitTerminator(self)
		visitor.DepartAttributeSpecification(self)

	@readonly
	def Identifiers(self) -> EntityNameListUnion:
		"""
		Read-only property to access the entity name list (:attr:`_identifiers`).

		:returns: List of names, or the marker for ``all`` or ``others``.
		"""
		return self._identifiers

	@readonly
	def Attribute(self) -> Name:
		"""
		Read-only property to access the attribute (:attr:`_attribute`).

		:returns: The attribute.
		"""
		return self._attribute

	@readonly
	def EntityClass(self) -> EntityClass:
		"""
		Read-only property to access the entity class (:attr:`_entityClass`).

		:returns: The entity class.
		"""
		return self._entityClass

	@readonly
	def Expression(self) -> ExpressionUnion:
		"""
		Read-only property to access the expression (:attr:`_expression`).

		:returns: The expression.
		"""
		return self._expression

	def __str__(self) -> str:
		"""
		Formats the attribute specification.

		**Format:** ``attribute TotalBits of BusType : subtype is 32``, ``attribute keep of all : signal is true``

		:returns: Formatted attribute specification.
		"""
		if isinstance(self._identifiers, list):
			names = ", ".join(str(name) for name in self._identifiers)
		else:
			names = str(self._identifiers)

		return f"attribute {self._attribute!s} of {names} : {self._entityClass.ReservedWord!s} is {self._expression!s}"


# TODO: move somewhere else
@export
class Alias(ModelEntity, NamedEntityMixin, DocumentedEntityMixin, CopyMixin):
	"""
	Represents an alias declaration.

	:attr:`Name` is a :class:`~pyVHDLModel.Symbol.Symbol` - like every other cross-reference in this
	model - rather than a bare :class:`~pyVHDLModel.Name.Name`, so it participates in the usual
	resolve-later mechanism (:attr:`~pyVHDLModel.Symbol.Symbol.Reference` /
	:attr:`~pyVHDLModel.Symbol.Symbol.IsResolved`). Unlike ``PackageReferenceSymbol`` and similar,
	there is no single fixed :class:`~pyVHDLModel.Symbol.PossibleReference` value that always fits: an
	alias without a subtype indication can refer to almost anything nameable (an object, a type, a
	subprogram, a literal, ...), while an alias *with* a subtype indication can - per the LRM - only
	ever refer to an object (a constant, variable, signal, or file); the ``possibleReferences`` passed
	to the ``Symbol`` should reflect whichever case applies.

	.. admonition:: Example

	   .. code-block:: VHDL

	      alias a : bit_vector(3 downto 0) is s(3 downto 0);
	      --        ^^^^^^^^^^^^^^^^^^^^^^    ^^^^^^^^^^^^^
	      --        optional Subtype          Name

	      alias b is s;
	      --         ^
	      --         Name

	      alias to_slv is to_stdlogicvector [bit_vector return std_logic_vector];
	      --              ^^^^^^^^^^^^^^^^^ ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
	      --              Name              optional Signature

	An alias of a subprogram selects one of its overloads by a signature (IEEE Std 1076-2008, 6.6.3); the analysis
	resolves the name to the overload with the same parameter and result type profile.
	"""

	_IMPLICIT_OPERATIONS: ClassVar[frozenset[str]] = frozenset((
		"to_string", "to_bstring", "to_binary_string", "to_ostring", "to_octal_string", "to_hstring", "to_hex_string",
		"minimum", "maximum", "deallocate", "file_open", "file_close", "read", "write", "endfile", "flush", "file_rewind",
		"file_seek", "file_truncate", "file_state", "file_mode", "file_position", "file_size", "file_canseek"
	))  #: Normalized identifiers of implicitly declared operations (IEEE Std 1076-2008, 5), indexed after the type marks.

	_name:      Symbol                         #: Reference to the name being aliased.
	_subtype:   Nullable[SubtypeSymbol]        #: Reference to the alias' subtype, or ``None`` if none was given.
	_signature: Nullable[SubprogramSignature]  #: The signature of the aliased subprogram, or ``None`` if none was given.

	def __init__(
		self,
		identifier:    str,
		name:          Symbol,
		subtype:       Nullable[SubtypeSymbol] =       None,
		documentation: Nullable[str] =                 None,
		parent:        Nullable[ModelEntity] =         None,
		*,
		signature:     Nullable[SubprogramSignature] = None
	) -> None:
		"""
		Initializes an alias declaration.

		:param identifier:    The identifier of a model entity.
		:param name:          Reference to the name being aliased.
		:param subtype:       Optional, reference to the alias' subtype. Default: ``None``, no subtype indication.
		:param documentation: Optional, the documentation comment associated with this declaration.
		                      Default: ``None``, no documentation.
		:param parent:        Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param signature:     Optional, the signature selecting an overload of the aliased subprogram. Default: ``None``,
		                      no signature. |br|
		                      The signature becomes a child of the alias, its type marks children of the signature.
		:raises TypeError:    If parameter 'signature' is not of type :class:`~pyVHDLModel.Subprogram.SubprogramSignature`.
		:raises ValueError:   If parameter 'signature' is given together with a subtype indication.
		"""
		super().__init__(parent)
		NamedEntityMixin.__init__(self, identifier)
		DocumentedEntityMixin.__init__(self, documentation)
		CopyMixin.__init__(self)

		from pyVHDLModel.Subprogram import SubprogramSignature

		if signature is not None:
			if not isinstance(signature, SubprogramSignature):
				ex = TypeError("Parameter 'signature' is not of type 'SubprogramSignature'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(signature)}'.")
				raise ex
			elif subtype is not None:
				ex = ValueError("Parameter 'signature' is given together with a subtype indication.")
				ex.add_note("An alias with a subtype indication is an object alias, which has no signature.")
				raise ex

		self._name = name
		name.Parent = self

		self._subtype = subtype
		if subtype is not None:
			subtype.Parent = self

		self._signature = signature
		if signature is not None:
			signature.Parent = self
			for typeMark in signature._parameterTypes:
				typeMark.Parent = signature

			if signature._returnType is not None:
				signature._returnType.Parent = signature

	def Copy(self) -> Self:
		"""
		Create a copy of this alias declaration.

		The copy has no parent. Its name, subtype indication and signature are copies of this alias' name, subtype
		indication and signature.

		:returns: The new alias declaration.
		"""
		from pyVHDLModel.Subprogram import SubprogramSignature

		if (signature := self._signature) is not None:
			returnType = None if signature._returnType is None else signature._returnType.Copy()
			signature =  SubprogramSignature([typeMark.Copy() for typeMark in signature._parameterTypes], returnType)

		return self._ModelClass()(
			self._identifier,
			self._name.Copy(),
			None if self._subtype is None else self._subtype.Copy(),
			self._documentation,
			signature=signature
		)

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this alias declaration, its subtype (if any), its name and its signature (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitAlias(self)
		if self._subtype is not None:
			self._subtype.Visit(visitor)

		visitor.VisitIs(self)
		self._name.Visit(visitor)
		if self._signature is not None:
			self._signature.Visit(visitor)

		visitor.VisitTerminator(self)
		visitor.DepartAlias(self)

	@readonly
	def Name(self) -> Symbol:
		"""
		Read-only property to access the name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def Subtype(self) -> Nullable[SubtypeSymbol]:
		"""
		Read-only property to access the subtype (:attr:`_subtype`).

		:returns: The subtype, or ``None`` if not set.
		"""
		return self._subtype

	@readonly
	def EffectiveSubtype(self) -> Nullable[SubtypeSymbol]:
		"""
		Read-only property to access the subtype of this alias: its subtype indication (:attr:`_subtype`).

		.. seealso::

		   :attr:`Obj.EffectiveSubtype <pyVHDLModel.Object.Obj.EffectiveSubtype>`
		      |rarr| The subtype of an object, also if it isn't given by a subtype indication.

		:returns: The subtype, or ``None`` if not set.
		"""
		return self._subtype

	@readonly
	def Signature(self) -> Nullable[SubprogramSignature]:
		"""
		Read-only property to access the signature selecting an overload of the aliased subprogram (:attr:`_signature`).

		:returns: The signature, or ``None`` if not set.
		"""
		return self._signature

	@readonly
	def IsOverloadable(self) -> bool:
		"""
		Check if this alias is overloadable: it has no subtype indication, and its name may denote a subprogram or an
		enumeration literal.

		An alias with a signature is overloadable, e.g. ``alias To_SLV is To_StdLogicVector [std_ulogic_vector return
		std_logic_vector];``. Otherwise, the resolved name (:attr:`~pyVHDLModel.Symbol.Symbol.Reference`) decides, else the
		name's possible references.

		:returns: ``True``, if this alias is overloadable.
		"""
		if self._subtype is not None:
			return False
		elif self._signature is not None:
			return True
		elif (reference := self._name._reference) is not None:
			return reference.IsOverloadable

		overloadables = PossibleReference.SubProgram | PossibleReference.EnumLiteral
		return (self._name._possibleReferences & overloadables) != PossibleReference.Unknown

	def IterateTypeMarks(
		self,
		region: DeclarativeRegionMixin
	) -> Generator[tuple[DeclarativeRegionMixin, ModelEntity, SubtypeSymbol], None, None]:
		"""
		Iterate the type marks of this alias: the type mark of its subtype indication, or the type marks of its signature.

		:param region: The declarative region declaring this alias.
		:returns:      A generator to iterate the type marks, each as a 3-tuple of the region and the place to look it up,
		               and the type mark itself: the one of the alias' subtype indication, if given, or those of the
		               signature, if given.
		"""
		if self._subtype is not None:
			yield region, self, self._subtype
		elif self._signature is not None:
			for typeMark in self._signature._parameterTypes:
				yield region, self, typeMark

			if self._signature._returnType is not None:
				yield region, self, self._signature._returnType

	def ResolveReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Resolve the type marks of this alias, then its name, if it has neither a subtype indication nor a signature.

		The name is resolved, if it's a simple name or an expanded name ``lib.pkg.item``
		(:attr:`~pyVHDLModel.Name.Name.IsExpandedName`) and denotes a declaration, which isn't overloadable, e.g. a type or
		an object (:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.LookupName`); the alias isn't overloadable then
		(:attr:`IsOverloadable`). The name of an implicitly declared operation (:attr:`_IMPLICIT_OPERATIONS`, an operator
		symbol) isn't looked up, as the analysis indexes these after the type marks are resolved
		(:meth:`~pyVHDLModel.Design.IndexImplicitOperations`). The name of an alias with a signature is resolved after them
		(:meth:`ResolveSignature`). A name selecting an element of an object, e.g. ``port.record.element``, isn't resolved.

		The name of an alias of the converse of a mode view ``V'converse`` (VHDL-2019, IEEE Std 1076-2019, 16.2.8) is
		resolved to a new converse of the mode view its prefix denotes, aliases followed (:meth:`ModeViewMixin.Converse
		<pyVHDLModel.Interface.ModeViewMixin.Converse>`): one level below a mode view declaration, or one level below a
		converse, e.g. two levels for the converse of an alias of ``V'converse``, which equals ``V``, and for
		``V'converse'converse``. The attribute names' kind becomes :attr:`~pyVHDLModel.Name.AttributeKind.ModeView`.

		:param designUnit:                     The design unit containing this declaration.
		:param region:                         The declarative region declaring this declaration.
		:raises UnhandledCriticalWarningError: If a type mark can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the name can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If the prefix of ``'converse`` isn't a simple or a selected name, or doesn't
		                                       denote a mode view or an alias of one, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		"""
		from pyVHDLModel.Interface import ModeViewMixin

		super().ResolveReferences(designUnit, region)

		if self._subtype is None and self._signature is None:
			name = self._name._name
			if isinstance(name, AttributeName) and name._predefinedAttribute is PredefinedAttribute.Converse:
				self._name._reference = None
				name.ResetKinds()
				converseNames = [name]
				while (
					isinstance(prefix := converseNames[-1]._prefix, AttributeName)
					and prefix._predefinedAttribute is PredefinedAttribute.Converse
				):
					converseNames.append(prefix)

				if not isinstance(prefix, (SimpleName, SelectedName)):
					WarningCollector.Raise(UnresolvedNameWarning(
						f"Prefix '{prefix!s}' of name '{name!s}' of alias '{self._identifier}' isn't a simple name or a "
						"selected name.",
						symbol=self._name,
						place=self,
						namespaces=(region._namespace, )
					))
					return
				elif len(aliased := region.LookupName(self, self._name, prefix, UnresolvedNameWarning)) == 0:
					return

				modeView = aliased[0]
				while isinstance(modeView, Alias) and modeView._name._reference is not None:
					modeView = modeView._name._reference

				if not isinstance(modeView, ModeViewMixin):
					WarningCollector.Raise(UnresolvedNameWarning(
						f"Prefix '{prefix!s}' of name '{name!s}' of alias '{self._identifier}' doesn't denote a mode view "
						f"(found: {modeView.__class__.__name__}).",
						symbol=self._name,
						place=self,
						namespaces=(region._namespace, )
					))
					return

				for converseName in converseNames:
					converseName._kind = AttributeKind.ModeView
					modeView =           modeView.Converse()

				self._name._reference = modeView
				return

			isImplicit = name._normalizedIdentifier in self._IMPLICIT_OPERATIONS or name.IsOperatorSymbol
			if (isinstance(name, SimpleName) or name.IsExpandedName) and not isImplicit:
				self._name._reference = None
				if name.IsExpandedName and self._SelectsElement(name, designUnit, region):
					return

				aliased =               region.LookupName(self, self._name, name, UnresolvedNameWarning)
				if len(aliased) > 0 and not aliased[0].IsOverloadable:
					self._name._reference = aliased[0]

	def _SelectsElement(self, name: SelectedName, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> bool:
		"""
		Check if a name ``a.b.c`` selects an element of an object and isn't an expanded name ``lib.pkg.item``.

		:param name:       The aliased name.
		:param designUnit: The design unit containing this alias.
		:param region:     The declarative region declaring this alias.
		:returns:          ``True``, if its first identifier isn't the name of a visible library, but denotes a visible
		                   declaration or an enclosing region.
		"""
		normalizedIdentifier = name._prefix._prefix._normalizedIdentifier
		if designUnit.IsLibraryVisible(normalizedIdentifier):
			return False

		namespace = region._namespace
		if len(namespace.Lookup(normalizedIdentifier, self)._declarations) > 0:
			return True

		while namespace is not None:
			if namespace._name is not None and namespace._name.lower() == normalizedIdentifier:
				return True

			namespace = namespace._parentNamespace

		return False

	def ResolveSignature(self, region: DeclarativeRegionMixin) -> None:
		"""
		Resolve the name of this alias to the subprogram of the same parameter and result type profile as its signature.

		The analysis resolves it after the type marks are resolved and the implicit operations are indexed
		(:meth:`~pyVHDLModel.Design.ResolveAliasSignatures`): the overloads' type profiles are known then
		(:meth:`~pyVHDLModel.Subprogram.SubprogramSignature.HasSameTypeProfile`), and an implicit operation can be aliased,
		e.g. ``alias to_bstring is to_string [std_ulogic_vector return string];``. A name, which isn't a simple name or an
		expanded name ``lib.pkg.item``, isn't resolved. An alias without a signature changes nothing.

		:param region:                         The declarative region declaring this alias.
		:raises UnhandledCriticalWarningError: If the name can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If no subprogram of the name has the signature's type profile, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedNameWarning`.
		"""
		from pyVHDLModel.Subprogram import Subprogram

		name = self._name._name
		if self._signature is None or not (isinstance(name, SimpleName) or name.IsExpandedName):
			return

		self._name._reference = None
		aliased =               region.LookupName(self, self._name, name, UnresolvedNameWarning)
		for declaration in aliased:
			if isinstance(declaration, Subprogram) and declaration.Signature.HasSameTypeProfile(self._signature):
				self._name._reference = declaration
				return

		if len(aliased) > 0:
			WarningCollector.Raise(UnresolvedNameWarning(
				f"No subprogram '{name!s}' of signature {self._signature!s} for alias '{self._identifier}'.",
				symbol=self._name,
				place=self,
				namespaces=(region._namespace, )
			))

	def ResetReferences(self, designUnit: DesignUnit, region: DeclarativeRegionMixin) -> None:
		"""
		Reset the reference and the attribute kinds of this alias' name, if it has no subtype indication, and the
		references of its type marks.

		:param designUnit: The design unit containing this declaration.
		:param region:     The declarative region declaring this declaration.
		"""
		if self._subtype is None:
			self._name._reference = None
			self._name._name.ResetKinds()

		super().ResetReferences(designUnit, region)

	def MapReferences(self, original: Alias, instance: PackageInstantiation) -> None:
		"""
		Set the references of this copy's type marks and name to what those of its original denote in a package
		instantiation.

		The name of an alias of a copied subprogram references the copied subprogram.

		:param original: The alias this alias is a copy of.
		:param instance: The package instantiation owning the copy.
		"""
		super().MapReferences(original, instance)

		if (reference := original._name._reference) is None:
			self._name._reference = None
		else:
			self._name._reference = instance.MapToInstance(reference)

	def DenoteBy(
		self,
		name:   Name,
		region: DeclarativeRegionMixin,
		place:  ModelEntity,
		symbol: Symbol
	) -> Nullable[ModelEntity]:
		"""
		Determine the model entity a name denoting this alias denotes, as a part of a type mark.

		The type mark is an attribute name like ``al'subtype``. An alias with a subtype indication denotes itself, an object
		alias; otherwise, the declaration its name references says what it denotes (e.g. an object or a type).

		:param name:                           The name denoting this declaration, a part of the type mark.
		:param region:                         The declarative region containing the type mark.
		:param place:                          The declaration containing the type mark.
		:param symbol:                         The type mark.
		:returns:                              The denoted model entity, or ``None`` if it can't be resolved (reported as a
		                                       warning).
		:raises UnhandledCriticalWarningError: If the alias' name isn't resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		:raises UnhandledCriticalWarningError: If the declaration the alias' name references can't be denoted, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Warning.UnresolvedTypeMarkWarning`.
		"""
		if self._subtype is not None:
			return self
		elif (reference := self._name._reference) is None:
			WarningCollector.Raise(UnresolvedTypeMarkWarning(
				f"Name of prefix '{name!s}' of type mark '{symbol._name!s}' isn't resolved.",
				symbol=symbol,
				place=place,
				namespaces=(region._namespace, )
			))
			return None

		return reference.DenoteBy(name, region, place, symbol)

	def __str__(self) -> str:
		"""
		Formats the alias declaration.

		**Format:** ``alias myAlias : bit is target``, without the subtype when none was given, or with a signature:
		``alias to_slv is to_stdlogicvector [bit_vector return std_logic_vector]``

		:returns: Formatted alias declaration.
		"""
		subtype =   f" : {self._subtype}" if self._subtype is not None else ""
		signature = f" {self._signature}" if self._signature is not None else ""
		return f"alias {self._identifier}{subtype} is {self._name}{signature}"
