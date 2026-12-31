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
This module contains name lookups for the analyses of this package, which work with and without a previous
:meth:`Design.Analyze <pyVHDLModel.Design.Analyze>`.
"""
from __future__                  import annotations

from typing                      import Optional as Nullable

from pyTooling.Decorators        import export, readonly
from pyTooling.MetaClasses       import ExtendedType
from pyTooling.Warning           import WarningCollector

from pyVHDLModel.Base            import BaseChoice, Direction, ExpressionUnion, ModelEntity, SimpleRange, \
                                        normalizedDeclaredNamesOf
from pyVHDLModel.Declaration     import Alias
from pyVHDLModel.DesignUnit      import Architecture, DesignUnit, PackageBody
from pyVHDLModel.Expression      import BitStringLiteral, CharacterEnumerationLiteral, CharacterLiteral, \
                                        EnumerationLiteral, IntegerLiteral, Literal, QualifiedExpression, \
                                        StringLiteral, SubExpression
from pyVHDLModel.Formatting.VHDL import VHDLStyle, VHDLWriter
from pyVHDLModel.Interface       import InterfaceItemMixin
from pyVHDLModel.Name            import SelectedName, SimpleName
from pyVHDLModel.Object          import Constant, DeferredConstant, Obj
from pyVHDLModel.Regions         import DeclarativeRegionMixin
from pyVHDLModel.Sequential      import IndexedChoice
from pyVHDLModel.Symbol          import Symbol
from pyVHDLModel.Type            import BaseType, EnumeratedType, Subtype
from pyVHDLModel.Warning         import UnresolvedNameWarning


@export
def enclosingRegionOf(entity: ModelEntity) -> Nullable[DeclarativeRegionMixin]:
	"""
	Return the innermost declarative region enclosing a model entity.

	The model entity is e.g. a declaration, a statement or a declarative region.

	An architecture continues the declarative region of its entity, a package body the one of its package. If the design
	isn't analyzed, the entity or package is looked up by name in the library, or in the document of a design unit without
	a library.

	:param entity: The model entity.
	:returns:      The enclosing declarative region, or ``None`` if there is none.
	"""
	if isinstance(entity, (Architecture, PackageBody)):
		symbol = entity._entity if isinstance(entity, Architecture) else entity._package
		if symbol._reference is not None:
			return symbol._reference

		container = entity._document if entity._parent is None else entity._parent
		if container is None:
			return None

		primaryUnits = container._entities if isinstance(entity, Architecture) else container._packages
		return primaryUnits.get(symbol._name._normalizedIdentifier)

	enclosing = entity._parent
	while enclosing is not None and not isinstance(enclosing, DeclarativeRegionMixin):
		enclosing = enclosing._parent

	return enclosing


@export
class StaticValue(metaclass=ExtendedType, slots=True):
	"""
	Represents the value of an expression as a key, so values written differently can be compared.

	Two values are equal, if their keys are equal. Two values are different, if their keys are different and both are
	known.
	"""

	_key:     str   #: The normalized value.
	_isKnown: bool  #: ``True``, if the value is known, ``False`` if the key is a name or an expression.

	def __init__(self, key: str, isKnown: bool) -> None:
		"""
		Initializes a value.

		:param key:     The normalized value: a literal as VHDL text, or the normalized name of an enumeration literal. If
		                the value isn't known: the expression as VHDL text.
		:param isKnown: ``True``, if the value is known.
		"""
		super().__init__()

		self._key =     key
		self._isKnown = isKnown

	@readonly
	def Key(self) -> str:
		"""
		Read-only property to access the normalized value (:attr:`_key`).

		:returns: The normalized value.
		"""
		return self._key

	@readonly
	def IsKnown(self) -> bool:
		"""
		Check if the value is known (:attr:`_isKnown`).

		:returns: ``True``, if the value is known, ``False`` if the key is a name or an expression.
		"""
		return self._isKnown

	def __repr__(self) -> str:
		"""
		Formats a representation of the value.

		**Format:** ``StaticValue: "00"``, or ``StaticValue: count?`` if it isn't known

		:returns: String representation of the value.
		"""
		return f"StaticValue: {self._key}{'' if self._isKnown else '?'}"


@export
class NameResolver(metaclass=ExtendedType, slots=True):
	"""
	Resolves names used in statements, and computes the values of literals, enumeration literals and constants.

	A name is looked up by the rules of VHDL (:meth:`Namespace.Lookup <pyVHDLModel.Namespace.Namespace.Lookup>`), if the
	design is analyzed. Otherwise, it's compared with the declarations of the enclosing declarative regions, so
	declarations imported by use clauses aren't found.

	A resolver remembers the results. Create a new one after the design was changed.
	"""

	_found:        dict[tuple[DeclarativeRegionMixin, str], Nullable[ModelEntity]]  #: Results of :meth:`FindName`.
	_declarations: dict[DeclarativeRegionMixin, dict[str, ModelEntity]]             #: Declarations by region and name.
	_writer:       VHDLWriter                                                       #: Writes expressions on one line.

	def __init__(self) -> None:
		"""
		Initializes a resolver.
		"""
		super().__init__()

		self._found =        {}
		self._declarations = {}
		self._writer =       VHDLWriter(VHDLStyle(lineLength=2**31))

	def Format(self, element: ModelEntity) -> str:
		"""
		Format an expression or name as VHDL text on a single line.

		:param element: The expression or name.
		:returns:       The VHDL text.
		"""
		return self._writer.Format(element)

	def FindDeclaration(self, symbol: Symbol, place: ModelEntity) -> Nullable[ModelEntity]:
		"""
		Find the declaration a symbol references.

		.. rubric:: Algorithm

		1. The reference of a resolved symbol is returned.
		2. A simple name is looked up in the declarative region of the place.
		3. A selected name is an expanded name like ``pkg.item`` or ``lib.pkg.item``, if its prefix denotes a package.

		:param symbol: The symbol.
		:param place:  The declarative region, statement or declaration using the symbol.
		:returns:      The declaration, or ``None`` if there is none, or if the name isn't a simple or an expanded name.
		               |br| For an overloaded name, it's the first declaration.
		"""
		if symbol._reference is not None:
			return symbol._reference

		region = place if isinstance(place, DeclarativeRegionMixin) else enclosingRegionOf(place)
		if region is None:
			return None

		name = symbol._name
		if isinstance(name, SimpleName):
			return self.FindName(name._normalizedIdentifier, region)
		elif isinstance(name, SelectedName):
			designUnit = place
			while designUnit is not None and not isinstance(designUnit, DesignUnit):
				designUnit = designUnit._parent

			if designUnit is not None and designUnit is not place and designUnit._parent is not None:
				# A prefix may denote a record object as well: then it's no expanded name.
				with WarningCollector():
					declarations = region.LookupName(place, symbol, name, UnresolvedNameWarning)

				if len(declarations) > 0:
					return declarations[0]

		return None

	def FindName(self, normalizedIdentifier: str, region: DeclarativeRegionMixin) -> Nullable[ModelEntity]:
		"""
		Find the declaration of a simple name.

		:param normalizedIdentifier: The normalized name.
		:param region:               The declarative region using the name.
		:returns:                    The declaration, or ``None`` if there is none.
		"""
		key = (region, normalizedIdentifier)
		try:
			return self._found[key]
		except KeyError:
			self._found[key] = declaration = self._LookupName(normalizedIdentifier, region)
			return declaration

	def _LookupName(self, normalizedIdentifier: str, region: DeclarativeRegionMixin) -> Nullable[ModelEntity]:
		"""
		Look up a simple name in the namespace of a declarative region, else among the declarations of the region and its
		enclosing regions.

		:param normalizedIdentifier: The normalized name.
		:param region:               The declarative region using the name.
		:returns:                    The declaration, or ``None`` if there is none.
		"""
		if region._areDeclaredItemsIndexed:
			result = region._namespace.Lookup(normalizedIdentifier)
			if len(result._declarations) > 0:
				return result._declarations[0]

		if (declarations := self._declarations.get(region)) is None:
			self._declarations[region] = declarations = {}
			for item in region._Declarations():
				for name in normalizedDeclaredNamesOf(item):
					declarations.setdefault(name, item)

				if isinstance(item, EnumeratedType):
					for literal in item._literals:
						declarations.setdefault(literal.NormalizedDesignator, literal)

		if (declaration := declarations.get(normalizedIdentifier)) is not None:
			return declaration

		enclosing = enclosingRegionOf(region)
		return None if enclosing is None else self.FindName(normalizedIdentifier, enclosing)

	def ValueOf(self, expression: ExpressionUnion, place: ModelEntity) -> StaticValue:
		"""
		Compute the value of an expression, as far as it's a literal, an enumeration literal or a constant.

		A constant has the value of its default expression. So ``"00"``, ``b"00"``, and a constant initialized with
		``"00"`` have the same value. The value of a generic isn't known.

		:param expression: The expression.
		:param place:      The declarative region, statement or declaration using the expression.
		:returns:          The value.
		"""
		return self._ValueOf(expression, place, ())

	def _ValueOf(
		self,
		expression: ExpressionUnion,
		place:      ModelEntity,
		constants:  tuple[ModelEntity, ...]
	) -> StaticValue:
		"""
		Compute the value of an expression for :meth:`ValueOf`.

		:param expression: The expression.
		:param place:      The declarative region, statement or declaration using the expression.
		:param constants:  The constants, whose default expressions are being computed.
		:returns:          The value.
		"""
		while isinstance(expression, (SubExpression, QualifiedExpression)):
			expression = expression._operand

		if isinstance(expression, CharacterLiteral):
			return StaticValue(f"'{expression._value}'", True)
		elif isinstance(expression, StringLiteral):
			return StaticValue(f'"{expression._value}"', True)
		elif isinstance(expression, BitStringLiteral):
			return StaticValue(f'"{expression.BinaryValue}"', True)
		elif isinstance(expression, IntegerLiteral):
			return StaticValue(str(expression._value), True)
		elif isinstance(expression, Literal):
			return StaticValue(self.Format(expression), True)
		elif not isinstance(expression, Symbol) or not isinstance(expression._name, (SimpleName, SelectedName)):
			return StaticValue(self.Format(expression), False)

		declaration = self.FindDeclaration(expression, place)
		if isinstance(declaration, Alias):
			return self._ValueOf(declaration._name, declaration, constants)
		elif isinstance(declaration, DeferredConstant) and declaration._constantReference is not None:
			declaration = declaration._constantReference

		if isinstance(declaration, EnumerationLiteral):
			return StaticValue(declaration.NormalizedDesignator, True)
		elif (
			isinstance(declaration, Constant) and not isinstance(declaration, InterfaceItemMixin)
			and declaration._defaultExpression is not None and declaration not in constants
		):
			value = self._ValueOf(declaration._defaultExpression, declaration, (*constants, declaration))
			if value._isKnown:
				return value

		return StaticValue(self.Format(expression).lower(), False)

	def ValuesOf(self, choice: BaseChoice, place: ModelEntity) -> Nullable[tuple[StaticValue, ...]]:
		"""
		Return the values of a choice.

		A range of enumeration literals is expanded, if its type is found, and a range of up to 1024 integers.

		:param choice: The choice.
		:param place:  The declarative region or statement using the choice.
		:returns:      A tuple containing the values, or ``None`` if they aren't known: another range, or a subtype.
		"""
		if isinstance(choice, IndexedChoice):
			expression = choice._expression
			if isinstance(expression, Symbol) and isinstance(self.FindDeclaration(expression, place), BaseType):
				return None

			return (self.ValueOf(expression, place), )

		if isinstance(rng := choice._range, SimpleRange):
			lower = rng._leftBound
			upper = rng._rightBound
			if rng._direction is Direction.DownTo:
				lower, upper = upper, lower

			if isinstance(lower, IntegerLiteral) and isinstance(upper, IntegerLiteral):
				if upper._value - lower._value < 1024:
					return tuple(StaticValue(str(value), True) for value in range(lower._value, upper._value + 1))
			elif isinstance(lower, Symbol) and isinstance(upper, Symbol):
				first = self.FindDeclaration(lower, place)
				last =  self.FindDeclaration(upper, place)
				if isinstance(first, EnumerationLiteral) and isinstance(last, EnumerationLiteral):
					if (literals := first._parent._literals) is last._parent._literals:
						return tuple(
							StaticValue(literal.NormalizedDesignator, True)
							for literal in literals[literals.index(first):literals.index(last) + 1]
						)

		return None

	def EnumeratedTypeOf(self, declaration: Obj) -> Nullable[EnumeratedType]:
		"""
		Return the enumerated type of an object, following subtypes.

		A type with character literals, e.g. ``std_ulogic``, isn't returned: its values are written as literals.

		:param declaration: The declaration of the object.
		:returns:           The type, or ``None`` if it isn't found, isn't an enumerated type, or has character literals.
		"""
		current = declaration
		symbol =  declaration._subtype
		for _ in range(100):
			current = self.FindDeclaration(symbol, current)
			if not isinstance(current, Subtype):
				break

			symbol = current._type

		if isinstance(current, EnumeratedType):
			if not any(isinstance(literal, CharacterEnumerationLiteral) for literal in current._literals):
				return current

		return None
