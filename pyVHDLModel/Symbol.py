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

Symbols are entity specific wrappers for names that reference VHDL language entities.
"""
from __future__               import annotations

from enum                     import Flag
from typing                   import TYPE_CHECKING, Any, Optional as Nullable, Iterable, Mapping, Self, Union

from pyTooling.Common         import getFullyQualifiedName, getTypeName
from pyTooling.Decorators     import export, notimplemented, readonly
from pyTooling.MetaClasses    import ExtendedType, abstractclass
from pyTooling.Warning        import WarningCollector

from pyVHDLModel.Base         import ModelEntity, Range
from pyVHDLModel.Name         import Name, AllName
if TYPE_CHECKING:
	from pyVHDLModel.Expression import AggregateElement
	from pyVHDLModel.Regions    import DeclarativeRegionMixin
	from pyVHDLModel.Subprogram import Function
	from pyVHDLModel.Type       import BaseType, RecordType
	from pyVHDLModel.Visitor    import Visitor


__all__ = ["SignalTargetSymbols", "VariableTargetSymbols", "InterfaceSubprogramDefaultSymbols"]


@export
class PossibleReference(Flag):
	"""
	Is an enumeration, representing possible targets for a reference in a :class:`~pyVHDLModel.Symbol.Symbol`.
	"""

	Unknown =         0
	Library =         1           #: Library
	Entity =          2           #: Entity
	Architecture =    4           #: Architecture
	Component =       8           #: Component
	Package =         16          #: Package
	Configuration =   32          #: Configuration
	Context =         64          #: Context
	Type =            128         #: Type
	Subtype =         256         #: Subtype
	ScalarType =      512         #: ScalarType
	ArrayType =       1024        #: ArrayType
	RecordType =      2048        #: RecordType
	RecordElement =   4096        #: RecordElement
	AccessType =      8192        #: AccessType
	ProtectedType =   16384       #: ProtectedType
	FileType =        32768       #: FileType
#	Alias =           auto()   # TODO: Is this needed?
	Attribute =       65536       #: Attribute
	TypeAttribute =   131072      #: TypeAttribute
	ValueAttribute =  262144      #: ValueAttribute
	SignalAttribute = 524288      #: SignalAttribute
	RangeAttribute =  1048576     #: RangeAttribute
	ViewAttribute =   2097152     #: ViewAttribute
	Constant =        4194304     #: Constant
	Variable =        8388608     #: Variable
	Signal =          16777216    #: Signal
	File =            33554432    #: File
#	Object =          auto()   # TODO: Is this needed?
	EnumLiteral =     67108864    #: EnumLiteral
	Procedure =       134217728   #: Procedure
	Function =        268435456   #: Function
	Label =           536870912   #: Label
	View =            1073741824  #: View

	AnyType = ScalarType | ArrayType | RecordType | ProtectedType | AccessType | FileType | Subtype  #: Any possible type incl. subtypes.
	Object = Constant | Variable | Signal  # | File                                                     #: Any object
	SubProgram = Procedure | Function                                                                #: Any subprogram
	PackageMember = AnyType | Object | SubProgram | Component                                        #: Any member of a package
	SimpleNameInExpression = Constant | Variable | Signal | ScalarType | EnumLiteral | Function      #: Any possible item in an expression.


@export
class Symbol(ModelEntity):
	"""
	Base-class for all symbol classes.

	A symbol is a model entity: its parent is the model entity using it, e.g. a statement, an expression or a
	declaration. A symbol is the parent of its name.
	"""

	_name:               Name               #: The name to reference the language entity.
	_possibleReferences: PossibleReference  #: An enumeration to filter possible references.
	_reference:          Nullable[Any]      #: The resolved language entity, otherwise ``None``.

	def __init__(
		self,
		name:               Name,
		possibleReferences: PossibleReference,
		*,
		parent:             Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes a symbol.

		:param name:               The name to reference the language entity.
		:param possibleReferences: An enumeration to filter possible references.
		:param parent:             Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(parent)

		self._name =               name
		self._possibleReferences = possibleReferences
		self._reference =          None

		if name is not None:
			name.Parent = self

	@readonly
	def Name(self) -> Name:
		"""
		Read-only property to access the name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def PossibleReferences(self) -> PossibleReference:
		"""
		Read-only property to access the kinds of language entities the name may reference (:attr:`_possibleReferences`).

		:returns: The possible references.
		"""
		return self._possibleReferences

	@readonly
	def Reference(self) -> Nullable[Any]:
		"""
		Read-only property to access the reference (:attr:`_reference`).

		:returns: The reference, or ``None`` if not set.
		"""
		return self._reference

	@readonly
	def IsResolved(self) -> bool:
		"""
		Check if the symbol is resolved, i.e. :attr:`_reference` is set.

		:returns: ``True``, if the symbol is resolved.
		"""
		return self._reference is not None

	def __bool__(self) -> bool:
		"""
		Reports whether this symbol has been resolved.

		:returns: ``True`` if the symbol references a model entity.
		"""
		return self._reference is not None

	def Copy(self) -> Self:
		"""
		Create a copy of this symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy(), self._possibleReferences)
		copy._reference = self._reference
		return copy

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this symbol and its name with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitSymbol(self)
		self._name.Visit(visitor)
		visitor.DepartSymbol(self)

	def __repr__(self) -> str:
		"""
		Formats a representation of the symbol.

		**Format:** ``SignalSymbol: 'clk' -> <signal>``, or ``... -> ?`` while unresolved

		:returns: String representation of the symbol.
		"""
		if self._reference is not None:
			return f"{getTypeName(self)}: '{self._name!s}' -> {self._reference!s}"

		return f"{getTypeName(self)}: '{self._name!s}' -> unresolved"

	def __str__(self) -> str:
		"""
		Formats the symbol.

		**Format:** the name, plus ``?`` while unresolved: ``s``, ``s?``

		:returns: Formatted symbol.
		"""
		if self._reference is not None:
			return str(self._name)

		return f"{self._name!s}?"


@export
class LibraryReferenceSymbol(Symbol):
	"""
	Represents a reference (name) to a library.

	The internal name will be a :class:`~pyVHDLModel.Name.SimpleName`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      library ieee;
	      --      ^^^^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to a library.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Library, parent=parent)

	@property
	def Library(self) -> Nullable[Library]:
		"""
		Property to access the library (:attr:`_reference`).

		:returns: The library, or ``None`` if not set.
		"""
		return self._reference

	@Library.setter
	def Library(self, value: Library) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this library reference symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new library reference symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class PackageReferenceSymbol(Symbol):
	"""
	Represents a reference (name) to a package.

	The internal name will be a :class:`~pyVHDLModel.Name.SelectedName`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      use ieee.numeric_std;
	      --  ^^^^^^^^^^^^^^^^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to a package.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Package, parent=parent)

	@property
	def Package(self) -> Nullable[Package]:
		"""
		Property to access the package (:attr:`_reference`).

		:returns: The package, or ``None`` if not set.
		"""
		return self._reference

	@Package.setter
	def Package(self, value: Package) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this package reference symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new package reference symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class ModeViewSymbol(Symbol):
	"""
	Represents a reference to a mode view (VHDL-2019).

	The referenced mode view is available as :data:`Reference` once resolved. A reference may also
	select the converse view: :data:`IsConverse`.

	.. admonition:: Example

	   Referencing a mode view:

	   .. code-block:: VHDL

	      port (p : view MasterView);
	      --             ^^^^^^^^^^     <- Name

	   Referencing its converse:

	   .. code-block:: VHDL

	      port (p : view MasterView'converse);
	      --             ^^^^^^^^^^^^^^^^^^^     <- Name
	"""

	_isConverse: Nullable[bool]  #: ``True``, if the name denotes the converse view, or ``None`` if not resolved.

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference to a mode view (VHDL-2019).

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.View, parent=parent)

		self._isConverse = None

	@property
	def ModeView(self) -> Nullable[ModeViewDeclaration]:
		"""
		Property to access the mode view (:attr:`_reference`).

		The analysis resolves the name to the mode view declaration (:meth:`DeclarativeRegionMixin.ResolveModeView
		<pyVHDLModel.Regions.DeclarativeRegionMixin.ResolveModeView>`): an alias of a mode view is replaced by the mode
		view it denotes, an attribute name ``V'converse`` by the mode view ``V``. Whether the name denotes the converse of
		the mode view is :data:`IsConverse`.

		:returns: The mode view, or ``None`` if not set.
		"""
		return self._reference

	@ModeView.setter
	def ModeView(self, value: ModeViewDeclaration) -> None:
		self._reference = value

	@readonly
	def IsConverse(self) -> Nullable[bool]:
		"""
		Check if the name denotes the converse of the mode view (:attr:`_isConverse`) (IEEE Std 1076-2019, 16.2.8).

		The analysis sets it, when it resolves the name (:data:`ModeView`): each attribute ``'converse`` on the way from
		the name to the mode view declaration, in the name itself or in the name of an alias, inverts it. The converse of a
		mode view assigns to each element the converse mode (:attr:`Mode.Converse <pyVHDLModel.Base.Mode.Converse>`).

		:returns: ``True``, if the name denotes the converse of the mode view, ``False``, if it denotes the mode view
		          itself, or ``None`` if not resolved.
		"""
		return self._isConverse

	def Copy(self) -> Self:
		"""
		Create a copy of this mode view symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same, so is :data:`IsConverse`.

		:returns: The new mode view symbol.
		"""
		copy =             self._ModelClass()(self._name.Copy())
		copy._reference =  self._reference
		copy._isConverse = self._isConverse
		return copy


@export
class SubprogramReferenceSymbol(Symbol):
	"""
	Represents a reference to a subprogram.

	The referenced subprogram is available as :data:`Reference` once resolved.

	.. admonition:: Example

	   .. code-block:: VHDL

	      function f is new gen_fun generic map (N => 1);
	      --                ^^^^^^^                         <- Name
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference to a subprogram.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.SubProgram, parent=parent)

	@property
	def Subprogram(self) -> Nullable[Subprogram]:
		"""
		Property to access the subprogram (:attr:`_reference`).

		:returns: The subprogram, or ``None`` if not set.
		"""
		return self._reference

	@Subprogram.setter
	def Subprogram(self, value: Subprogram) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this subprogram reference symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new subprogram reference symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class SubprogramBoxSymbol(Symbol):
	"""
	Represents the box (``<>``) of an interface subprogram default.

	The box has no name (:attr:`~pyVHDLModel.Symbol.Symbol.Name` is ``None``). It denotes the subprogram, which is
	directly visible at the place of a generic association list and has the designator of the generic subprogram and a
	conforming profile (IEEE Std 1076-2008, 6.5.6.2).

	.. admonition:: Example

	   .. code-block:: VHDL

	      generic (function compare(a, b : integer) return boolean is <>);
	      --                                                          ^^     <- the subprogram box symbol
	"""

	def __init__(self, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a box of an interface subprogram default.

		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(None, PossibleReference.SubProgram, parent=parent)

	def Copy(self) -> Self:
		"""
		Create a copy of this subprogram box symbol.

		The copy has no parent. The reference, if resolved, is the same.

		:returns: The new subprogram box symbol.
		"""
		copy =            self._ModelClass()()
		copy._reference = self._reference
		return copy

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this subprogram box symbol with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitSubprogramBoxSymbol(self)
		visitor.DepartSubprogramBoxSymbol(self)

	def __repr__(self) -> str:
		"""
		Formats a representation of the subprogram box symbol.

		**Format:** ``SubprogramBoxSymbol: <>``

		:returns: String representation of the subprogram box symbol.
		"""
		return f"{getTypeName(self)}: <>"

	def __str__(self) -> str:
		"""
		Formats the subprogram box symbol.

		**Format:** ``<>``

		:returns: Formatted subprogram box symbol.
		"""
		return "<>"


@export
class ConfigurationSymbol(Symbol):
	"""
	Represents a reference to a configuration.

	The referenced configuration is available as :data:`Reference` once resolved.

	.. admonition:: Example

	   .. code-block:: VHDL

	      for U1 : comp use configuration work.cfg;
	      --                              ^^^^^^^^    <- Name
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference to a configuration.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Configuration, parent=parent)

	@property
	def Configuration(self) -> Nullable[Configuration]:
		"""
		Property to access the configuration (:attr:`_reference`).

		:returns: The configuration, or ``None`` if not set.
		"""
		return self._reference

	@Configuration.setter
	def Configuration(self, value: Configuration) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this configuration symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new configuration symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class VariableSymbol(Symbol):
	"""
	Represents a reference (name) to a variable.

	The target of a variable assignment is such a reference.

	.. admonition:: Example

	   .. code-block:: VHDL

	      v := '1';
	      --^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a variable symbol.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Variable, parent=parent)

	@property
	def Variable(self) -> Nullable[Variable]:
		"""
		Property to access the variable (:attr:`_reference`).

		:returns: The variable, or ``None`` if not set.
		"""
		return self._reference

	@Variable.setter
	def Variable(self, value: Variable) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this variable symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new variable symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class SignalSymbol(Symbol):
	"""
	Represents a reference (name) to a signal.

	The target of a signal assignment is such a reference.

	.. admonition:: Example

	   .. code-block:: VHDL

	      s <= '1';
	      --^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a signal symbol.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Signal, parent=parent)

	@property
	def Signal(self) -> Nullable[Signal]:
		"""
		Property to access the signal (:attr:`_reference`).

		:returns: The signal, or ``None`` if not set.
		"""
		return self._reference

	@Signal.setter
	def Signal(self, value: Signal) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this signal symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new signal symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class AggregateSymbol(Symbol):
	"""
	Represents a group of targets written as an aggregate on the left-hand side of an assignment.

	VHDL's grammar calls it an aggregate (``target ::= name | aggregate``), but it decomposes the assigned value into its
	targets: each element association names a target, e.g. a variable or a signal, never a constant. The group has no
	name of its own (:attr:`~pyVHDLModel.Symbol.Symbol.Name` is ``None``). Its element associations are available as
	:data:`Elements`, aggregate elements (:class:`~pyVHDLModel.Expression.AggregateElement`) whose expression is the
	target; the group is their parent. An element association is positional or has a choice: an index, a discrete range
	or a record element name, never ``others`` (IEEE Std 1076-2008, 10.5.2.1, 10.6.2.1).

	.. admonition:: Example

	   .. code-block:: VHDL

	      assign: (carry, sum) := add(a, b);
	      --      ^^^^^^^^^^^^    <- the aggregate symbol
	      --       ^^^^^  ^^^     <- Targets

	      split: (re => x, im => y) := z;
	      --      ^^^^^^^  ^^^^^^^    <- Elements
	"""
	_elements: list[AggregateElement]  #: List of the element associations, in source order.

	def __init__(self, elements: Iterable[AggregateElement], *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a group of targets.

		:param elements:    The element associations, in source order; the expression of each is a target.
		:param parent:      Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError: If parameter 'elements' is None.
		:raises TypeError:  If parameter 'elements' is not iterable.
		:raises TypeError:  If an element in parameter 'elements' is not an
		                    :class:`~pyVHDLModel.Expression.AggregateElement`.
		:raises ValueError: If an element in parameter 'elements' is an ``others`` element association. |br|
		                    An aggregate target has no others choice (IEEE Std 1076-2008, 10.5.2.1, 10.6.2.1).
		:raises TypeError:  If the target of an element in parameter 'elements' is not a :class:`Symbol`.
		:raises ValueError: If parameter 'elements' is empty.
		:raises ValueError: If parameter 'elements' has a single positional element (it would read as parentheses). |br|
		                    A single target in parentheses is no aggregate; use the target's symbol.
		"""
		super().__init__(None, PossibleReference.Unknown, parent=parent)

		from pyVHDLModel.Expression import AggregateElement, SimpleAggregateElement, OthersAggregateElement

		if elements is None:
			raise ValueError("Parameter 'elements' is None.")
		elif not isinstance(elements, Iterable):
			ex = TypeError("Parameter 'elements' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(elements)}'.")
			raise ex

		self._elements =     elementList = []
		possibleReferences = PossibleReference.Unknown
		for element in elements:
			if not isinstance(element, AggregateElement):
				ex = TypeError("Element in parameter 'elements' is not of type 'AggregateElement'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
				raise ex
			elif isinstance(element, OthersAggregateElement):
				ex = ValueError("Element in parameter 'elements' is an others element association.")
				ex.add_note("An aggregate target has no others choice (IEEE Std 1076-2008, 10.5.2.1, 10.6.2.1).")
				raise ex
			elif not isinstance(element._expression, Symbol):
				ex = TypeError("Target of an element in parameter 'elements' is not of type 'Symbol'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(element._expression)}'.")
				raise ex

			elementList.append(element)
			possibleReferences |= element._expression._possibleReferences

		if len(elementList) == 0:
			raise ValueError("Parameter 'elements' is empty.")
		elif len(elementList) == 1 and isinstance(elementList[0], SimpleAggregateElement):
			ex = ValueError("Parameter 'elements' has a single positional element.")
			ex.add_note("A single target in parentheses is no aggregate; use the target's symbol.")
			raise ex

		self._possibleReferences = possibleReferences
		for element in elementList:
			element.Parent = self

	@readonly
	def Elements(self) -> list[AggregateElement]:
		"""
		Read-only property to access the element associations (:attr:`_elements`).

		:returns: List of the element associations, in source order.
		"""
		return self._elements

	@readonly
	def Targets(self) -> tuple[Symbol, ...]:
		"""
		Read-only property to return the targets, the expressions of the element associations (:attr:`_elements`).

		:returns: Tuple of the targets, in source order.
		"""
		return tuple(element._expression for element in self._elements)

	@readonly
	def IsResolved(self) -> bool:
		"""
		Check if every target of the group is resolved.

		:returns: ``True``, if every target is resolved.
		"""
		return all(element._expression.IsResolved for element in self._elements)

	def __bool__(self) -> bool:
		"""
		Check if every target of the group is resolved.

		:returns: ``True``, if every target is resolved.
		"""
		return self.IsResolved

	def Copy(self) -> Self:
		"""
		Create a copy of this group of targets.

		The copy has no parent. Its element associations are copies of this group's element associations.

		:returns: The new group of targets.
		"""
		return self._ModelClass()([element.Copy() for element in self._elements])

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this group of targets and its element associations with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitAggregateSymbol(self)
		for index, element in enumerate(self._elements):
			if index > 0:
				visitor.VisitElementSeparator(self)

			element.Visit(visitor)

		visitor.DepartAggregateSymbol(self)

	def __repr__(self) -> str:
		"""
		Formats a representation of the group of targets.

		**Format:** ``AggregateSymbol: (VariableSymbol: 'carry' -> unresolved, ...)``

		:returns: String representation of the group of targets.
		"""
		return f"{getTypeName(self)}: ({', '.join(repr(element._expression) for element in self._elements)})"

	def __str__(self) -> str:
		"""
		Formats the group of targets.

		**Format:** ``(carry?, sum?)`` or ``(re => x?, im => y?)``

		:returns: Formatted group of targets.
		"""
		return f"({', '.join(str(element) for element in self._elements)})"


@export
class ContextReferenceSymbol(Symbol):
	"""
	Represents a reference (name) to a context.

	The internal name will be a :class:`~pyVHDLModel.Name.SelectedName`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      context ieee.ieee_std_context;
	      --      ^^^^^^^^^^^^^^^^^^^^^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to a context.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Context, parent=parent)

	@property
	def Context(self) -> Context:
		"""
		Property to access the context (:attr:`_reference`).

		:returns: The context.
		"""
		return self._reference

	@Context.setter
	def Context(self, value: Context) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this context reference symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new context reference symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class PackageMemberReferenceSymbol(Symbol):
	"""
	Represents a reference (name) to a package member.

	The internal name will be a :class:`~pyVHDLModel.Name.SelectedName`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      use ieee.numeric_std.unsigned;
	      --  ^^^^^^^^^^^^^^^^^^^^^^^^^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to a package member.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.PackageMember, parent=parent)

	@property
	def Member(self) -> Nullable[Package]:  # TODO: typehint
		"""
		Property to access the member (:attr:`_reference`).

		:returns: The member, or ``None`` if not set.
		"""
		return self._reference

	@Member.setter
	def Member(self, value: Package) -> None:  # TODO: typehint
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this package member reference symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new package member reference symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class AllPackageMembersReferenceSymbol(Symbol):
	"""
	Represents a reference (name) to all package members.

	The internal name will be a :class:`~pyVHDLModel.Name.AllName`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      use ieee.numeric_std.all;
	      --  ^^^^^^^^^^^^^^^^^^^^
	"""

	def __init__(self, name: AllName, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to all package members.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.PackageMember, parent=parent)

	@property
	def Members(self) -> Package:  # TODO: typehint
		"""
		Property to access the members (:attr:`_reference`).

		:returns: The members.
		"""
		return self._reference

	@Members.setter
	def Members(self, value: Package) -> None:  # TODO: typehint
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this all package members reference symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new all package members reference symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class EntityInstantiationSymbol(Symbol):
	"""
	Represents a reference (name) to an entity in a direct entity instantiation.

	The internal name will be a :class:`~pyVHDLModel.Name.SimpleName` or :class:`~pyVHDLModel.Name.SelectedName`.

	.. admonition:: Example

	    .. code-block:: VHDL

	       inst : entity work.Counter;
	       --            ^^^^^^^^^^^^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to an entity in a direct entity instantiation.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Entity, parent=parent)

	@property
	def Entity(self) -> Entity:
		"""
		Property to access the entity (:attr:`_reference`).

		:returns: The entity.
		"""
		return self._reference

	@Entity.setter
	def Entity(self, value: Entity) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this entity instantiation symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new entity instantiation symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class ComponentInstantiationSymbol(Symbol):
	"""
	Represents a reference (name) to an entity in a component instantiation.

	The internal name will be a :class:`~pyVHDLModel.Name.SimpleName` or :class:`~pyVHDLModel.Name.SelectedName`.

	.. admonition:: Example

	    .. code-block:: VHDL

	       inst : component Counter;
	       --               ^^^^^^^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to an entity in a component instantiation.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Component, parent=parent)

	@property
	def Component(self) -> Component:
		"""
		Property to access the component (:attr:`_reference`).

		:returns: The component.
		"""
		return self._reference

	@Component.setter
	def Component(self, value: Component) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this component instantiation symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new component instantiation symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class ConfigurationInstantiationSymbol(Symbol):
	"""
	Represents a reference (name) to an entity in a configuration instantiation.

	The internal name will be a :class:`~pyVHDLModel.Name.SimpleName` or :class:`~pyVHDLModel.Name.SelectedName`.

	.. admonition:: Example

	    .. code-block:: VHDL

	       inst : configuration Counter;
	       --                   ^^^^^^^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to an entity in a configuration instantiation.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Configuration, parent=parent)

	@property
	def Configuration(self) -> Configuration:
		"""
		Property to access the configuration (:attr:`_reference`).

		:returns: The configuration.
		"""
		return self._reference

	@Configuration.setter
	def Configuration(self, value: Configuration) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this configuration instantiation symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new configuration instantiation symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class EntitySymbol(Symbol):
	"""
	Represents a reference (name) to an entity in an architecture declaration.

	The internal name will be a :class:`~pyVHDLModel.Name.SimpleName` or :class:`~pyVHDLModel.Name.SelectedName`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      architecture rtl of Counter is
	      --                  ^^^^^^^
	      begin
	      end architecture;
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to an entity in an architecture declaration.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Entity, parent=parent)

	@property
	def Entity(self) -> Entity:
		"""
		Property to access the entity (:attr:`_reference`).

		:returns: The entity.
		"""
		return self._reference

	@Entity.setter
	def Entity(self, value: Entity) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this entity symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new entity symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class ArchitectureSymbol(Symbol):
	"""An entity reference in an entity instantiation with architecture name."""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes an architecture symbol.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Architecture, parent=parent)

	@property
	def Architecture(self) -> Architecture:
		"""
		Property to access the architecture (:attr:`_reference`).

		:returns: The architecture.
		"""
		return self._reference

	@Architecture.setter
	def Architecture(self, value: Architecture) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this architecture symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new architecture symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class PackageSymbol(Symbol):
	"""
	Represents a reference (name) to a package in a package body declaration.

	The internal name will be a :class:`~pyVHDLModel.Name.SimpleName` or :class:`~pyVHDLModel.Name.SelectedName`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      package body Utilities is
	      --           ^^^^^^^^^
	      end package body;
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (name) to a package in a package body declaration.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Package, parent=parent)

	@property
	def Package(self) -> Package:
		"""
		Property to access the package (:attr:`_reference`).

		:returns: The package.
		"""
		return self._reference

	@Package.setter
	def Package(self, value: Package) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this package symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new package symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class LoopSymbol(Symbol):
	"""
	Represents a reference (label) to a loop statement in a next or exit statement.

	The internal name will be a :class:`~pyVHDLModel.Name.SimpleName`.

	.. admonition:: Example

	   .. code-block:: VHDL

	        next outer when k = 1;
	      --     ^^^^^
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference (label) to a loop statement in a next or exit statement.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Label, parent=parent)

	@property
	def Loop(self) -> Nullable[LoopStatement]:
		"""
		Property to access the loop statement (:attr:`_reference`).

		:returns: The loop statement, or ``None`` if not set.
		"""
		return self._reference

	@Loop.setter
	def Loop(self, value: LoopStatement) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this loop symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new loop symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class RecordElementSymbol(Symbol):
	"""
	Represents a reference to a record element.

	The referenced language entity is available as :data:`Reference` once resolved.

	.. admonition:: Example

	   .. code-block:: VHDL

	      r := (a => '1', b => '0');
	      --    ^                      <- Name
	"""
	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference to a record element.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.RecordElement, parent=parent)

	def Copy(self) -> Self:
		"""
		Create a copy of this record element symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new record element symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class RangeAttributeSymbol(Symbol):
	"""
	A symbol referencing a range attribute.

	``vector'range`` is such a reference.
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initialize a range attribute symbol.

		:param name:   The attribute name referencing the range.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.RangeAttribute, parent=parent)

	def Copy(self) -> Self:
		"""
		Create a copy of this range attribute symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new range attribute symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class ResolutionIndicationMixin(
	metaclass=ExtendedType,
	mixin=True,
	expects=("_parent", "Copy", "ResolveFunctions", "ResetFunctions")
):
	"""
	A mixin-class for a resolution indication of a subtype indication (IEEE Std 1076-2008, 6.3).

	A resolution indication is a resolution function name (:class:`~pyVHDLModel.Symbol.ResolutionFunctionSymbol`) or an
	element resolution in parentheses: an array element resolution (:class:`~pyVHDLModel.Symbol.ArrayElementResolution`)
	or a record resolution (:class:`~pyVHDLModel.Symbol.RecordResolution`). A subtype symbol carries it as
	:data:`SubtypeSymbol.Resolution <pyVHDLModel.Symbol.SubtypeSymbol.Resolution>`.

	Each kind of resolution indication implements the analysis' hooks ``ResolveFunctions(region, place, typeMark,
	resolvedType)`` and ``ResetFunctions()``, e.g. :meth:`ResolutionFunctionSymbol.ResolveFunctions
	<pyVHDLModel.Symbol.ResolutionFunctionSymbol.ResolveFunctions>`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      subtype std_logic is resolved std_ulogic;
	      --                   ^^^^^^^^                    <- resolution function name
	      subtype unsigned  is (resolved) unresolved_unsigned;
	      --                   ^^^^^^^^^^                  <- array element resolution
	      subtype pair      is (a resolved, b (resolved)) pair_t;
	      --                   ^^^^^^^^^^^^^^^^^^^^^^^^^^   <- record resolution
	"""


@export
class ResolutionFunctionSymbol(Symbol, ResolutionIndicationMixin):
	"""
	Represents a resolution indication by the name of a resolution function.

	The referenced function is available as :data:`Function` once resolved: a function with a single parameter, a
	one-dimensional unconstrained array of the resolved type, returning the resolved type (IEEE Std 1076-2008, 4.6).

	.. admonition:: Example

	   .. code-block:: VHDL

	      subtype std_logic is resolved std_ulogic;
	      --                   ^^^^^^^^                <- Name
	"""

	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a resolution indication by the name of a resolution function.

		:param name:   The name of the resolution function.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.Function, parent=parent)

	@property
	def Function(self) -> Nullable[Function]:
		"""
		Property to access the resolution function (:attr:`_reference`).

		:returns: The resolution function, or ``None`` if not set.
		"""
		return self._reference

	@Function.setter
	def Function(self, value: Function) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this resolution function symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new resolution function symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy

	def ResolveFunctions(
		self,
		region:       DeclarativeRegionMixin,
		place:        ModelEntity,
		typeMark:     SubtypeSymbol,
		resolvedType: BaseType
	) -> None:
		"""
		Resolve the name to the function resolving a type.

		The name is looked up at its place (:meth:`~pyVHDLModel.Regions.DeclarativeRegionMixin.LookupName`). The first
		visible function resolving the type (:meth:`~pyVHDLModel.Subprogram.Function.IsResolutionFunctionOf`) becomes the
		reference; an alias denotes the subprogram its name references.

		:param region:                         The declarative region containing the subtype indication.
		:param place:                          The declaration containing the subtype indication.
		:param typeMark:                       The subtype indication containing this resolution indication.
		:param resolvedType:                   The type to resolve: the base type of the subtype indication or of one of
		                                       its elements.
		:raises UnhandledCriticalWarningError: If the name isn't visible, is ambiguous, or has a prefix, which isn't a
		                                       visible package or an enclosing region, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If no visible function of the name resolves the type, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		"""
		from pyVHDLModel.Declaration import Alias
		from pyVHDLModel.Exception   import UnresolvedNameWarning
		from pyVHDLModel.Subprogram  import Function

		self._reference = None
		declarations =    region.LookupName(place, self, self._name, UnresolvedNameWarning)
		for declaration in declarations:
			if isinstance(declaration, Alias):
				declaration = declaration._name._reference

			if isinstance(declaration, Function) and declaration.IsResolutionFunctionOf(resolvedType):
				self._reference = declaration
				return

		if len(declarations) > 0:
			WarningCollector.Raise(UnresolvedNameWarning(
				f"No function '{self._name!s}' resolves type '{resolvedType._identifier}'.",
				symbol=self,
				place=place,
				namespaces=(region._namespace, )
			))

	def ResetFunctions(self) -> None:
		"""
		Reset the reference :meth:`ResolveFunctions` derived.
		"""
		self._reference = None


@export
class ArrayElementResolution(ModelEntity, ResolutionIndicationMixin):
	"""
	Represents an array element resolution: the resolution indication of an array's elements, in parentheses.

	The resolution indication of the elements is available as :data:`Resolution` (IEEE Std 1076-2008, 6.3:
	``array_element_resolution ::= resolution_indication``). Nested, it resolves the elements of a multi-level array.

	.. admonition:: Example

	   .. code-block:: VHDL

	      subtype std_logic_vector is (resolved) std_ulogic_vector;
	      --                          ^^^^^^^^^^                       <- array element resolution
	      --                           ^^^^^^^^                        <- Resolution
	"""

	_resolution: ResolutionIndicationMixin  #: The resolution indication of the array's elements.

	def __init__(self, resolution: ResolutionIndicationMixin, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes an array element resolution.

		:param resolution:  The resolution indication of the array's elements.
		:param parent:      Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError: If parameter 'resolution' is None.
		:raises TypeError:  If parameter 'resolution' is not of type :class:`ResolutionIndicationMixin`.
		"""
		super().__init__(parent)

		if resolution is None:
			raise ValueError("Parameter 'resolution' is None.")
		elif not isinstance(resolution, ResolutionIndicationMixin):
			ex = TypeError("Parameter 'resolution' is not of type 'ResolutionIndicationMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(resolution)}'.")
			raise ex

		self._resolution =  resolution
		resolution.Parent = self

	@readonly
	def Resolution(self) -> ResolutionIndicationMixin:
		"""
		Read-only property to access the resolution indication of the array's elements (:attr:`_resolution`).

		:returns: The resolution indication of the elements.
		"""
		return self._resolution

	def Copy(self) -> Self:
		"""
		Create a copy of this array element resolution.

		The copy has no parent. The resolution indication of the elements is copied.

		:returns: The new array element resolution.
		"""
		return self._ModelClass()(self._resolution.Copy())

	def ResolveFunctions(
		self,
		region:       DeclarativeRegionMixin,
		place:        ModelEntity,
		typeMark:     SubtypeSymbol,
		resolvedType: BaseType
	) -> None:
		"""
		Resolve the resolution functions of the array's elements: the resolution indication of the elements resolves the
		base type of the array type's element subtype.

		An element subtype, whose type mark isn't resolved, was reported when resolving the type marks
		(:meth:`~pyVHDLModel.Design.ResolveTypeMarks`); the resolution functions stay unresolved then.

		:param region:                         The declarative region containing the subtype indication.
		:param place:                          The declaration containing the subtype indication.
		:param typeMark:                       The subtype indication containing this resolution indication.
		:param resolvedType:                   The type to resolve: an array type.
		:raises UnhandledCriticalWarningError: If the type isn't an array type, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If a resolution function of the elements can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		"""
		from pyVHDLModel.Exception import UnresolvedNameWarning
		from pyVHDLModel.Type      import ArrayType

		if not isinstance(resolvedType, ArrayType):
			WarningCollector.Raise(UnresolvedNameWarning(
				f"Array element resolution {self!s} of type '{resolvedType._identifier}', which isn't an array type.",
				symbol=typeMark,
				place=place,
				namespaces=(region._namespace, )
			))
			return
		elif (elementType := resolvedType._elementType._reference) is None or (baseType := elementType.BaseType) is None:
			return

		self._resolution.ResolveFunctions(region, place, typeMark, baseType)

	def ResetFunctions(self) -> None:
		"""
		Reset the references :meth:`ResolveFunctions` derived: those of the resolution indication of the elements.
		"""
		self._resolution.ResetFunctions()

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this array element resolution and the resolution indication of the elements with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitArrayElementResolution(self)
		self._resolution.Visit(visitor)
		visitor.DepartArrayElementResolution(self)

	def __str__(self) -> str:
		"""
		Formats the array element resolution.

		**Format:** ``(resolved?)``

		:returns: Formatted array element resolution.
		"""
		return f"({self._resolution!s})"


@export
class RecordResolution(ModelEntity, ResolutionIndicationMixin):
	"""
	Represents a record resolution: the resolution indications of record elements, in parentheses.

	The record element resolutions are available as :data:`Elements` (IEEE Std 1076-2008, 6.3: ``record_resolution ::=
	record_element_resolution {, record_element_resolution}``).

	.. admonition:: Example

	   .. code-block:: VHDL

	      subtype pair is (a resolved, b (resolved)) pair_t;
	      --              ^^^^^^^^^^^^^^^^^^^^^^^^^^           <- record resolution
	      --               ^^^^^^^^^^  ^^^^^^^^^^^^            <- Elements

	.. seealso::

	   * :class:`Record element resolution <pyVHDLModel.Symbol.RecordElementResolution>`
	"""

	_elements: list[RecordElementResolution]  #: List of the record element resolutions, in source order.

	def __init__(self, elements: Iterable[RecordElementResolution], *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a record resolution.

		:param elements:    The record element resolutions, in source order.
		:param parent:      Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError: If parameter 'elements' is None.
		:raises TypeError:  If parameter 'elements' is not iterable.
		:raises TypeError:  If an element of parameter 'elements' is not of type :class:`RecordElementResolution`.
		:raises ValueError: If parameter 'elements' is empty.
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
			if not isinstance(element, RecordElementResolution):
				ex = TypeError("Element of parameter 'elements' is not of type 'RecordElementResolution'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
				raise ex

			elementList.append(element)
			element.Parent = self

		if len(elementList) == 0:
			raise ValueError("Parameter 'elements' is empty.")

	@readonly
	def Elements(self) -> list[RecordElementResolution]:
		"""
		Read-only property to access the record element resolutions (:attr:`_elements`).

		:returns: List of the record element resolutions, in source order.
		"""
		return self._elements

	def Copy(self) -> Self:
		"""
		Create a copy of this record resolution.

		The copy has no parent. Its record element resolutions are copies of this record resolution's ones.

		:returns: The new record resolution.
		"""
		return self._ModelClass()([element.Copy() for element in self._elements])

	def ResolveFunctions(
		self,
		region:       DeclarativeRegionMixin,
		place:        ModelEntity,
		typeMark:     SubtypeSymbol,
		resolvedType: BaseType
	) -> None:
		"""
		Resolve the resolution functions of the record elements (:meth:`RecordElementResolution.ResolveFunctions`).

		:param region:                         The declarative region containing the subtype indication.
		:param place:                          The declaration containing the subtype indication.
		:param typeMark:                       The subtype indication containing this resolution indication.
		:param resolvedType:                   The type to resolve: a record type.
		:raises UnhandledCriticalWarningError: If the type isn't a record type, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If a record element or a resolution function of a record element can't be
		                                       resolved, and no :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		"""
		from pyVHDLModel.Exception import UnresolvedNameWarning
		from pyVHDLModel.Type      import RecordType

		if not isinstance(resolvedType, RecordType):
			WarningCollector.Raise(UnresolvedNameWarning(
				f"Record resolution {self!s} of type '{resolvedType._identifier}', which isn't a record type.",
				symbol=typeMark,
				place=place,
				namespaces=(region._namespace, )
			))
			return

		for element in self._elements:
			element.ResolveFunctions(region, place, typeMark, resolvedType)

	def ResetFunctions(self) -> None:
		"""
		Reset the references :meth:`ResolveFunctions` derived: those of the record element resolutions.
		"""
		for element in self._elements:
			element.ResetFunctions()

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this record resolution and its record element resolutions with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitRecordResolution(self)
		for index, element in enumerate(self._elements):
			if index > 0:
				visitor.VisitElementSeparator(self)

			element.Visit(visitor)

		visitor.DepartRecordResolution(self)

	def __str__(self) -> str:
		"""
		Formats the record resolution.

		**Format:** ``(a resolved?, b (resolved?))``

		:returns: Formatted record resolution.
		"""
		return f"({', '.join(str(element) for element in self._elements)})"


@export
class RecordElementResolution(ModelEntity):
	"""
	Represents the resolution indication of a record element in a record resolution.

	The record element is available as :data:`Element`, its resolution indication as :data:`Resolution` (IEEE Std
	1076-2008, 6.3: ``record_element_resolution ::= record_element_simple_name resolution_indication``).

	.. admonition:: Example

	   .. code-block:: VHDL

	      subtype pair is (a resolved, b (resolved)) pair_t;
	      --                           ^                       <- Element
	      --                             ^^^^^^^^^^            <- Resolution

	.. seealso::

	   * :class:`Record resolution <pyVHDLModel.Symbol.RecordResolution>`
	"""

	_element:    RecordElementSymbol        #: The record element.
	_resolution: ResolutionIndicationMixin  #: The resolution indication of the record element.

	def __init__(
		self,
		element:    RecordElementSymbol,
		resolution: ResolutionIndicationMixin,
		*,
		parent:     Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes the resolution indication of a record element.

		:param element:     The record element.
		:param resolution:  The resolution indication of the record element.
		:param parent:      Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises ValueError: If parameter 'element' is None.
		:raises TypeError:  If parameter 'element' is not of type :class:`RecordElementSymbol`.
		:raises ValueError: If parameter 'resolution' is None.
		:raises TypeError:  If parameter 'resolution' is not of type :class:`ResolutionIndicationMixin`.
		"""
		super().__init__(parent)

		if element is None:
			raise ValueError("Parameter 'element' is None.")
		elif not isinstance(element, RecordElementSymbol):
			ex = TypeError("Parameter 'element' is not of type 'RecordElementSymbol'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(element)}'.")
			raise ex

		if resolution is None:
			raise ValueError("Parameter 'resolution' is None.")
		elif not isinstance(resolution, ResolutionIndicationMixin):
			ex = TypeError("Parameter 'resolution' is not of type 'ResolutionIndicationMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(resolution)}'.")
			raise ex

		self._element =     element
		self._resolution =  resolution
		element.Parent =    self
		resolution.Parent = self

	@readonly
	def Element(self) -> RecordElementSymbol:
		"""
		Read-only property to access the record element (:attr:`_element`).

		:returns: The record element.
		"""
		return self._element

	@readonly
	def Resolution(self) -> ResolutionIndicationMixin:
		"""
		Read-only property to access the resolution indication of the record element (:attr:`_resolution`).

		:returns: The resolution indication of the record element.
		"""
		return self._resolution

	def Copy(self) -> Self:
		"""
		Create a copy of this record element resolution.

		The copy has no parent. The record element and its resolution indication are copied.

		:returns: The new record element resolution.
		"""
		return self._ModelClass()(self._element.Copy(), self._resolution.Copy())

	def ResolveFunctions(
		self,
		region:     DeclarativeRegionMixin,
		place:      ModelEntity,
		typeMark:   SubtypeSymbol,
		recordType: RecordType
	) -> None:
		"""
		Resolve the record element in a record type, then the resolution functions of its resolution indication: it
		resolves the base type of the record element's subtype.

		The record element symbol references the record element declaration
		(:data:`RecordType.ElementsByIdentifier <pyVHDLModel.Type.RecordType.ElementsByIdentifier>`). A record element,
		whose type mark isn't resolved, was reported when resolving the type marks
		(:meth:`~pyVHDLModel.Design.ResolveTypeMarks`); the resolution functions stay unresolved then.

		:param region:                         The declarative region containing the subtype indication.
		:param place:                          The declaration containing the subtype indication.
		:param typeMark:                       The subtype indication containing this resolution indication.
		:param recordType:                     The record type declaring the record element.
		:raises UnhandledCriticalWarningError: If the record type has no element of the name, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		:raises UnhandledCriticalWarningError: If a resolution function of the record element can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		"""
		from pyVHDLModel.Exception import UnresolvedNameWarning

		name =                     self._element._name
		self._element._reference = None
		if (recordElement := recordType._elementsByIdentifier.get(name._normalizedIdentifier)) is None:
			WarningCollector.Raise(UnresolvedNameWarning(
				f"Record element '{name!s}' not found in record type '{recordType._identifier}'.",
				symbol=self._element,
				place=place,
				namespaces=(region._namespace, )
			))
			return

		self._element._reference = recordElement
		if (elementType := recordElement._subtype._reference) is None or (baseType := elementType.BaseType) is None:
			return

		self._resolution.ResolveFunctions(region, place, typeMark, baseType)

	def ResetFunctions(self) -> None:
		"""
		Reset the references :meth:`ResolveFunctions` derived: the record element's and those of its resolution
		indication.
		"""
		self._element._reference = None
		self._resolution.ResetFunctions()

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this record element resolution, its record element and its resolution indication with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitRecordElementResolution(self)
		self._element.Visit(visitor)
		visitor.VisitResolutionIndication(self)
		self._resolution.Visit(visitor)
		visitor.DepartResolutionIndication(self)
		visitor.DepartRecordElementResolution(self)

	def __str__(self) -> str:
		"""
		Formats the record element resolution.

		**Format:** ``b (resolved?)``

		:returns: Formatted record element resolution.
		"""
		return f"{self._element._name!s} {self._resolution!s}"


@export
class SubtypeSymbol(Symbol):
	"""
	Represents the base-class of all references to a type or subtype.

	The referenced language entity is available as :data:`Reference` once resolved.

	A subtype indication may start with a resolution indication (:data:`Resolution`, IEEE Std 1076-2008, 6.3:
	``subtype_indication ::= [resolution_indication] type_mark [constraint]``).

	.. admonition:: Example

	   .. code-block:: VHDL

	      signal s : resolved std_ulogic;
	      --         ^^^^^^^^               <- Resolution
	      --                  ^^^^^^^^^^    <- Name

	.. seealso::

	   * :class:`Simple subtype symbol <pyVHDLModel.Symbol.SimpleSubtypeSymbol>`
	   * :class:`Constrained scalar subtype symbol <pyVHDLModel.Symbol.ConstrainedScalarSubtypeSymbol>`
	   * :class:`Constrained composite subtype symbol <pyVHDLModel.Symbol.ConstrainedCompositeSubtypeSymbol>`
	   * :class:`Resolution indication <pyVHDLModel.Symbol.ResolutionIndicationMixin>`
	"""
	_resolution: Nullable[ResolutionIndicationMixin]  #: The resolution indication, or ``None`` if there is none.

	def __init__(
		self,
		name:       Name,
		*,
		parent:     Nullable[ModelEntity] =               None,
		resolution: Nullable[ResolutionIndicationMixin] = None
	) -> None:
		"""
		Initializes a subtype symbol.

		:param name:       The name to reference the language entity.
		:param parent:     Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param resolution: Optional, the resolution indication. Default: ``None``, no resolution indication.
		:raises TypeError: If parameter 'resolution' is not of type :class:`ResolutionIndicationMixin`.
		"""
		super().__init__(name, PossibleReference.Type | PossibleReference.Subtype, parent=parent)

		if resolution is not None and not isinstance(resolution, ResolutionIndicationMixin):
			ex = TypeError("Parameter 'resolution' is not of type 'ResolutionIndicationMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(resolution)}'.")
			raise ex

		self._resolution = resolution
		if resolution is not None:
			resolution.Parent = self

	@readonly
	def Resolution(self) -> Nullable[ResolutionIndicationMixin]:
		"""
		Read-only property to access the resolution indication (:attr:`_resolution`).

		:returns: The resolution indication, or ``None`` if not set.
		"""
		return self._resolution

	def ResolveResolutionFunctions(self, region: DeclarativeRegionMixin, place: ModelEntity) -> None:
		"""
		Resolve the resolution function names of the resolution indication (:attr:`_resolution`), after the type mark is
		resolved.

		The resolution indication resolves the base type of the referenced type or subtype, e.g.
		:meth:`ResolutionFunctionSymbol.ResolveFunctions`. A subtype indication without resolution indication changes
		nothing. A type mark, which isn't resolved, was reported when resolving the type marks
		(:meth:`~pyVHDLModel.Design.ResolveTypeMarks`); the resolution function names stay unresolved then.

		:param region:                         The declarative region containing the subtype indication.
		:param place:                          The declaration containing the subtype indication.
		:raises UnhandledCriticalWarningError: If a resolution function name or a record element can't be resolved, and no
		                                       :class:`~pyTooling.Warning.WarningCollector` collects the
		                                       :exc:`~pyVHDLModel.Exception.UnresolvedNameWarning`.
		"""
		if self._resolution is None or (reference := self._reference) is None or (baseType := reference.BaseType) is None:
			return

		self._resolution.ResolveFunctions(region, place, self, baseType)

	def ResetResolutionFunctions(self) -> None:
		"""
		Reset the references :meth:`ResolveResolutionFunctions` derived: those of the resolution indication, if any.
		"""
		if self._resolution is not None:
			self._resolution.ResetFunctions()

	@readonly
	def TypeMark(self) -> str:
		"""
		Read-only property to return the type mark's name, as written: its identifiers joined by dots.

		A simple name gives its identifier (``natural``), a selected name the identifiers of its prefixes too
		(``ieee.numeric_std.unsigned``). The model doesn't resolve type marks yet, so this isn't the fully qualified name of
		the denoted type.

		:returns: The type mark's name.
		"""
		name = self._name
		identifiers = [name._identifier]
		while name._prefix is not None:
			name = name._prefix
			identifiers.append(name._identifier)

		return ".".join(reversed(identifiers))

	@property
	def Subtype(self) -> Subtype:
		"""
		Property to access the subtype (:attr:`_reference`).

		:returns: The subtype.
		"""
		return self._reference

	@Subtype.setter
	def Subtype(self, value: Subtype) -> None:
		self._reference = value

	def Copy(self) -> Self:
		"""
		Create a copy of this subtype symbol.

		The copy has no parent. The name and the resolution indication are copied; the reference, if resolved, is the same.

		:returns: The new subtype symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy(), resolution=self._CopyResolution())
		copy._reference = self._reference
		return copy

	def _CopyResolution(self) -> Nullable[ResolutionIndicationMixin]:
		"""
		Create a copy of the resolution indication for a copy of this subtype symbol.

		:returns: The copy of the resolution indication, or ``None`` if there is none.
		"""
		if self._resolution is None:
			return None

		return self._resolution.Copy()

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this subtype symbol, its resolution indication (if any) and its name with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitSymbol(self)
		self._VisitResolution(visitor)
		self._name.Visit(visitor)
		visitor.DepartSymbol(self)

	def _VisitResolution(self, visitor: Visitor) -> None:
		"""
		Walk the resolution indication of this subtype symbol with a visitor, if it has one.

		:param visitor: The visitor receiving the events.
		"""
		if self._resolution is not None:
			visitor.VisitResolutionIndication(self)
			self._resolution.Visit(visitor)
			visitor.DepartResolutionIndication(self)

	def __str__(self) -> str:
		"""
		Formats the subtype symbol.

		**Format:** the symbol (see :meth:`Symbol.__str__ <pyVHDLModel.Symbol.Symbol.__str__>`), after its resolution
		indication: ``resolved? std_ulogic?``

		:returns: Formatted subtype symbol.
		"""
		if self._resolution is None:
			return super().__str__()

		return f"{self._resolution!s} {super().__str__()}"


@export
class SimpleSubtypeSymbol(SubtypeSymbol):
	"""
	Represents a reference to a type or subtype by its type mark.

	The referenced language entity is available as :data:`Reference` once resolved.

	.. admonition:: Example

	   .. code-block:: VHDL

	      signal s : bit := '0';
	      --         ^^^           <- Name
	"""
	pass


@export
class ConstraintMixin(metaclass=ExtendedType, mixin=True):
	"""
	A mixin-class for symbols and element constraints carrying a constraint.

	.. seealso::

	   * :class:`Scalar constraint <pyVHDLModel.Symbol.ScalarConstraintMixin>`
	   * :class:`Array constraint <pyVHDLModel.Symbol.ArrayConstraintMixin>`
	   * :class:`Record constraint <pyVHDLModel.Symbol.RecordConstraintMixin>`
	"""
	pass


@export
class ScalarConstraintMixin(ConstraintMixin, mixin=True):
	"""
	A mixin-class for a scalar constraint: a range.

	The range is available as :data:`Constraint`.

	.. seealso::

	   * :class:`Constrained scalar subtype symbol <pyVHDLModel.Symbol.ConstrainedScalarSubtypeSymbol>`
	"""
	_constraint: Range  #: The range constraining the scalar subtype.

	def __init__(self, constraint: Range) -> None:
		"""
		Initializes a scalar constraint.

		:param constraint: The range constraining the scalar subtype.
		"""
		self._constraint =  constraint
		constraint.Parent = self

	@readonly
	def Constraint(self) -> Range:
		"""
		Read-only property to access the scalar type's range constraint (:attr:`_constraint`).

		:returns: The constraint of the scalar subtype.
		"""
		return self._constraint


@export
class ConstrainedScalarSubtypeSymbol(SubtypeSymbol, ScalarConstraintMixin):
	"""
	Represents a reference to a scalar subtype narrowed by a range.

	The referenced language entity is available as :data:`Reference` once resolved. The range is
	mandatory: a type mark without a range constraint is a :class:`~pyVHDLModel.Symbol.SimpleSubtypeSymbol`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      for i in integer range 0 to 3 loop
	      --       ^^^^^^^                     <- Name
	      --                     ^^^^^^        <- Constraint

	   A range constraint written as a range attribute is a :class:`~pyVHDLModel.Base.RangeFromName`
	   referring to a :class:`~pyVHDLModel.Symbol.RangeAttributeSymbol`:

	   .. code-block:: VHDL

	      subtype index is natural range vector'range;
	      --               ^^^^^^^                      <- Name
	      --                             ^^^^^^^^^^^^   <- Constraint
	"""

	def __init__(
		self,
		name:       Name,
		constraint: Range,
		*,
		parent:     Nullable[ModelEntity] =               None,
		resolution: Nullable[ResolutionIndicationMixin] = None
	) -> None:
		"""
		Initializes a reference to a scalar subtype narrowed by a range.

		:param name:       The name to reference the language entity.
		:param constraint: The range constraining the scalar subtype.
		:param parent:     Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param resolution: Optional, the resolution indication. Default: ``None``, no resolution indication.
		:raises TypeError: If parameter 'resolution' is not of type :class:`ResolutionIndicationMixin`.
		"""
		super().__init__(name, parent=parent, resolution=resolution)
		ScalarConstraintMixin.__init__(self, constraint)

	def Copy(self) -> Self:
		"""
		Create a copy of this constrained scalar subtype symbol.

		The copy has no parent. The name, the range and the resolution indication are copied; the reference, if resolved,
		is the same.

		:returns: The new constrained scalar subtype symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy(), self._constraint.Copy(), resolution=self._CopyResolution())
		copy._reference = self._reference
		return copy

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this constrained scalar subtype symbol, its resolution indication (if any), its name and its range constraint
		with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitConstrainedScalarSubtypeSymbol(self)
		self._VisitResolution(visitor)
		self._name.Visit(visitor)
		visitor.VisitRangeConstraint(self)
		self._constraint.Visit(visitor)
		visitor.DepartRangeConstraint(self)
		visitor.DepartConstrainedScalarSubtypeSymbol(self)


@export
class ArrayConstraintMixin(ConstraintMixin, mixin=True):
	"""
	A mixin-class for an array constraint: one range per dimension or ``open``, optionally followed by an element
	constraint.

	The ranges are available as :data:`Constraints`, the element constraint as :data:`ElementConstraint` (IEEE Std
	1076-2008, 5.3.2.1: ``array_constraint ::= index_constraint [ array_element_constraint ] | ( open ) [
	array_element_constraint ]``). An array constraint without ranges has the reserved word ``open`` in place of the
	index constraint (:data:`IsOpen`).

	.. admonition:: Example

	   .. code-block:: VHDL

	      signal v : vec_array_t(0 to 3)(7 downto 0);
	      --                     ^^^^^^                <- Constraints
	      --                            ^^^^^^^^^^^^   <- ElementConstraint
	      variable m : matrix_t(open)(3 downto -4);
	      --                    ^^^^                   <- IsOpen
	      --                         ^^^^^^^^^^^^^     <- ElementConstraint

	.. seealso::

	   * :class:`Constrained array subtype symbol <pyVHDLModel.Symbol.ConstrainedArraySubtypeSymbol>`
	   * :class:`Array element constraint <pyVHDLModel.Symbol.ArrayElementConstraint>`
	"""
	_constraints:       list[Range]                                                 #: List of all index ranges, one per dimension; empty for ``open``.
	_elementConstraint: Nullable[ArrayElementConstraint | RecordElementConstraint]  #: The element constraint, or ``None`` if there is none.

	def __init__(
		self,
		constraints:       Iterable[Range],
		elementConstraint: Nullable[ArrayElementConstraint | RecordElementConstraint]
	) -> None:
		"""
		Initializes an array constraint.

		:param constraints:       List of all index ranges, one per dimension; empty for ``open``.
		:param elementConstraint: The element constraint, or ``None`` if there is none.
		:raises TypeError:        If parameter 'elementConstraint' is not of type :class:`ArrayElementConstraint` or
		                          :class:`RecordElementConstraint`.
		"""
		if elementConstraint is not None and not isinstance(
			elementConstraint,
			(ArrayElementConstraint, RecordElementConstraint)
		):
			ex = TypeError(
				"Parameter 'elementConstraint' is not of type 'ArrayElementConstraint' or 'RecordElementConstraint'."
			)
			ex.add_note(f"Got type '{getFullyQualifiedName(elementConstraint)}'.")
			raise ex

		self._constraints = constraintList = []
		for constraint in constraints:
			constraintList.append(constraint)
			constraint.Parent = self

		self._elementConstraint = elementConstraint
		if elementConstraint is not None:
			elementConstraint.Parent = self

	@readonly
	def Constraints(self) -> list[Range]:
		"""
		Read-only property to access the constraints (:attr:`_constraints`).

		:returns: List of constraints, empty for ``open``.
		"""
		return self._constraints

	@readonly
	def IsOpen(self) -> bool:
		"""
		Check if the reserved word ``open`` is in place of the index constraint (:attr:`_constraints` is empty).

		:returns: ``True``, if the array constraint has no index ranges.
		"""
		return len(self._constraints) == 0

	@readonly
	def ElementConstraint(self) -> Nullable[ArrayElementConstraint | RecordElementConstraint]:
		"""
		Read-only property to access the element constraint (:attr:`_elementConstraint`).

		:returns: The element constraint, or ``None`` if not set.
		"""
		return self._elementConstraint

	def _CopyElementConstraint(self) -> Nullable[ArrayElementConstraint | RecordElementConstraint]:
		"""
		Create a copy of the element constraint for a copy of this array constraint.

		:returns: The copy of the element constraint, or ``None`` if there is none.
		"""
		if self._elementConstraint is None:
			return None

		return self._elementConstraint.Copy()

	def _VisitArrayConstraint(self, visitor: Visitor) -> None:
		"""
		Walk the index constraint (one range per dimension) or ``open``, then the element constraint (if any), with a
		visitor.

		:param visitor: The visitor receiving the events.
		"""
		if len(self._constraints) == 0:
			visitor.VisitOpenIndexConstraint(self)
		else:
			visitor.VisitIndexConstraint(self)
			for index, constraint in enumerate(self._constraints):
				if index > 0:
					visitor.VisitElementSeparator(self)

				constraint.Visit(visitor)

			visitor.DepartIndexConstraint(self)

		if self._elementConstraint is not None:
			self._elementConstraint.Visit(visitor)


@export
class ArrayElementConstraint(ModelEntity, ArrayConstraintMixin):
	"""
	Represents an element constraint in the form of an array constraint: one range per dimension or ``open``, optionally
	followed by an element constraint.

	The ranges are available as :data:`Constraints`, the element constraint as :data:`ElementConstraint`. The constraint
	has no type mark of its own (IEEE Std 1076-2008, 6.3: ``element_constraint ::= array_constraint |
	record_constraint``): it constrains the subtype of a record element in a record constraint, or the element subtype of
	an array in an array constraint.

	.. admonition:: Example

	   .. code-block:: VHDL

	      signal s : rec_t(data(7 downto 0), m(0 to 1, 0 to 7));
	      --                    ^^^^^^^^^^                         <- Constraints
	      --                                   ^^^^^^^^^^^^^^      <- Constraints
	      signal v : vec_array_t(0 to 3)(7 downto 0);
	      --                             ^^^^^^^^^^                <- Constraints

	.. seealso::

	   * :class:`Record element constraint <pyVHDLModel.Symbol.RecordElementConstraint>`
	   * :class:`Constrained array subtype symbol <pyVHDLModel.Symbol.ConstrainedArraySubtypeSymbol>`
	   * :class:`Constrained record subtype symbol <pyVHDLModel.Symbol.ConstrainedRecordSubtypeSymbol>`
	"""

	def __init__(
		self,
		constraints:       Iterable[Range],
		elementConstraint: Nullable[ArrayElementConstraint | RecordElementConstraint] = None,
		*,
		parent:            Nullable[ModelEntity] =                                      None
	) -> None:
		"""
		Initializes an element constraint in the form of an array constraint.

		:param constraints:       List of all index ranges, one per dimension; empty for ``open``.
		:param elementConstraint: Optional, the element constraint. Default: ``None``, no element constraint.
		:param parent:            Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:raises TypeError:        If parameter 'elementConstraint' is not of type :class:`ArrayElementConstraint` or
		                          :class:`RecordElementConstraint`.
		"""
		super().__init__(parent)
		ArrayConstraintMixin.__init__(self, constraints, elementConstraint)

	def Copy(self) -> Self:
		"""
		Create a copy of this array element constraint.

		The copy has no parent. The index ranges and the element constraint are copied.

		:returns: The new array element constraint.
		"""
		return self._ModelClass()([constraint.Copy() for constraint in self._constraints], self._CopyElementConstraint())

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this array element constraint, its index constraint or ``open``, and its element constraint (if any) with a
		visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitArrayElementConstraint(self)
		self._VisitArrayConstraint(visitor)
		visitor.DepartArrayElementConstraint(self)

	def __str__(self) -> str:
		"""
		Formats the array element constraint.

		**Format:** ``(0 to 1, 0 to 7)``, ``(open)(7 downto 0)``

		:returns: Formatted array element constraint.
		"""
		if len(self._constraints) == 0:
			indexConstraint = "(open)"
		else:
			indexConstraint = f"({', '.join(str(constraint) for constraint in self._constraints)})"

		if self._elementConstraint is None:
			return indexConstraint

		return f"{indexConstraint}{self._elementConstraint!s}"


@export
class RecordConstraintMixin(ConstraintMixin, mixin=True):
	"""
	A mixin-class for a record constraint: one element constraint per constrained record element.

	The element constraints are available as :data:`Constraints`. An element constraint is an
	:class:`~pyVHDLModel.Symbol.ArrayElementConstraint` or a nested :class:`~pyVHDLModel.Symbol.RecordElementConstraint`
	(IEEE Std 1076-2008, 6.3: ``record_element_constraint ::= record_element_simple_name element_constraint``).

	.. seealso::

	   * :class:`Constrained record subtype symbol <pyVHDLModel.Symbol.ConstrainedRecordSubtypeSymbol>`
	   * :class:`Record element constraint <pyVHDLModel.Symbol.RecordElementConstraint>`
	"""
	_constraints: dict[RecordElementSymbol, ArrayElementConstraint | RecordElementConstraint]  #: Dictionary of the element constraint per constrained record element.

	def __init__(
		self,
		constraints: Mapping[RecordElementSymbol, ArrayElementConstraint | RecordElementConstraint]
	) -> None:
		"""
		Initializes a record constraint.

		:param constraints: Dictionary of the element constraint per constrained record element.
		"""
		self._constraints = dict(constraints)
		for element, constraint in self._constraints.items():
			element.Parent =    self
			constraint.Parent = self

	@readonly
	def Constraints(self) -> dict[RecordElementSymbol, ArrayElementConstraint | RecordElementConstraint]:
		"""
		Read-only property to access the element constraints (:attr:`_constraints`).

		:returns: Dictionary of element constraints, indexed by record element.
		"""
		return self._constraints

	def _VisitRecordConstraint(self, visitor: Visitor) -> None:
		"""
		Walk the record constraint, each record element followed by its element constraint, with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitRecordConstraint(self)
		for index, (element, constraint) in enumerate(self._constraints.items()):
			if index > 0:
				visitor.VisitElementSeparator(self)

			element.Visit(visitor)
			constraint.Visit(visitor)

		visitor.DepartRecordConstraint(self)


@export
class RecordElementConstraint(ModelEntity, RecordConstraintMixin):
	"""
	Represents an element constraint in the form of a record constraint: a nested record constraint.

	The element constraints are available as :data:`Constraints`. The constraint has no type mark of its own (IEEE Std
	1076-2008, 6.3: ``element_constraint ::= array_constraint | record_constraint``): it constrains the subtype of a
	record element in a record constraint, or the element subtype of an array in an array constraint.

	.. admonition:: Example

	   .. code-block:: VHDL

	      signal s : rec_t(inner(field(3 downto 0)));
	      --                     ^^^^^^^^^^^^^^^^^             <- Constraints
	      signal r : rec_array_t(0 to 1)(data(7 downto 0));
	      --                             ^^^^^^^^^^^^^^^^      <- Constraints

	.. seealso::

	   * :class:`Array element constraint <pyVHDLModel.Symbol.ArrayElementConstraint>`
	   * :class:`Constrained record subtype symbol <pyVHDLModel.Symbol.ConstrainedRecordSubtypeSymbol>`
	"""

	def __init__(
		self,
		constraints: Mapping[RecordElementSymbol, ArrayElementConstraint | RecordElementConstraint],
		*,
		parent:      Nullable[ModelEntity] = None
	) -> None:
		"""
		Initializes the constraint of a record element.

		:param constraints: Dictionary of the element constraint per constrained record element.
		:param parent:      Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(parent)
		RecordConstraintMixin.__init__(self, constraints)

	def Copy(self) -> Self:
		"""
		Create a copy of this record element constraint.

		The copy has no parent. The record elements and their element constraints are copied.

		:returns: The new record element constraint.
		"""
		return self._ModelClass()({element.Copy(): constraint.Copy() for element, constraint in self._constraints.items()})

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this record element constraint and its record constraint with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitRecordElementConstraint(self)
		self._VisitRecordConstraint(visitor)
		visitor.DepartRecordElementConstraint(self)

	def __str__(self) -> str:
		"""
		Formats the record element constraint.

		**Format:** ``(field(3 downto 0))``

		:returns: Formatted record element constraint.
		"""
		return f"({', '.join(f'{element._name!s}{constraint!s}' for element, constraint in self._constraints.items())})"


@export
@abstractclass
class ConstrainedCompositeSubtypeSymbol(SubtypeSymbol):
	"""
	Represents the base-class of references to constrained composite subtypes.

	The referenced language entity is available as :data:`Reference` once resolved.

	.. seealso::

	   * :class:`Constrained array subtype symbol <pyVHDLModel.Symbol.ConstrainedArraySubtypeSymbol>`
	   * :class:`Constrained record subtype symbol <pyVHDLModel.Symbol.ConstrainedRecordSubtypeSymbol>`
	"""
	@notimplemented("Model element has no walk for a visitor.")
	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this constrained composite subtype symbol with a visitor.

		The walk of its base class would drop the constraint; the array and record subclasses walk their constraint.

		:param visitor:              The visitor receiving the events.
		:raises NotImplementedError: Always, because a subclass without a walk of its own can't walk its constraint.
		"""


@export
class ConstrainedArraySubtypeSymbol(ConstrainedCompositeSubtypeSymbol, ArrayConstraintMixin):
	"""
	Represents a reference to an array subtype narrowed by an array constraint: index ranges or ``open``, optionally
	followed by an element constraint.

	The referenced language entity is available as :data:`Reference` once resolved.

	.. admonition:: Example

	   .. code-block:: VHDL

	      signal v : bit_vector(7 downto 0);
	      --         ^^^^^^^^^^                      <- Name
	      --                    ^^^^^^^^^^           <- Constraints
	      signal w : vec_array_t(open)(7 downto 0);
	      --         ^^^^^^^^^^^                     <- Name
	      --                     ^^^^                <- IsOpen
	      --                          ^^^^^^^^^^^^   <- ElementConstraint
	"""

	def __init__(
		self,
		name:              Name,
		constraints:       Iterable[Range],
		elementConstraint: Nullable[ArrayElementConstraint | RecordElementConstraint] = None,
		*,
		parent:            Nullable[ModelEntity] =                                      None,
		resolution:        Nullable[ResolutionIndicationMixin] =                        None
	) -> None:
		"""
		Initializes a reference to an array subtype narrowed by an array constraint.

		:param name:              The name to reference the language entity.
		:param constraints:       List of all index ranges, one per dimension; empty for ``open``.
		:param elementConstraint: Optional, the element constraint. Default: ``None``, no element constraint.
		:param parent:            Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param resolution:        Optional, the resolution indication. Default: ``None``, no resolution indication.
		:raises TypeError:        If parameter 'elementConstraint' is not of type :class:`ArrayElementConstraint` or
		                          :class:`RecordElementConstraint`.
		:raises TypeError:        If parameter 'resolution' is not of type :class:`ResolutionIndicationMixin`.
		"""
		super().__init__(name, parent=parent, resolution=resolution)
		ArrayConstraintMixin.__init__(self, constraints, elementConstraint)

	def Copy(self) -> Self:
		"""
		Create a copy of this constrained array subtype symbol.

		The copy has no parent. The name, the index ranges, the element constraint and the resolution indication are
		copied; the reference, if resolved, is the same.

		:returns: The new constrained array subtype symbol.
		"""
		constraints =       [constraint.Copy() for constraint in self._constraints]
		elementConstraint = self._CopyElementConstraint()
		resolution =        self._CopyResolution()
		copy =              self._ModelClass()(self._name.Copy(), constraints, elementConstraint, resolution=resolution)
		copy._reference =   self._reference
		return copy

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this constrained array subtype symbol, its resolution indication (if any), its name, its index constraint or
		``open``, and its element constraint (if any) with a visitor.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitConstrainedArraySubtypeSymbol(self)
		self._VisitResolution(visitor)
		self._name.Visit(visitor)
		self._VisitArrayConstraint(visitor)
		visitor.DepartConstrainedArraySubtypeSymbol(self)


@export
class ConstrainedRecordSubtypeSymbol(ConstrainedCompositeSubtypeSymbol, RecordConstraintMixin):
	"""
	Represents a reference to a record subtype with constrained elements.

	The referenced language entity is available as :data:`Reference` once resolved. Each constrained record element has
	an element constraint: an :class:`~pyVHDLModel.Symbol.ArrayElementConstraint` or a nested
	:class:`~pyVHDLModel.Symbol.RecordElementConstraint`.

	.. admonition:: Example

	   .. code-block:: VHDL

	      signal s : rec_t(data(7 downto 0), inner(field(3 downto 0)));
	      --         ^^^^^                                                <- Name
	      --               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^     <- Constraints
	"""

	def __init__(
		self,
		name:        Name,
		constraints: Mapping[RecordElementSymbol, ArrayElementConstraint | RecordElementConstraint],
		*,
		parent:      Nullable[ModelEntity] =               None,
		resolution:  Nullable[ResolutionIndicationMixin] = None
	) -> None:
		"""
		Initializes a reference to a record subtype with constrained elements.

		:param name:        The name to reference the language entity.
		:param constraints: Dictionary of the element constraint per constrained record element.
		:param parent:      Optional, the parent model entity of this entity. Default: ``None``, no parent.
		:param resolution:  Optional, the resolution indication. Default: ``None``, no resolution indication.
		:raises TypeError:  If parameter 'resolution' is not of type :class:`ResolutionIndicationMixin`.
		"""
		super().__init__(name, parent=parent, resolution=resolution)
		RecordConstraintMixin.__init__(self, constraints)

	def Copy(self) -> Self:
		"""
		Create a copy of this constrained record subtype symbol.

		The copy has no parent. The name, the record elements, their element constraints and the resolution indication are
		copied; the reference, if resolved, is the same.

		:returns: The new constrained record subtype symbol.
		"""
		constraints =     {element.Copy(): constraint.Copy() for element, constraint in self._constraints.items()}
		copy =            self._ModelClass()(self._name.Copy(), constraints, resolution=self._CopyResolution())
		copy._reference = self._reference
		return copy

	def Visit(self, visitor: Visitor) -> None:
		"""
		Walk this constrained record subtype symbol, its resolution indication (if any), its name and its record
		constraint with a visitor.

		Each record element is followed by its element constraint.

		:param visitor: The visitor receiving the events.
		"""
		visitor.VisitConstrainedRecordSubtypeSymbol(self)
		self._VisitResolution(visitor)
		self._name.Visit(visitor)
		self._VisitRecordConstraint(visitor)
		visitor.DepartConstrainedRecordSubtypeSymbol(self)


@export
class SimpleObjectOrFunctionCallSymbol(Symbol):
	"""
	Represents a reference that is either an object or a parameterless function call.

	Which of the two it is cannot be decided before the name is resolved. The referenced language
	entity is available as :data:`Reference` once resolved.
	"""
	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference that is either an object or a parameterless function call.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(name, PossibleReference.SimpleNameInExpression, parent=parent)

	def Copy(self) -> Self:
		"""
		Create a copy of this simple object or function call symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new simple object or function call symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


@export
class IndexedObjectOrFunctionCallSymbol(Symbol):
	"""
	Represents a reference that is either an indexed object, a function call or a type conversion.

	The referenced language entity is available as :data:`Reference` once resolved.

	.. attention::

	   All three are written the same way - ``arr(0)``, ``f(0)`` and ``integer(0)`` are indistinguishable
	   as syntax, so a parser produces one shape for them and only name resolution tells them apart.

	.. seealso::

	   * :class:`Type conversion <pyVHDLModel.Expression.TypeConversion>`
	   * :class:`Simple object or function call <pyVHDLModel.Symbol.SimpleObjectOrFunctionCallSymbol>`
	"""
	def __init__(self, name: Name, *, parent: Nullable[ModelEntity] = None) -> None:
		"""
		Initializes a reference that is either an indexed object, a function call or a type conversion.

		:param name:   The name to reference the language entity.
		:param parent: Optional, the parent model entity of this entity. Default: ``None``, no parent.
		"""
		super().__init__(
			name,
			PossibleReference.Object | PossibleReference.Function | PossibleReference.Type | PossibleReference.Subtype,
			parent=parent
		)

	def Copy(self) -> Self:
		"""
		Create a copy of this indexed object or function call symbol.

		The copy has no parent. The name is copied; the reference, if resolved, is the same.

		:returns: The new indexed object or function call symbol.
		"""
		copy =            self._ModelClass()(self._name.Copy())
		copy._reference = self._reference
		return copy


SignalTargetSymbols = Union[SignalSymbol, AggregateSymbol]
"""
Target of a signal assignment: a signal name, or an aggregate of signal names (IEEE Std 1076-2008, 10.5.2.1).
"""

VariableTargetSymbols = Union[VariableSymbol, AggregateSymbol]
"""
Target of a variable assignment: a variable name, or an aggregate of variable names (IEEE Std 1076-2008, 10.6.1).
"""

InterfaceSubprogramDefaultSymbols = Union[SubprogramReferenceSymbol, SubprogramBoxSymbol]
"""
Interface subprogram default of a generic subprogram: a subprogram name, or a box (IEEE Std 1076-2008, 6.5.4).
"""
