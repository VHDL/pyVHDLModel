.. _VHDLMODEL/Enumerations:

Enumerations
############

The language model contains some enumerations to express a *kind* of a models
entity. These are not enumerated types defined by VHDL itself, like ``boolean``.

.. contents:: Table of Content
   :local:


.. _VHDLMODEL/Enumerations/Direction:

Direction
*********

Ranges and slices have an ascending (``To``) or descending (``DownTo``) direction.

**Condensed definition of class** :class:`~pyVHDLModel.Base.Direction`:

.. condensed-class:: pyVHDLModel.Base.Direction


.. _VHDLMODEL/Enumerations/Mode:

Mode
****

A *mode* describes the direction of data exchange e.g. for entity ports or subprogram parameters.
In addition to the modes defined by VHDL (``In``, ``Out``, ``InOut``, ``Buffer`` and ``Linkage``), ``Default``
is a placeholder for omitted modes. The mode is then determined from the context.

:attr:`~pyVHDLModel.Base.Mode.Converse` is the mode the attribute ``'converse`` of a mode view (VHDL-2019) assigns to
an element of this mode: ``in`` and ``out`` swap, ``buffer`` becomes ``in``, ``inout`` stays (IEEE Std 1076-2019,
16.2.8).

**Condensed definition of class** :class:`~pyVHDLModel.Base.Mode`:

.. condensed-class:: pyVHDLModel.Base.Mode


.. _VHDLMODEL/Enumerations/ForceMode:

Force Mode
**********

A force or release assignment may name a *force mode*: ``In`` for an effective-value force or release, ``Out`` for a
driving-value force or release. Without a force mode, the assignment holds ``None`` and the default force mode follows
from the target.

**Condensed definition of class** :class:`~pyVHDLModel.Base.ForceMode`:

.. condensed-class:: pyVHDLModel.Base.ForceMode


.. _VHDLMODEL/Enumerations/ObjectClass:

Object Class
************

In addition to the 4 object classes defined by VHDL (`Constant`, `Variable`,
`Signal` and `File`), `Default` is used when no object class is defined. In
such a case, the object class is determined from the context.

**Condensed definition of class** :class:`~pyVHDLModel.ObjectClass`:

.. condensed-class:: pyVHDLModel.ObjectClass
