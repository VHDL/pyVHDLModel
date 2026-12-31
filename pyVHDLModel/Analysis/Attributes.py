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
This module contains an index of the attributes in a design, a library or a document.

An attribute specification like ``attribute keep of state : signal is true;`` gives named entities of an entity class a
value of an attribute (IEEE Std 1076-2008, 7.2). An :class:`AttributeIndex` collects all attribute specifications and
attribute declarations. It answers, which named entity has an attribute, and with which value.

.. hint::

   See :ref:`high-level help <ANALYZE/Attributes>` for explanations and usage examples.

.. seealso::

   :class:`~pyVHDLModel.Declaration.AttributeSpecification`
      |rarr| An attribute specification in the language model.
   :class:`~pyVHDLModel.Declaration.Attribute`
      |rarr| An attribute declaration in the language model.
"""
from __future__                  import annotations

from typing                      import ClassVar, Optional as Nullable

from pyTooling.Common            import getFullyQualifiedName
from pyTooling.Decorators        import export, readonly
from pyTooling.MetaClasses       import ExtendedType

from pyVHDLModel                 import Design, DesignUnitKind, Document, Library
from pyVHDLModel.Analysis.Names  import enclosingRegionOf
from pyVHDLModel.Base            import ModelEntity, normalizedDeclaredNamesOf
from pyVHDLModel.Common          import Statement
from pyVHDLModel.Declaration     import AllEntityNameList, Attribute, AttributeSpecification, EntityClass, \
                                        EntityNameListMarker, OthersEntityNameList
from pyVHDLModel.DesignUnit      import Architecture, Component, Configuration, DesignUnit, Entity, Package
from pyVHDLModel.Expression      import EnumerationLiteral
from pyVHDLModel.Formatting.VHDL import VHDLWriter
from pyVHDLModel.Interface       import ModeViewDeclaration
from pyVHDLModel.Name            import Name
from pyVHDLModel.Object          import BaseConstant, File, SharedVariable, Signal, Variable
from pyVHDLModel.Regions         import DeclarativeRegionMixin
from pyVHDLModel.Subprogram      import Function, Procedure
from pyVHDLModel.Type            import BaseType, PhysicalUnit, Subtype


_EntityClass = EntityClass  # A field annotation of class EntityClass, where the class has a property 'EntityClass'.


@export
class AttributeValue(metaclass=ExtendedType, slots=True):
	"""
	Represents the value an attribute specification gives a named entity, or the named entities ``others`` or ``all``
	stands for.

	An attribute specification naming several entities has one attribute value per name.

	.. admonition:: Example

	   .. code-block:: VHDL

	      attribute keep of state, count : signal is true;
	      --        ^^^^                                   <- Attribute
	      --                ^^^^^                          <- Target of the first attribute value
	      --                       ^^^^^                   <- Target of the second attribute value
	      --                               ^^^^^^          <- EntityClass
	      --                                         ^^^^  <- Value
	"""

	_specification: AttributeSpecification       #: The attribute specification.
	_target:        Name | EntityNameListMarker  #: The name of the entity, or the marker for ``others`` or ``all``.
	_region:        DeclarativeRegionMixin       #: The declarative region containing the attribute specification.
	_value:         str                          #: The value as VHDL text.

	def __init__(
		self,
		specification: AttributeSpecification,
		target:        Name | EntityNameListMarker,
		region:        DeclarativeRegionMixin,
		value:         str
	) -> None:
		"""
		Initializes an attribute value.

		:param specification: The attribute specification.
		:param target:        The name of the entity, or the marker for ``others`` or ``all``.
		:param region:        The declarative region containing the attribute specification.
		:param value:         The value as VHDL text.
		:raises ValueError:   If parameter 'specification' is None.
		:raises TypeError:    If parameter 'specification' is not of type
		                      :class:`~pyVHDLModel.Declaration.AttributeSpecification`.
		:raises ValueError:   If parameter 'target' is None.
		:raises TypeError:    If parameter 'target' is not of type :class:`~pyVHDLModel.Name.Name` or
		                      :class:`~pyVHDLModel.Declaration.EntityNameListMarker`.
		:raises ValueError:   If parameter 'region' is None.
		:raises TypeError:    If parameter 'region' is not of type :class:`~pyVHDLModel.Regions.DeclarativeRegionMixin`.
		:raises ValueError:   If parameter 'value' is None.
		:raises TypeError:    If parameter 'value' is not of type :class:`str`.
		"""
		super().__init__()

		if specification is None:
			raise ValueError("Parameter 'specification' is None.")
		elif not isinstance(specification, AttributeSpecification):
			ex = TypeError("Parameter 'specification' is not of type 'AttributeSpecification'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(specification)}'.")
			raise ex

		if target is None:
			raise ValueError("Parameter 'target' is None.")
		elif not isinstance(target, (Name, EntityNameListMarker)):
			ex = TypeError("Parameter 'target' is not of type 'Name' or 'EntityNameListMarker'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(target)}'.")
			raise ex

		if region is None:
			raise ValueError("Parameter 'region' is None.")
		elif not isinstance(region, DeclarativeRegionMixin):
			ex = TypeError("Parameter 'region' is not of type 'DeclarativeRegionMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(region)}'.")
			raise ex

		if value is None:
			raise ValueError("Parameter 'value' is None.")
		elif not isinstance(value, str):
			ex = TypeError("Parameter 'value' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
			raise ex

		self._specification = specification
		self._target =        target
		self._region =        region
		self._value =         value

	@readonly
	def Specification(self) -> AttributeSpecification:
		"""
		Read-only property to access the attribute specification (:attr:`_specification`).

		:returns: The attribute specification.
		"""
		return self._specification

	@readonly
	def Attribute(self) -> Name:
		"""
		Read-only property to access the name of the attribute.

		:returns: The attribute's name in the attribute specification.
		"""
		return self._specification._attribute

	@readonly
	def Target(self) -> Name | EntityNameListMarker:
		"""
		Read-only property to access the target (:attr:`_target`).

		:returns: The name of the entity, or the marker for ``others`` or ``all``.
		"""
		return self._target

	@readonly
	def EntityClass(self) -> _EntityClass:
		"""
		Read-only property to access the entity class of the target.

		:returns: The entity class in the attribute specification.
		"""
		return self._specification._entityClass

	@readonly
	def Value(self) -> str:
		"""
		Read-only property to access the value (:attr:`_value`).

		The value is VHDL text, so a string has its quotation marks. The expression is available as
		:attr:`AttributeSpecification.Expression <pyVHDLModel.Declaration.AttributeSpecification.Expression>`.

		:returns: The value as VHDL text.
		"""
		return self._value

	@readonly
	def Region(self) -> DeclarativeRegionMixin:
		"""
		Read-only property to access the declarative region containing the attribute specification (:attr:`_region`).

		:returns: The declarative region.
		"""
		return self._region

	@readonly
	def IsExplicit(self) -> bool:
		"""
		Check if the attribute specification names the entity (:attr:`_target`).

		:returns: ``True``, if the target is a name, ``False`` for ``others`` and ``all``.
		"""
		return isinstance(self._target, Name)

	def __repr__(self) -> str:
		"""
		Formats a representation of the attribute value.

		**Format:** ``AttributeValue: attribute keep of state : signal is true``

		:returns: String representation of the attribute value.
		"""
		return f"AttributeValue: {self!s}"

	def __str__(self) -> str:
		"""
		Formats the attribute value as an attribute specification with this target only.

		**Format:** ``attribute keep of state : signal is true``

		:returns: Formatted attribute value.
		"""
		specification = self._specification
		reservedWord =  specification._entityClass.ReservedWord

		return f"attribute {specification._attribute!s} of {self._target!s} : {reservedWord!s} is {self._value}"


@export
class AttributeIndex(metaclass=ExtendedType, slots=True):
	"""
	Represents an index of all attribute specifications and attribute declarations in a design, a library or a document.

	The index is a snapshot: it doesn't follow later changes of the design. The names of attributes and of named entities
	are compared by their normalized identifiers, so the design needn't be analyzed.

	.. seealso::

	   :meth:`ValueOf`
	      |rarr| The value of an attribute of a named entity.
	   :meth:`Find`
	      |rarr| All attribute values of an attribute, a named entity, an entity class or a declarative region.
	"""

	_ENTITY_CLASSES: ClassVar[tuple[tuple[type | tuple[type, ...], EntityClass], ...]] = (
		(Signal,                     EntityClass.Signal),
		(BaseConstant,               EntityClass.Constant),
		((Variable, SharedVariable), EntityClass.Variable),
		(File,                       EntityClass.File),
		(Subtype,                    EntityClass.Subtype),
		(BaseType,                   EntityClass.Type),
		(Function,                   EntityClass.Function),
		(Procedure,                  EntityClass.Procedure),
		(Component,                  EntityClass.Component),
		(ModeViewDeclaration,        EntityClass.View),
		(Package,                    EntityClass.Package),
		(Entity,                     EntityClass.Entity),
		(Architecture,               EntityClass.Architecture),
		(Configuration,              EntityClass.Configuration),
		(Statement,                  EntityClass.Label)
	)  #: Pairs of a model class and its entity class. The first match counts.

	_values:       list[AttributeValue]                                        #: List of all attribute values.
	_declarations: list[Attribute]                                             #: List of all attribute declarations.
	_valuesOf:     dict[str, list[AttributeValue]]                             #: Attribute values by attribute name.
	_entities:     dict[DeclarativeRegionMixin, set[tuple[str, EntityClass]]]  #: Declared entities by region, if needed.

	def __init__(self, source: Design | Library | Document) -> None:
		"""
		Initializes an attribute index from the attribute specifications and declarations in a design, library or document.

		All declarative regions are searched: packages, package bodies, entities, architectures and the regions nested in
		them, e.g. processes and generate statements.

		:param source:      The design, library or document to index.
		:raises ValueError: If parameter 'source' is None.
		:raises TypeError:  If parameter 'source' is not of type :class:`~pyVHDLModel.Design`,
		                    :class:`~pyVHDLModel.Library` or :class:`~pyVHDLModel.Document`.
		"""
		super().__init__()

		if source is None:
			raise ValueError("Parameter 'source' is None.")
		elif not isinstance(source, (Design, Library, Document)):
			ex = TypeError("Parameter 'source' is not of type 'Design', 'Library' or 'Document'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(source)}'.")
			raise ex

		self._values =       values =       []
		self._declarations = declarations = []
		self._valuesOf =     valuesOf =     {}
		self._entities =     {}

		writer = VHDLWriter()
		for designUnit in source.IterateDesignUnits(DesignUnitKind.WithDeclaredItems):
			for region in designUnit.IterateDeclarationRegions():
				for item in region._Declarations():
					if isinstance(item, Attribute):
						declarations.append(item)
					elif isinstance(item, AttributeSpecification):
						text =    writer.Format(item._expression)
						targets = item._identifiers
						if isinstance(targets, EntityNameListMarker):
							targets = (targets, )

						for target in targets:
							value = AttributeValue(item, target, region, text)
							values.append(value)

							if (sameAttribute := valuesOf.get(item._attribute._normalizedIdentifier)) is None:
								valuesOf[item._attribute._normalizedIdentifier] = [value]
							else:
								sameAttribute.append(value)

	@readonly
	def Values(self) -> tuple[AttributeValue, ...]:
		"""
		Read-only property to return all attribute values (:attr:`_values`).

		:returns: A tuple containing the attribute values, in the order of the design units and their declarations.
		"""
		return tuple(self._values)

	def Declarations(self, attribute: Nullable[str] = None) -> tuple[Attribute, ...]:
		"""
		Return the declarations of an attribute, or all attribute declarations.

		:param attribute:   Optional, the name of the attribute. Default: ``None``, all attributes.
		:returns:           A tuple containing the attribute declarations.
		:raises TypeError:  If parameter 'attribute' is not of type :class:`str`.
		"""
		if attribute is None:
			return tuple(self._declarations)
		elif not isinstance(attribute, str):
			ex = TypeError("Parameter 'attribute' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(attribute)}'.")
			raise ex

		normalizedAttribute = attribute.lower()
		return tuple(
			declaration for declaration in self._declarations if declaration._normalizedIdentifier == normalizedAttribute
		)

	def Find(
		self,
		attribute:   Nullable[str] = None,
		target:      Nullable[str] = None,
		entityClass: Nullable[EntityClass] = None,
		region:      Nullable[DeclarativeRegionMixin] = None
	) -> tuple[AttributeValue, ...]:
		"""
		Find the attribute values matching every given criterion.

		An attribute value for ``others`` or ``all`` matches a target, if it covers the target: the declarative region
		containing the attribute specification declares the target, and for ``others``, no other attribute specification of
		this attribute in the region names the target.

		:param attribute:   Optional, the name of the attribute. Default: ``None``, all attributes.
		:param target:      Optional, the name of the entity. Default: ``None``, all named entities.
		:param entityClass: Optional, the entity class. Default: ``None``, all entity classes.
		:param region:      Optional, the declarative region containing the attribute specification. Default: ``None``, all
		                    regions.
		:returns:           A tuple containing the attribute values.
		:raises TypeError:  If parameter 'attribute' is not of type :class:`str`.
		:raises TypeError:  If parameter 'target' is not of type :class:`str`.
		:raises TypeError:  If parameter 'entityClass' is not of type :class:`~pyVHDLModel.Declaration.EntityClass`.
		:raises TypeError:  If parameter 'region' is not of type :class:`~pyVHDLModel.Regions.DeclarativeRegionMixin`.
		"""
		for parameterName, name in (
			("attribute", attribute),
			("target",    target)
		):
			if name is not None and not isinstance(name, str):
				ex = TypeError(f"Parameter '{parameterName}' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
				raise ex

		if entityClass is not None and not isinstance(entityClass, EntityClass):
			ex = TypeError("Parameter 'entityClass' is not of type 'EntityClass'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(entityClass)}'.")
			raise ex

		if region is not None and not isinstance(region, DeclarativeRegionMixin):
			ex = TypeError("Parameter 'region' is not of type 'DeclarativeRegionMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(region)}'.")
			raise ex

		values =           self._values if attribute is None else self._valuesOf.get(attribute.lower(), ())
		normalizedTarget = None if target is None else target.lower()

		return tuple(
			value for value in values
			if (entityClass is None or value._specification._entityClass is entityClass)
			and (region is None or value._region is region)
			and (normalizedTarget is None or self._Covers(value, normalizedTarget))
		)

	def ValueOf(
		self,
		target:      str,
		attribute:   str,
		entityClass: EntityClass = EntityClass.Signal,
		region:      Nullable[DeclarativeRegionMixin] = None
	) -> Nullable[AttributeValue]:
		"""
		Return the attribute value giving a named entity its value of an attribute.

		.. rubric:: Algorithm

		The declarative regions are searched from the given region outwards, as a name is looked up: e.g. a process, its
		architecture, then the entity. In each region:

		1. An attribute specification naming the entity is returned.
		2. If the region declares the entity, an attribute specification for ``others``, then for ``all`` is returned.
		   Otherwise, the entity has no value of the attribute. The search ends, as the entity hides others of the same
		   name further out.

		:param target:      The name of the entity.
		:param attribute:   The name of the attribute.
		:param entityClass: Optional, the entity class. Default: ``EntityClass.Signal``.
		:param region:      Optional, the declarative region to start in. Default: ``None``, every region with a value of
		                    the attribute is searched for itself, in the order of the design units. The first value is
		                    returned.
		:returns:           The attribute value, or ``None`` if the named entity has no value of the attribute.
		:raises ValueError: If parameter 'target' is None.
		:raises TypeError:  If parameter 'target' is not of type :class:`str`.
		:raises ValueError: If parameter 'attribute' is None.
		:raises TypeError:  If parameter 'attribute' is not of type :class:`str`.
		:raises ValueError: If parameter 'entityClass' is None.
		:raises TypeError:  If parameter 'entityClass' is not of type :class:`~pyVHDLModel.Declaration.EntityClass`.
		:raises TypeError:  If parameter 'region' is not of type :class:`~pyVHDLModel.Regions.DeclarativeRegionMixin`.
		"""
		for parameterName, name in (
			("target",    target),
			("attribute", attribute)
		):
			if name is None:
				raise ValueError(f"Parameter '{parameterName}' is None.")
			elif not isinstance(name, str):
				ex = TypeError(f"Parameter '{parameterName}' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
				raise ex

		if entityClass is None:
			raise ValueError("Parameter 'entityClass' is None.")
		elif not isinstance(entityClass, EntityClass):
			ex = TypeError("Parameter 'entityClass' is not of type 'EntityClass'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(entityClass)}'.")
			raise ex

		if region is not None and not isinstance(region, DeclarativeRegionMixin):
			ex = TypeError("Parameter 'region' is not of type 'DeclarativeRegionMixin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(region)}'.")
			raise ex

		normalizedTarget = target.lower()
		valuesByRegion =   {}
		for value in self._valuesOf.get(attribute.lower(), ()):
			if value._specification._entityClass is entityClass:
				if (sameRegion := valuesByRegion.get(value._region)) is None:
					valuesByRegion[value._region] = [value]
				else:
					sameRegion.append(value)

		if len(valuesByRegion) == 0:
			return None
		elif region is None:
			for current, values in valuesByRegion.items():
				if (value := self._ValueIn(values, current, normalizedTarget, entityClass)) is not None:
					return value

			return None

		current = region
		while current is not None:
			if (value := self._ValueIn(valuesByRegion.get(current, ()), current, normalizedTarget, entityClass)) is not None:
				return value
			elif self._Declares(current, normalizedTarget, entityClass):
				return None

			current = enclosingRegionOf(current)

		return None

	def _ValueIn(
		self,
		values:           list[AttributeValue] | tuple[AttributeValue, ...],
		region:           DeclarativeRegionMixin,
		normalizedTarget: str,
		entityClass:      EntityClass
	) -> Nullable[AttributeValue]:
		"""
		Return the attribute value for a named entity from those of a declarative region.

		An explicit attribute specification is tried first, then ``others``, then ``all``.

		:param values:           The region's values of the attribute for the entity class.
		:param region:           The declarative region.
		:param normalizedTarget: The normalized name of the entity.
		:param entityClass:      The entity class.
		:returns:                The attribute value, or ``None`` if the region has none for the named entity.
		"""
		for value in values:
			if value.IsExplicit and value._target._normalizedIdentifier == normalizedTarget:
				return value

		for markerType in (OthersEntityNameList, AllEntityNameList):
			for value in values:
				if isinstance(value._target, markerType) and self._Declares(region, normalizedTarget, entityClass):
					return value

		return None

	def _Covers(self, value: AttributeValue, normalizedTarget: str) -> bool:
		"""
		Check if an attribute value is for a named entity: its target is the entity, or ``others`` or ``all`` covers it.

		:param value:            The attribute value.
		:param normalizedTarget: The normalized name of the entity.
		:returns:                ``True``, if the attribute value is for the named entity.
		"""
		if value.IsExplicit:
			return value._target._normalizedIdentifier == normalizedTarget

		entityClass = value._specification._entityClass
		if not self._Declares(value._region, normalizedTarget, entityClass):
			return False
		elif isinstance(value._target, AllEntityNameList):
			return True

		return not any(
			other.IsExplicit and other._target._normalizedIdentifier == normalizedTarget
			for other in self._valuesOf[value._specification._attribute._normalizedIdentifier]
			if other._region is value._region and other._specification._entityClass is entityClass
		)

	def _Declares(self, region: DeclarativeRegionMixin, normalizedIdentifier: str, entityClass: EntityClass) -> bool:
		"""
		Check if a declarative region declares a named entity of an entity class.

		A design unit declares itself: the attributes of a design unit are specified in its own declarative part (IEEE Std
		1076-2008, 7.2). Enumeration literals and physical units are declared by their types. The named entities of a region
		are collected on the first check.

		:param region:               The declarative region.
		:param normalizedIdentifier: The normalized name of the entity.
		:param entityClass:          The entity class.
		:returns:                    ``True``, if the region declares the named entity.
		"""
		if (entities := self._entities.get(region)) is None:
			self._entities[region] = entities = set()

			declarations = [*region._Declarations(), *region._Labels()]
			if isinstance(region, DesignUnit):
				declarations.append(region)

			for declaration in declarations:
				declaredClass = self._EntityClassOf(declaration)
				entities.update((name, declaredClass) for name in normalizedDeclaredNamesOf(declaration))
				for implicit in declaration.IterateImplicitDeclarations():
					if isinstance(implicit, EnumerationLiteral):
						entities.add((implicit.NormalizedDesignator, EntityClass.Literal))
					elif isinstance(implicit, PhysicalUnit):
						entities.add((implicit._normalizedIdentifier, EntityClass.Units))

		return (normalizedIdentifier, entityClass) in entities

	@classmethod
	def _EntityClassOf(cls, declaration: ModelEntity) -> Nullable[EntityClass]:
		"""
		Return the entity class of a declaration (:attr:`_ENTITY_CLASSES`).

		:param declaration: The declaration, or a labeled statement.
		:returns:           The entity class, or ``None`` if the declaration has none, e.g. an attribute.
		"""
		for modelClass, entityClass in cls._ENTITY_CLASSES:
			if isinstance(declaration, modelClass):
				return entityClass

		return None
