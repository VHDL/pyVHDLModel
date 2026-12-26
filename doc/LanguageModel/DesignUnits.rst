.. _VHDLMODEL/DesignUnits:

Design Units
############

A VHDL design (see :ref:`VHDLMODEL/ConceptsNotDefinedByVHDL/Design`) is assembled from *design units*. VHDL
distinguishes between *primary* (:class:`~pyVHDLModel.DesignUnit.PrimaryUnit`) and *secondary*
(:class:`~pyVHDLModel.DesignUnit.SecondaryUnit`) design units.

A design unit consumes the context clause preceding it: :attr:`~pyVHDLModel.DesignUnit.DesignUnit.ContextItems` holds
its library clauses, use clauses and context references in source order, the properties
:attr:`~pyVHDLModel.DesignUnit.DesignUnit.LibraryReferences`,
:attr:`~pyVHDLModel.DesignUnit.DesignUnit.PackageReferences` and
:attr:`~pyVHDLModel.DesignUnit.DesignUnit.ContextReferences` hold them by kind. The analysis links them to the
libraries, packages and contexts they name (:ref:`ANALYZE`).

.. contents:: Table of Content
   :local:

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.DesignUnit.Architecture
                         pyVHDLModel.DesignUnit.Context
                         pyVHDLModel.DesignUnit.Configuration
                         pyVHDLModel.DesignUnit.Entity
                         pyVHDLModel.DesignUnit.Package
                         pyVHDLModel.DesignUnit.PackageBody
                         pyVHDLModel.Instantiation.PackageInstantiation
   :parts: 1

.. _VHDLMODEL/DesignUnits/PrimaryUnits:

Primary Units
*************

.. _VHDLMODEL/DesignUnits/PrimaryUnits/Context:

Context
=======

A context declaration (``context ctx is ... end context;``, IEEE Std 1076-2008, 13.3) groups library clauses, use
clauses and context references under a name. A context reference (``context work.ctx;``) of another design unit names
it; the analysis links the context's items like the context clause of a design unit
(:meth:`~pyVHDLModel.Design.LinkContexts`).

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Context`:

.. condensed-class:: pyVHDLModel.DesignUnit.Context


.. _VHDLMODEL/DesignUnits/PrimaryUnits/Configuration:

Configuration
=============

A configuration declaration (IEEE Std 1076-2008, 3.4) names the entity it configures
(:attr:`~pyVHDLModel.DesignUnit.Configuration.Entity`, an :class:`~pyVHDLModel.Symbol.EntitySymbol`) and holds the
block configuration of one of its architectures (:attr:`~pyVHDLModel.DesignUnit.Configuration.BlockConfiguration`). A
:class:`~pyVHDLModel.Configuration.BlockConfiguration` names its block - an architecture, a block statement or a
generate body - and contains nested block configurations and component configurations
(:class:`~pyVHDLModel.Configuration.ComponentConfiguration`): an instantiation list, the component name and a binding
indication (:class:`~pyVHDLModel.Configuration.BindingIndication`).

.. code-block:: VHDL

   configuration cfg of counter is
     for rtl                                 -- block configuration
       for U1 : comp                         -- component configuration
         use entity work.sub(behav);         -- binding indication
       end for;
     end for;
   end configuration;

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Configuration`:

.. condensed-class:: pyVHDLModel.DesignUnit.Configuration


.. _VHDLMODEL/DesignUnits/PrimaryUnits/Entity:

Entity
======

An entity declaration (IEEE Std 1076-2008, 3.2) has a generic clause
(:attr:`~pyVHDLModel.Regions.WithGenericsMixin.GenericItems`), a port clause
(:attr:`~pyVHDLModel.Regions.WithPortsMixin.PortItems`), declared items
(:attr:`~pyVHDLModel.Regions.ConcurrentDeclarationRegionMixin.DeclaredItems`, e.g. objects, types and subprograms) and
statements (:attr:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.Statements`). The analysis adds the architectures
of the entity (:attr:`~pyVHDLModel.DesignUnit.Entity.Architectures`, indexed by normalized identifier). An entity and
its architectures share one declarative region (:term:`declarative region`).

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Entity`:

.. condensed-class:: pyVHDLModel.DesignUnit.Entity


.. _VHDLMODEL/DesignUnits/PrimaryUnits/Package:

Package
=======

A package declaration (IEEE Std 1076-2008, 4.7) has declared items
(:attr:`~pyVHDLModel.DesignUnit.Package.DeclaredItems`) and, if it's a generic package,
a generic clause (:attr:`~pyVHDLModel.Regions.WithGenericsMixin.GenericItems`). Its declarative part admits
subprogram declarations, but no subprogram bodies (:ref:`VHDLMODEL/SubprogramDeclarations/DeclarationsAndBodies`):
:meth:`~pyVHDLModel.Regions.DeclarativePartMixin.AddDeclaredItem` raises :exc:`TypeError` for a body.
Deferred constants and component declarations are also available by name
(:attr:`~pyVHDLModel.DesignUnit.Package.DeferredConstants`, :attr:`~pyVHDLModel.DesignUnit.Package.Components`). The
analysis links the package body (:attr:`~pyVHDLModel.DesignUnit.Package.PackageBody`, ``None`` without one); a package
and its body share one declarative region.

A package declared in a declarative region, e.g. in an architecture, is a local package: its namespace is connected to
the namespace of the enclosing region (IEEE Std 1076-2008, 12.1). The predefined packages of the libraries ``std`` and
``ieee`` are packages too (:class:`~pyVHDLModel.Predefined.PredefinedPackage`).

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Package`:

.. condensed-class:: pyVHDLModel.DesignUnit.Package


.. _VHDLMODEL/DesignUnits/PrimaryUnits/PackageInstantiation:

Package Instantiation
=====================

A package instantiation (``package p is new gp generic map (N => 1);``, IEEE Std 1076-2008, 4.9) is a package
(:class:`~pyVHDLModel.DesignUnit.Package`), as a primary unit or declared in a declarative part. It names the
uninstantiated package (:attr:`~pyVHDLModel.Instantiation.PackageInstantiation.PackageReference`) and holds the generic
map aspect. The analysis associates the actuals with the generics of the uninstantiated package
(:attr:`~pyVHDLModel.Instantiation.PackageInstantiation.Actuals`) and copies the declarations depending on a generic
(:attr:`~pyVHDLModel.Instantiation.PackageInstantiation.Copies`, see
:ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks/GenericCopies`).

**Condensed definition of class** :class:`~pyVHDLModel.Instantiation.PackageInstantiation`:

.. condensed-class:: pyVHDLModel.Instantiation.PackageInstantiation


.. _VHDLMODEL/DesignUnits/SecondaryUnits:

Secondary Units
***************

.. _VHDLMODEL/DesignUnits/SecondaryUnits/Architecture:

Architecture
============

An architecture body (IEEE Std 1076-2008, 3.3) names the entity it implements
(:attr:`~pyVHDLModel.DesignUnit.Architecture.Entity`, an :class:`~pyVHDLModel.Symbol.EntitySymbol`, which the analysis
links to the entity) and has declared items
(:attr:`~pyVHDLModel.Regions.ConcurrentDeclarationRegionMixin.DeclaredItems`) and concurrent statements
(:attr:`~pyVHDLModel.Concurrent.ConcurrentStatementsMixin.Statements`).

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Architecture`:

.. condensed-class:: pyVHDLModel.DesignUnit.Architecture


.. _VHDLMODEL/DesignUnits/SecondaryUnits/PackageBody:

Package Body
============

A package body (IEEE Std 1076-2008, 4.8) names its package (:attr:`~pyVHDLModel.DesignUnit.PackageBody.Package`, a
:class:`~pyVHDLModel.Symbol.PackageSymbol`, which the analysis links to the package declaration) and has declared items
(:attr:`~pyVHDLModel.DesignUnit.PackageBody.DeclaredItems`), including subprogram bodies and the full declarations of
deferred constants.

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.PackageBody`:

.. condensed-class:: pyVHDLModel.DesignUnit.PackageBody

