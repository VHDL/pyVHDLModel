.. _VHDLMODEL/SubprogramDeclarations:

Subprogram Declarations
#######################

.. contents:: Table of Content
   :local:

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Subprogram.ProcedureDeclaration
                         pyVHDLModel.Subprogram.ProcedureBody
                         pyVHDLModel.Subprogram.ProcedureMethod
                         pyVHDLModel.Subprogram.ProcedureMethodBody
                         pyVHDLModel.Instantiation.ProcedureInstantiation
                         pyVHDLModel.Interface.GenericProcedureInterfaceItem
                         pyVHDLModel.Subprogram.FunctionDeclaration
                         pyVHDLModel.Subprogram.FunctionBody
                         pyVHDLModel.Subprogram.FunctionMethod
                         pyVHDLModel.Subprogram.FunctionMethodBody
                         pyVHDLModel.Subprogram.OperatorDeclaration
                         pyVHDLModel.Subprogram.OperatorBody
                         pyVHDLModel.Instantiation.FunctionInstantiation
                         pyVHDLModel.Interface.GenericFunctionInterfaceItem
   :parts: 1


.. _VHDLMODEL/SubprogramDeclarations/DeclarationsAndBodies:

Declarations and Bodies
***********************

:class:`~pyVHDLModel.Subprogram.Subprogram`, :class:`~pyVHDLModel.Subprogram.Procedure`,
:class:`~pyVHDLModel.Subprogram.Function` and :class:`~pyVHDLModel.Subprogram.Operator` are abstract: they hold the
subprogram specification (IEEE Std 1076-2008, 4.2) - the designator, the generics, the parameters, a function's return
type and purity - and the signature. Derived from them are

* a subprogram declaration (:class:`~pyVHDLModel.Subprogram.SubprogramDeclarationMixin`, 4.2), e.g.
  :class:`~pyVHDLModel.Subprogram.ProcedureDeclaration`: the specification only,
* a subprogram body (:class:`~pyVHDLModel.Subprogram.SubprogramBodyMixin`, 4.3), e.g.
  :class:`~pyVHDLModel.Subprogram.ProcedureBody`: the specification with a declarative part and a statement part.

A subprogram instantiation (4.4) and an interface subprogram (6.5.4) derive from the abstract class too. Neither has a
declarative part nor statements: like a declaration, they use
:class:`~pyVHDLModel.Subprogram.SubprogramWithoutBodyMixin`. ``isinstance(x, Function)`` holds for all kinds of
functions.

A package declaration and a protected type declaration accept subprogram declarations and instantiations, but no
subprogram bodies. A package body, a protected type body, an entity, an architecture, a block, a generate statement, a
process and a subprogram body accept both. The predefined subprograms of the packages ``std`` and ``ieee`` and the
implicitly declared operations of a type are declarations.

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.Subprogram`:

.. condensed-class:: pyVHDLModel.Subprogram.Subprogram

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.SubprogramWithoutBodyMixin`:

.. condensed-class:: pyVHDLModel.Subprogram.SubprogramWithoutBodyMixin

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.SubprogramDeclarationMixin`:

.. condensed-class:: pyVHDLModel.Subprogram.SubprogramDeclarationMixin

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.SubprogramBodyMixin`:

.. condensed-class:: pyVHDLModel.Subprogram.SubprogramBodyMixin


.. _VHDLMODEL/SubprogramDeclarations/Procedures:

Procedures
**********

.. inheritance-diagram:: pyVHDLModel.Subprogram.ProcedureDeclaration
                         pyVHDLModel.Subprogram.ProcedureBody
                         pyVHDLModel.Subprogram.ProcedureMethod
                         pyVHDLModel.Subprogram.ProcedureMethodBody
                         pyVHDLModel.Instantiation.ProcedureInstantiation
                         pyVHDLModel.Interface.GenericProcedureInterfaceItem
   :parts: 1



.. _VHDLMODEL/SubprogramDeclarations/Procedures/Procedure:

Procedure
=========

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.Procedure`:

.. condensed-class:: pyVHDLModel.Subprogram.Procedure

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.ProcedureDeclaration`:

.. condensed-class:: pyVHDLModel.Subprogram.ProcedureDeclaration

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.ProcedureBody`:

.. condensed-class:: pyVHDLModel.Subprogram.ProcedureBody


.. _VHDLMODEL/SubprogramDeclarations/Procedures/ProcedureInstantiation:

Procedure Instantiation
=======================

A procedure instantiation (``procedure p is new gp generic map (N => 1);``, IEEE Std 1076-2008, 4.4) names the
uninstantiated procedure by a :class:`~pyVHDLModel.Symbol.SubprogramReferenceSymbol`
(:attr:`~pyVHDLModel.Instantiation.SubprogramInstantiationMixin.SubprogramReference`) and holds the generic map aspect.
It has no declarative part and no statements.

**Condensed definition of class** :class:`~pyVHDLModel.Instantiation.ProcedureInstantiation`:

.. condensed-class:: pyVHDLModel.Instantiation.ProcedureInstantiation



.. _VHDLMODEL/SubprogramDeclarations/Procedures/ProcedureAsMethod:

Procedure as Method
===================

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.ProcedureMethod`:

.. condensed-class:: pyVHDLModel.Subprogram.ProcedureMethod

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.ProcedureMethodBody`:

.. condensed-class:: pyVHDLModel.Subprogram.ProcedureMethodBody


.. _VHDLMODEL/SubprogramDeclarations/Procedures/GenericProcedure:

Generic Procedure
=================

A generic procedure is a *regular* procedure.

.. seealso::

   See :ref:`VHDLMODEL/InterfaceItems/GenericInterfaceItems/GenericProcedureInterfaceItem` for details.



.. _VHDLMODEL/SubprogramDeclarations/Functions:

Functions
*********

.. inheritance-diagram:: pyVHDLModel.Subprogram.FunctionDeclaration
                         pyVHDLModel.Subprogram.FunctionBody
                         pyVHDLModel.Subprogram.FunctionMethod
                         pyVHDLModel.Subprogram.FunctionMethodBody
                         pyVHDLModel.Subprogram.OperatorDeclaration
                         pyVHDLModel.Subprogram.OperatorBody
                         pyVHDLModel.Instantiation.FunctionInstantiation
                         pyVHDLModel.Interface.GenericFunctionInterfaceItem
   :parts: 1



.. _VHDLMODEL/SubprogramDeclarations/Functions/Function:

Function
========

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.Function`:

.. condensed-class:: pyVHDLModel.Subprogram.Function

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.FunctionDeclaration`:

.. condensed-class:: pyVHDLModel.Subprogram.FunctionDeclaration

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.FunctionBody`:

.. condensed-class:: pyVHDLModel.Subprogram.FunctionBody


.. _VHDLMODEL/SubprogramDeclarations/Functions/Operator:

Operator
========

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.Operator`:

.. condensed-class:: pyVHDLModel.Subprogram.Operator

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.OperatorDeclaration`:

.. condensed-class:: pyVHDLModel.Subprogram.OperatorDeclaration

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.OperatorBody`:

.. condensed-class:: pyVHDLModel.Subprogram.OperatorBody


.. _VHDLMODEL/SubprogramDeclarations/Functions/FunctionInstantiation:

Function Instantiation
======================

A function instantiation (``function f is new gf generic map (N => 1);``, IEEE Std 1076-2008, 4.4) names the
uninstantiated function like a procedure instantiation
(:ref:`VHDLMODEL/SubprogramDeclarations/Procedures/ProcedureInstantiation`); it is pure by default (``isPure``).

**Condensed definition of class** :class:`~pyVHDLModel.Instantiation.FunctionInstantiation`:

.. condensed-class:: pyVHDLModel.Instantiation.FunctionInstantiation



.. _VHDLMODEL/SubprogramDeclarations/Functions/FunctionAsMethod:

Function as Method
==================

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.FunctionMethod`:

.. condensed-class:: pyVHDLModel.Subprogram.FunctionMethod

**Condensed definition of class** :class:`~pyVHDLModel.Subprogram.FunctionMethodBody`:

.. condensed-class:: pyVHDLModel.Subprogram.FunctionMethodBody


.. _VHDLMODEL/SubprogramDeclarations/Functions/GenericFunction:

Generic Function
================

A generic function is a *regular* function.

.. seealso::

   See :ref:`VHDLMODEL/InterfaceItems/GenericInterfaceItems/GenericFunctionInterfaceItem` for details.


.. _VHDLMODEL/SubprogramDeclarations/Signatures:

Signatures
**********

A subprogram's signature (:attr:`Subprogram.Signature <pyVHDLModel.Subprogram.Subprogram.Signature>`) holds the type
marks of its parameters - one per parameter identifier - and of a function's return value; the overloads of a
subprogram differ in it. Its string form is VHDL's notation of a signature (IEEE Std 1076-2019, 4.5.3), e.g.
``[unsigned, positive, positive return natural]``. A type mark's name is given as written
(:attr:`SubtypeSymbol.TypeMark <pyVHDLModel.Symbol.SubtypeSymbol.TypeMark>`). The signature's parent is its
subprogram, which keeps the signature until its parameter list changes. An alias of a subprogram
(:attr:`Alias.Signature <pyVHDLModel.Declaration.Alias.Signature>`) and an attribute name
(:attr:`AttributeName.Signature <pyVHDLModel.Name.AttributeName.Signature>`) write a signature to select one overload;
they are its parent.

Two signatures are equal and have the same hash, if their type marks have the same normalized (lower case) names; the
parent isn't compared. So a signature can be used as dictionary key or set member to tell overloads apart. The names
are compared as written: ``natural`` and ``std.standard.natural`` differ. A changed parameter list gives the subprogram
a new signature; a signature already used as key keeps its profile.

:meth:`~pyVHDLModel.Subprogram.SubprogramSignature.HasSameTypeProfile` compares the parameter and result type profile
(IEEE Std 1076-2008, 4.5.1): the base types of the type marks, which the analysis resolved
(:ref:`ANALYZE/ObjectAnalysis/ResolveTypeMarks`). A signature with an unresolved type mark has no type profile, the
result is ``False``.

.. condensed-class:: pyVHDLModel.Subprogram.SubprogramSignature
