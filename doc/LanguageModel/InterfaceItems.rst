.. _VHDLMODEL/InterfaceItems:

Interface Items
###############

Interface items are used in generic, port and parameter declarations.

.. contents:: Table of Content
   :local:

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Interface.GenericConstantInterfaceItem
                         pyVHDLModel.Interface.GenericTypeInterfaceItem
                         pyVHDLModel.Interface.GenericProcedureInterfaceItem
                         pyVHDLModel.Interface.GenericFunctionInterfaceItem
                         pyVHDLModel.Interface.GenericPackageInterfaceItem
                         pyVHDLModel.Interface.PortSimpleSignalInterfaceItem
                         pyVHDLModel.Interface.PortRecordViewSignalInterfaceItem
                         pyVHDLModel.Interface.PortArrayViewSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterConstantInterfaceItem
                         pyVHDLModel.Interface.ParameterVariableInterfaceItem
                         pyVHDLModel.Interface.ParameterSimpleSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterRecordViewSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterArrayViewSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterFileInterfaceItem
   :parts: 1


.. _VHDLMODEL/InterfaceItems/GenericInterfaceItems:

Generic Interface Items
***********************

All items of a generic clause derive from :class:`~pyVHDLModel.Interface.GenericInterfaceItemMixin`. Generic procedures
and functions also derive from :class:`~pyVHDLModel.Interface.GenericSubprogramInterfaceItemMixin`.

.. _VHDLMODEL/InterfaceItems/GenericInterfaceItems/GenericConstantInterfaceItem:

GenericConstantInterfaceItem
============================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.GenericConstantInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.GenericConstantInterfaceItem


.. _VHDLMODEL/InterfaceItems/GenericInterfaceItems/GenericTypeInterfaceItem:

GenericTypeInterfaceItem
========================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.GenericTypeInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.GenericTypeInterfaceItem


.. _VHDLMODEL/InterfaceItems/GenericInterfaceItems/GenericProcedureInterfaceItem:

GenericProcedureInterfaceItem
=============================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.GenericProcedureInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.GenericProcedureInterfaceItem


.. _VHDLMODEL/InterfaceItems/GenericInterfaceItems/GenericFunctionInterfaceItem:

GenericFunctionInterfaceItem
============================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.GenericFunctionInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.GenericFunctionInterfaceItem


.. _VHDLMODEL/InterfaceItems/GenericInterfaceItems/GenericPackageInterfaceItem:

GenericPackageInterfaceItem
===========================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.GenericPackageInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.GenericPackageInterfaceItem


.. _VHDLMODEL/InterfaceItems/PortInterfaceItems:

Port Interface Items
********************

.. _VHDLMODEL/InterfaceItems/PortInterfaceItems/PortSignalInterfaceItem:

PortSignalInterfaceItem
=======================

``PortSignalInterfaceItem`` is an abstract base-class for :class:`~pyVHDLModel.Interface.PortSimpleSignalInterfaceItem`
(``port (p : in bit);``) and :class:`~pyVHDLModel.Interface.PortViewSignalInterfaceItem` (``port (p : view MyView);``,
VHDL-2019 mode views) - see below. It is not meant to be instantiated directly.

.. _VHDLMODEL/InterfaceItems/PortInterfaceItems/PortSimpleSignalInterfaceItem:

PortSimpleSignalInterfaceItem
=============================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.PortSimpleSignalInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.PortSimpleSignalInterfaceItem


.. _VHDLMODEL/InterfaceItems/PortInterfaceItems/PortViewSignalInterfaceItem:

PortViewSignalInterfaceItem
===========================

A port declared with a mode view (VHDL-2019, IEEE Std 1076-2019, 6.5.2) names a mode view instead of a mode
(:data:`~pyVHDLModel.Interface.ModeViewIndicationMixin.ModeViewIndication`, a
:class:`~pyVHDLModel.Symbol.ModeViewSymbol`). ``PortViewSignalInterfaceItem`` is an abstract base-class; the mode view
indication is shared with signal parameters (:class:`~pyVHDLModel.Interface.ModeViewIndicationMixin`):

* :class:`~pyVHDLModel.Interface.PortRecordViewSignalInterfaceItem`: a record mode view indication ``view V`` applies
  the mode view to the port.
* :class:`~pyVHDLModel.Interface.PortArrayViewSignalInterfaceItem`: an array mode view indication ``view (V)`` applies
  it to each element of the port.

The subtype indication after ``of`` is the port's subtype (:data:`~pyVHDLModel.Object.Obj.Subtype`). It's required for
an array mode view indication and optional for a record mode view indication: without, it is ``None`` and the subtype is
the one of the mode view.

.. code-block:: VHDL

   port (
     link  : view master;                    -- record mode view indication
     slave : view master'converse of bus_t;  -- the converse mode view, with a subtype indication
     links : view (master) of bus_vector     -- array mode view indication
   );

The analysis resolves the mode view name (:ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks/ModeViews`).

**Condensed definition of class** :class:`~pyVHDLModel.Interface.PortRecordViewSignalInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.PortRecordViewSignalInterfaceItem

**Condensed definition of class** :class:`~pyVHDLModel.Interface.PortArrayViewSignalInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.PortArrayViewSignalInterfaceItem


.. _VHDLMODEL/InterfaceItems/ParameterInterfaceItems:

Parameter Interface Items
*************************

.. _VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterConstantInterfaceItem:

ParameterConstantInterfaceItem
==============================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ParameterConstantInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.ParameterConstantInterfaceItem


.. _VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterVariableInterfaceItem:

ParameterVariableInterfaceItem
==============================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ParameterVariableInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.ParameterVariableInterfaceItem


.. _VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterSignalInterfaceItem:

ParameterSignalInterfaceItem
============================

``ParameterSignalInterfaceItem`` is an abstract base-class for
:class:`~pyVHDLModel.Interface.ParameterSimpleSignalInterfaceItem` (``procedure p(signal s : in bit);``) and
:class:`~pyVHDLModel.Interface.ParameterViewSignalInterfaceItem` (``procedure p(signal s : view MyView);``, VHDL-2019
mode views) - see below. It is not meant to be instantiated directly.

.. _VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterSimpleSignalInterfaceItem:

ParameterSimpleSignalInterfaceItem
==================================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ParameterSimpleSignalInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.ParameterSimpleSignalInterfaceItem


.. _VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterViewSignalInterfaceItem:

ParameterViewSignalInterfaceItem
================================

A signal parameter declared with a mode view (VHDL-2019) has the mode view indication of a port
(:ref:`VHDLMODEL/InterfaceItems/PortInterfaceItems/PortViewSignalInterfaceItem`): ``ParameterViewSignalInterfaceItem``
is an abstract base-class of
:class:`~pyVHDLModel.Interface.ParameterRecordViewSignalInterfaceItem` (``procedure p(signal link : view master);``) and
:class:`~pyVHDLModel.Interface.ParameterArrayViewSignalInterfaceItem`
(``procedure p(signal links : view (master) of bus_vector);``).

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ParameterRecordViewSignalInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.ParameterRecordViewSignalInterfaceItem

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ParameterArrayViewSignalInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.ParameterArrayViewSignalInterfaceItem


.. _VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterFileInterfaceItem:

ParameterFileInterfaceItem
==========================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ParameterFileInterfaceItem`:

.. condensed-class:: pyVHDLModel.Interface.ParameterFileInterfaceItem


.. _VHDLMODEL/InterfaceItems/ModeViews:

Mode Views
**********

A mode view declaration (VHDL-2019, IEEE Std 1076-2019, 6.5.2) assigns a mode to each element of a record type: a
:class:`~pyVHDLModel.Interface.SimpleModeViewElement` names a mode (``in``, ``out``, ``inout`` or ``buffer``), a
:class:`~pyVHDLModel.Interface.CompositeModeViewElement` names a mode view: for a record element
(:class:`~pyVHDLModel.Interface.RecordModeViewElement`, ``view V``) or for each element of an array element
(:class:`~pyVHDLModel.Interface.ArrayModeViewElement`, ``view (V)``). Ports and signal parameters use a mode view
(:ref:`VHDLMODEL/InterfaceItems/PortInterfaceItems/PortViewSignalInterfaceItem`). The converse ``V'converse`` (16.2.8)
of a mode view assigns the converse mode (:attr:`Mode.Converse <pyVHDLModel.Base.Mode.Converse>`) to each element: it is
an implicit, anonymous mode view (:class:`~pyVHDLModel.Interface.ConverseModeView`), which
:meth:`~pyVHDLModel.Interface.ModeViewMixin.Converse` creates anew on every call, with its elements built once; its
parent is the mode view it was created from, a mode view declaration or another converse. An alias may name a mode view
or a converse of it. Both kinds of mode views share the interface of :class:`~pyVHDLModel.Interface.ModeViewMixin`: the
elements, the subtype, the mode view declaration behind the mode view and the depth below it, which counts the
applications of ``'converse``. Mode views are equal, if they have the same mode view declaration and the same direction,
the parity of the depth: ``V'converse'converse`` equals ``V``, two converses of ``V`` are equal.

.. code-block:: VHDL

   view Differential_OutView of Differential_Interface is
     P, N : out;
   end view;
   alias Differential_InView is Differential_OutView'converse;

   view Lane_TransmitterView of Lane_Interface is
     TX : view Differential_OutView;
     RX : view (Differential_InView);
   end view;

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Interface.ModeViewDeclaration
                         pyVHDLModel.Interface.ConverseModeView
                         pyVHDLModel.Interface.SimpleModeViewElement
                         pyVHDLModel.Interface.RecordModeViewElement
                         pyVHDLModel.Interface.ArrayModeViewElement
   :parts: 1

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ModeViewMixin`:

.. condensed-class:: pyVHDLModel.Interface.ModeViewMixin

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ModeViewDeclaration`:

.. condensed-class:: pyVHDLModel.Interface.ModeViewDeclaration

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ConverseModeView`:

.. condensed-class:: pyVHDLModel.Interface.ConverseModeView

**Condensed definition of class** :class:`~pyVHDLModel.Interface.CompositeModeViewElement`:

.. condensed-class:: pyVHDLModel.Interface.CompositeModeViewElement

**Condensed definition of class** :class:`~pyVHDLModel.Interface.ModeViewIndicationMixin`:

.. condensed-class:: pyVHDLModel.Interface.ModeViewIndicationMixin


.. _VHDLMODEL/InterfaceItems/SingleDeclarations:

Single Declarations
*******************

An interface item may declare several identifiers sharing one specification (``a, b : in bit``). IEEE Std 1076 defines
it as equivalent to a sequence of single declarations, one per identifier, in list order. The iterators
:meth:`~pyVHDLModel.Regions.WithGenericsMixin.IterateSingleGenericDeclarations`,
:meth:`~pyVHDLModel.Regions.WithPortsMixin.IterateSinglePortDeclarations` and
:meth:`~pyVHDLModel.Regions.WithParametersMixin.IterateSingleParameterDeclarations` yield one single declaration per
identifier. A generic type, subprogram or package declares exactly one identifier and is yielded itself.

A single declaration has its own identifier and its position in the identifier list. Its parent is the declaration;
the subtype, mode, default expression, mode view indication and documentation are those of the declaration. An
interface item creates its single declarations on first access of
:data:`~pyVHDLModel.Interface.WithSingleDeclarationsMixin.SingleDeclarations` and keeps them. They aren't part of the
model's declarations, so the model keeps the declaration as written.

.. code-block:: Python

   for port in entity.IterateSinglePortDeclarations():
     print(f"{port.Identifier} : {port.Mode} {port.Subtype}")

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Interface.SingleGenericConstantDeclaration
                         pyVHDLModel.Interface.SinglePortSimpleSignalDeclaration
                         pyVHDLModel.Interface.SinglePortRecordViewSignalDeclaration
                         pyVHDLModel.Interface.SinglePortArrayViewSignalDeclaration
                         pyVHDLModel.Interface.SingleParameterConstantDeclaration
                         pyVHDLModel.Interface.SingleParameterVariableDeclaration
                         pyVHDLModel.Interface.SingleParameterSimpleSignalDeclaration
                         pyVHDLModel.Interface.SingleParameterRecordViewSignalDeclaration
                         pyVHDLModel.Interface.SingleParameterArrayViewSignalDeclaration
                         pyVHDLModel.Interface.SingleParameterFileDeclaration
   :parts: 1

**Condensed definition of class** :class:`~pyVHDLModel.Interface.SingleDeclarationMixin`:

.. condensed-class:: pyVHDLModel.Interface.SingleDeclarationMixin


.. _VHDLMODEL/InterfaceItems/SplittingADeclaration:

Splitting a Declaration
***********************

:meth:`~pyVHDLModel.Base.MultipleNamedEntityMixin.Split` turns a declaration with an identifier list into one
declaration per identifier: ``port (a, b : in bit);`` becomes ``port (a : in bit; b : in bit);``. It is available for
interface items, object declarations, record element declarations and mode view elements. The declaration keeps its
first identifier. For every other identifier, a new declaration of the same class is created by ``Copy()``, with its
own copy of the subtype indication and of the default expression.

For a declaration without a parent, ``Split()`` returns the new declarations without a parent; the caller places them.
For a declaration in a language construct, ``Split()`` calls the construct's mutator, which can also be called
directly. It inserts the new declarations right after the declaration; the namespace of an indexed declarative region
refers to them:

* :meth:`~pyVHDLModel.Regions.DeclarativePartMixin.SplitDeclaredItem` for a declared item,
* :meth:`~pyVHDLModel.Regions.WithGenericsMixin.SplitGenericItem`,
  :meth:`~pyVHDLModel.Regions.WithPortsMixin.SplitPortItem` and
  :meth:`~pyVHDLModel.Regions.WithParametersMixin.SplitParameterItem` for an interface item,
* :meth:`RecordType.SplitElement <pyVHDLModel.Type.RecordType.SplitElement>` and
  :meth:`ModeViewDeclaration.SplitElement <pyVHDLModel.Interface.ModeViewDeclaration.SplitElement>` for an element.

.. code-block:: Python

   for port in list(entity.PortItems):
     entity.SplitPortItem(port)
