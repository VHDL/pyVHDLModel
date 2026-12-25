.. _VHDLMODEL/DesignUnits:

Design Units
############

A VHDL design (see :ref:`VHDLMODEL/ConceptsNotDefinedByVHDL/Design`) is assembled from *design units*. VHDL
distinguishes between *primary* and *secondary* design units.

.. contents:: Table of Content
   :local:

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.DesignUnit.Architecture
                         pyVHDLModel.DesignUnit.Context
                         pyVHDLModel.DesignUnit.Configuration
                         pyVHDLModel.DesignUnit.Entity
                         pyVHDLModel.DesignUnit.Package
                         pyVHDLModel.DesignUnit.PackageBody
   :parts: 1

.. _VHDLMODEL/DesignUnits/PrimaryUnits:

Primary Units
*************

.. _VHDLMODEL/DesignUnits/PrimaryUnits/Context:

Context
=======

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Context`:

.. condensed-class:: pyVHDLModel.DesignUnit.Context


.. _VHDLMODEL/DesignUnits/PrimaryUnits/Configuration:

Configuration
=============

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Configuration`:

.. condensed-class:: pyVHDLModel.DesignUnit.Configuration


.. _VHDLMODEL/DesignUnits/PrimaryUnits/Entity:

Entity
======

An ``Entity`` represents a VHDL entity declaration. Libraries and package
references declared ahead an entity are consumed by that entity and made
available as lists. An entities also provides lists of generic and port items.
The list of declared items (e.g. objects) also contains defined items (e.g.
types). An entity's list of statements is called body items.

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Entity`:

.. condensed-class:: pyVHDLModel.DesignUnit.Entity


.. _VHDLMODEL/DesignUnits/PrimaryUnits/Package:

Package
=======

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Package`:

.. condensed-class:: pyVHDLModel.DesignUnit.Package


.. _VHDLMODEL/DesignUnits/SecondaryUnits:

Secondary Units
***************

.. _VHDLMODEL/DesignUnits/SecondaryUnits/Architecture:

Architecture
============

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.Architecture`:

.. condensed-class:: pyVHDLModel.DesignUnit.Architecture


.. _VHDLMODEL/DesignUnits/SecondaryUnits/PackageBody:

Package Body
============

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.DesignUnit.PackageBody`:

.. condensed-class:: pyVHDLModel.DesignUnit.PackageBody
