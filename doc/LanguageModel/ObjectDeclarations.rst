.. _VHDLMODEL/ObjectDeclarations:

Object Declarations
###################

.. contents:: Table of Content
   :local:

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Object.Constant
                         pyVHDLModel.Object.DeferredConstant
                         pyVHDLModel.Interface.GenericConstantInterfaceItem
                         pyVHDLModel.Interface.ParameterConstantInterfaceItem
                         pyVHDLModel.Object.Variable
                         pyVHDLModel.Object.SharedVariable
                         pyVHDLModel.Interface.ParameterVariableInterfaceItem
                         pyVHDLModel.Object.Signal
                         pyVHDLModel.Interface.PortSimpleSignalInterfaceItem
                         pyVHDLModel.Interface.PortRecordViewSignalInterfaceItem
                         pyVHDLModel.Interface.PortArrayViewSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterSimpleSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterRecordViewSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterArrayViewSignalInterfaceItem
                         pyVHDLModel.Object.File
                         pyVHDLModel.Interface.ParameterFileInterfaceItem
   :parts: 1



.. _VHDLMODEL/ObjectDeclarations/Constants:

Constants
*********

VHDL defines regular constants as an object. In addition, deferred constants are
supported in package declarations. Often generics to e.g. packages or entities
are constants. Also most *in* parameters to subprograms are constants.

.. inheritance-diagram:: pyVHDLModel.Object.Constant
                         pyVHDLModel.Object.DeferredConstant
                         pyVHDLModel.Interface.GenericConstantInterfaceItem
                         pyVHDLModel.Interface.ParameterConstantInterfaceItem
   :parts: 1



.. _VHDLMODEL/ObjectDeclarations/Constants/Constant:

Constant
========

A constant represents immutable data. Its value is assigned by a default expression. A constant declared in a package
without value is a deferred constant, see :ref:`VHDLMODEL/ObjectDeclarations/Constants/DeferredConstant` in next
section.


**Condensed definition of class** :class:`~pyVHDLModel.Object.Constant`:

.. condensed-class:: pyVHDLModel.Object.Constant


.. _VHDLMODEL/ObjectDeclarations/Constants/DeferredConstant:

Deferred Constant
=================

A deferred constant (``constant BITS : positive;``, IEEE Std 1076-2008, 4.8) is declared in a package without value;
the full constant declaration of the same name in the package body completes it. The analysis links it to the full
declaration (:attr:`~pyVHDLModel.Object.DeferredConstant.ConstantReference`, by
:meth:`~pyVHDLModel.Library.LinkDeferredConstants`).

**Condensed definition of class** :class:`~pyVHDLModel.Object.DeferredConstant`:

.. condensed-class:: pyVHDLModel.Object.DeferredConstant


.. _VHDLMODEL/ObjectDeclarations/Constants/GenericConstant:

Generic Constant
================

A generic without object class or a generic constant is a *regular* constant.

.. seealso::

   See :ref:`VHDLMODEL/InterfaceItems/GenericInterfaceItems/GenericConstantInterfaceItem` for details.

.. _VHDLMODEL/ObjectDeclarations/Constants/ConstantAsParameter:

Constant as Parameter
=====================

A subprogram parameter without object class of mode *in* or a parameter constant is a *regular* constant.

.. seealso::

   See :ref:`VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterConstantInterfaceItem` for details.



.. _VHDLMODEL/ObjectDeclarations/Variables:

Variables
*********

.. inheritance-diagram:: pyVHDLModel.Object.Variable
                         pyVHDLModel.Object.SharedVariable
                         pyVHDLModel.Interface.ParameterVariableInterfaceItem
   :parts: 1

.. _VHDLMODEL/ObjectDeclarations/Variables/Variable:

Variable
========

A variable represents mutable data in sequential regions. Assignments to
variables have no delay. The initial value can be assigned via a default
expression.

**Condensed definition of class** :class:`~pyVHDLModel.Object.Variable`:

.. condensed-class:: pyVHDLModel.Object.Variable


.. _VHDLMODEL/ObjectDeclarations/Variables/VariableAsParameter:

Variable as Parameter
=====================

A subprogram parameter without object class of mode *out* or a parameter variable is a *regular* variable.

.. seealso::

   See :ref:`VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterVariableInterfaceItem` for details.


.. _VHDLMODEL/ObjectDeclarations/SharedVariable:

Shared Variable
***************

A shared variable (``shared variable counter : counter_t;``, IEEE Std 1076-2008, 6.4.2.4) is a variable declared in a
concurrent region, e.g. an architecture or a package; VHDL requires a protected type as its subtype. Unlike
:class:`~pyVHDLModel.Object.Variable`, it has no default expression.

**Condensed definition of class** :class:`~pyVHDLModel.Object.SharedVariable`:

.. condensed-class:: pyVHDLModel.Object.SharedVariable


.. _VHDLMODEL/ObjectDeclarations/Signals:

Signals
*******

.. inheritance-diagram:: pyVHDLModel.Object.Signal
                         pyVHDLModel.Interface.PortSimpleSignalInterfaceItem
                         pyVHDLModel.Interface.PortRecordViewSignalInterfaceItem
                         pyVHDLModel.Interface.PortArrayViewSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterSimpleSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterRecordViewSignalInterfaceItem
                         pyVHDLModel.Interface.ParameterArrayViewSignalInterfaceItem
   :parts: 1

.. _VHDLMODEL/ObjectDeclarations/Signals/Signal:

Signal
======

A signal represents mutable data in concurrent regions. Assignments to signals
are delayed until next wait statement is executed. The initial value can be
assigned via a default expression.

**Condensed definition of class** :class:`~pyVHDLModel.Object.Signal`:

.. condensed-class:: pyVHDLModel.Object.Signal


.. _VHDLMODEL/ObjectDeclarations/Signals/SignalAsPort:

Signal as Port
==============

A port signal is a *regular* signal.

.. seealso::

   See :ref:`VHDLMODEL/InterfaceItems/PortInterfaceItems/PortSignalInterfaceItem` for details.

.. _VHDLMODEL/ObjectDeclarations/Signals/SignalAsParameter:

Signal as Parameter
===================

A parameter signal is a *regular* signal.

.. seealso::

   See :ref:`VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterSignalInterfaceItem` for details.

.. _VHDLMODEL/ObjectDeclarations/Files:

Files
*****

.. inheritance-diagram:: pyVHDLModel.Object.File
                         pyVHDLModel.Interface.ParameterFileInterfaceItem
   :parts: 1

.. _VHDLMODEL/ObjectDeclarations/Files/File:

File
====

A file declaration (IEEE Std 1076-2008, 6.4.2.5) declares a file object of a file type. It may open the file: the
file open information names the file open kind (:attr:`~pyVHDLModel.Object.File.OpenKind`, optional) and the logical
name (:attr:`~pyVHDLModel.Object.File.LogicalName`); both are ``None`` without file open information.

.. code-block:: VHDL

   file input : text open read_mode is "STD_INPUT";

**Condensed definition of class** :class:`~pyVHDLModel.Object.File`:

.. condensed-class:: pyVHDLModel.Object.File


.. _VHDLMODEL/ObjectDeclarations/Files/FileAsParameter:

File as Parameter
=================

A parameter file is a *regular* file.

.. seealso::

   See :ref:`VHDLMODEL/InterfaceItems/ParameterInterfaceItems/ParameterFileInterfaceItem` for details.
