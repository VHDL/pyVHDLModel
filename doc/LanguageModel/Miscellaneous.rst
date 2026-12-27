.. _VHDLMODEL/ConceptsNotDefinedByVHDL:

Concepts not defined by VHDL
############################

Some features required for a holistic language model are not defined in the VHDL
:term:`LRM` (IEEE Std. 1076). Other features are made explicitly implementation
specific to the implementer. This chapter will cover these parts.

.. contents:: Table of Content
   :local:

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Design
                         pyVHDLModel.Library
                         pyVHDLModel.Document
   :parts: 1


.. _VHDLMODEL/ConceptsNotDefinedByVHDL/Design:

Design
******

The root element in the language model is a design made out of multiple
sourcecode files (documents). Sourcecode files are compiled into libraries. Thus
a design has the two child nodes: :attr:`~pyVHDLModel.Design.Libraries`
and :attr:`~pyVHDLModel.Design.Documents`. Libraries are a :class:`dict` indexed by library name,
documents are a :class:`list`.

A primary design unit is looked up by library name and design unit name with :meth:`~pyVHDLModel.Design.GetEntity`,
:meth:`~pyVHDLModel.Design.GetPackage`, :meth:`~pyVHDLModel.Design.GetConfiguration` or
:meth:`~pyVHDLModel.Design.GetContext`, as VHDL references a design unit by a selected name (``lib.ent``). The lookup is
case-insensitive. Unlike :meth:`~pyVHDLModel.Design.GetLibrary`, these methods create nothing: a missing library raises
:exc:`~pyVHDLModel.Exception.LibraryNotFoundError`, a missing design unit raises a kind-specific error derived from
:exc:`~pyVHDLModel.Exception.DesignUnitNotFoundError` (e.g. :exc:`~pyVHDLModel.Exception.EntityNotFoundError`).

:meth:`~pyVHDLModel.Design.SearchEntity`, :meth:`~pyVHDLModel.Design.SearchPackage`,
:meth:`~pyVHDLModel.Design.SearchConfiguration` and :meth:`~pyVHDLModel.Design.SearchContext` return all design units of
that kind and name from all libraries as a :class:`tuple`. Each design unit references its library by
:attr:`~pyVHDLModel.DesignUnit.DesignUnit.Library`.

**Condensed definition of class** :class:`~pyVHDLModel.Design`:

.. condensed-class:: pyVHDLModel.Design


.. _VHDLMODEL/ConceptsNotDefinedByVHDL/Library:

Library
*******

A library contains multiple *design units*, indexed by kind and normalized identifier: the primary units
(:attr:`~pyVHDLModel.Library.Contexts`, :attr:`~pyVHDLModel.Library.Configurations`,
:attr:`~pyVHDLModel.Library.Entities`, :attr:`~pyVHDLModel.Library.Packages`, which includes package instantiations)
and the secondary units (:attr:`~pyVHDLModel.Library.Architectures`, indexed by entity, then by architecture, and
:attr:`~pyVHDLModel.Library.PackageBodies`). :meth:`~pyVHDLModel.Library.IterateDesignUnits` iterates them, optionally
filtered by :class:`~pyVHDLModel.DesignUnitKind`.

**Condensed definition of class** :class:`~pyVHDLModel.Library`:

.. condensed-class:: pyVHDLModel.Library


.. _VHDLMODEL/ConceptsNotDefinedByVHDL/Document:

Document
********

A source file (document) contains multiple *design units*. Each design unit
listed in a sourcecode file is a *primary* or *secondary* design unit like:
``configuration``, ``entity``, ``architecture``, ``package``, ``package body``
or ``context``.

Design unit may be preceded by a context made of ``library``, ``use`` and
``context`` statements. These statements are not directly visible in the
:class:`~pyVHDLModel.Document` object, because design unit contexts are consumed by the design
units. See the properties :attr:`~pyVHDLModel.DesignUnit.DesignUnit.LibraryReferences`,
:attr:`~pyVHDLModel.DesignUnit.DesignUnit.PackageReferences` and
:attr:`~pyVHDLModel.DesignUnit.DesignUnit.ContextReferences` of each design unit to investigate the consumed contexts.

**Condensed definition of class** :class:`~pyVHDLModel.Document`:

.. condensed-class:: pyVHDLModel.Document
