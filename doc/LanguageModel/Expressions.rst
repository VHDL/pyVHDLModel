.. _VHDLMODEL/LiteralsAndExpressions:

Literals and Expressions
########################

.. contents:: Table of Content
   :local:

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.NullLiteral
                         pyVHDLModel.Expression.EnumerationLiteral
                         pyVHDLModel.Expression.CharacterEnumerationLiteral
                         pyVHDLModel.Expression.IntegerLiteral
                         pyVHDLModel.Expression.FloatingPointLiteral
                         pyVHDLModel.Expression.PhysicalIntegerLiteral
                         pyVHDLModel.Expression.PhysicalFloatingLiteral
                         pyVHDLModel.Expression.CharacterLiteral
                         pyVHDLModel.Expression.StringLiteral
                         pyVHDLModel.Expression.BinaryBitStringLiteral
                         pyVHDLModel.Expression.OctalBitStringLiteral
                         pyVHDLModel.Expression.DecimalBitStringLiteral
                         pyVHDLModel.Expression.HexadecimalBitStringLiteral
   :parts: 1

.. _VHDLMODEL/LiteralsAndExpressions/Literals:

Literals
********

.. _VHDLMODEL/LiteralsAndExpressions/Literals/EnumerationLiteral:

Enumeration Literal
===================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Expression.EnumerationLiteral`:

.. condensed-class:: pyVHDLModel.Expression.EnumerationLiteral


.. _VHDLMODEL/LiteralsAndExpressions/Literals/IntegerLiteral:

Integer Literal
===============

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Expression.IntegerLiteral`:

.. condensed-class:: pyVHDLModel.Expression.IntegerLiteral


.. _VHDLMODEL/LiteralsAndExpressions/Literals/FloatingPointLiteral:

Floating Point Literal
======================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Expression.FloatingPointLiteral`:

.. condensed-class:: pyVHDLModel.Expression.FloatingPointLiteral


.. _VHDLMODEL/LiteralsAndExpressions/Literals/PhysicalLiteral:

Physical Literal
================

.. todo::

   Write documentation.

**Condensed definition of class** :class:`~pyVHDLModel.Expression.PhysicalLiteral`:

.. condensed-class:: pyVHDLModel.Expression.PhysicalLiteral


.. _VHDLMODEL/LiteralsAndExpressions/Expressions:

Expressions
***********

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.UnaryExpression
                         pyVHDLModel.Expression.AddingExpression
                         pyVHDLModel.Expression.MultiplyingExpression
                         pyVHDLModel.Expression.LogicalExpression
                         pyVHDLModel.Expression.RelationalExpression
                         pyVHDLModel.Expression.ShiftExpression
                         pyVHDLModel.Expression.RangeExpression
                         pyVHDLModel.Expression.TernaryExpression
                         pyVHDLModel.Expression.QualifiedExpression
                         pyVHDLModel.Expression.FunctionCall
                         pyVHDLModel.Expression.SubtypeAllocation
                         pyVHDLModel.Expression.QualifiedExpressionAllocation
                         pyVHDLModel.Expression.Aggregate
   :parts: 1

.. todo::

   Write documentation.



.. _VHDLMODEL/LiteralsAndExpressions/Expressions/UnaryExpressions:

Unary Expressions
=================

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.InverseExpression
                         pyVHDLModel.Expression.IdentityExpression
                         pyVHDLModel.Expression.NegationExpression
                         pyVHDLModel.Expression.AbsoluteExpression
                         pyVHDLModel.Expression.ConditionExpression
                         pyVHDLModel.Expression.UnaryAndExpression
                         pyVHDLModel.Expression.UnaryNandExpression
                         pyVHDLModel.Expression.UnaryOrExpression
                         pyVHDLModel.Expression.UnaryNorExpression
                         pyVHDLModel.Expression.UnaryXorExpression
                         pyVHDLModel.Expression.UnaryXnorExpression
                         pyVHDLModel.Expression.TypeConversion
                         pyVHDLModel.Expression.SubExpression
   :parts: 1

.. todo::

   Write documentation.



.. _VHDLMODEL/LiteralsAndExpressions/Expressions/BinaryExpressions:

Binary Expressions
==================

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.AddingExpression
                         pyVHDLModel.Expression.MultiplyingExpression
                         pyVHDLModel.Expression.LogicalExpression
                         pyVHDLModel.Expression.RelationalExpression
                         pyVHDLModel.Expression.ShiftExpression
                         pyVHDLModel.Expression.RangeExpression
   :parts: 1

.. todo::

   Write documentation.



.. _VHDLMODEL/LiteralsAndExpressions/Expressions/BinaryExpressions/AddingExpressions:

Adding Expressions
------------------

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.AdditionExpression
                         pyVHDLModel.Expression.SubtractionExpression
                         pyVHDLModel.Expression.ConcatenationExpression
   :parts: 1

.. todo::

   Write documentation.



.. _VHDLMODEL/LiteralsAndExpressions/Expressions/BinaryExpressions/MultiplyingExpressions:

Multiplying Expressions
-----------------------

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.MultiplyExpression
                         pyVHDLModel.Expression.DivisionExpression
                         pyVHDLModel.Expression.RemainderExpression
                         pyVHDLModel.Expression.ModuloExpression
                         pyVHDLModel.Expression.ExponentiationExpression
   :parts: 1

.. todo::

   Write documentation.



.. _VHDLMODEL/LiteralsAndExpressions/Expressions/BinaryExpressions/LogicalExpressions:

Logical Expressions
-------------------

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.AndExpression
                         pyVHDLModel.Expression.NandExpression
                         pyVHDLModel.Expression.OrExpression
                         pyVHDLModel.Expression.NorExpression
                         pyVHDLModel.Expression.XorExpression
                         pyVHDLModel.Expression.XnorExpression
   :parts: 1

.. todo::

   Write documentation.



.. _VHDLMODEL/LiteralsAndExpressions/Expressions/BinaryExpressions/RelationalExpressions:

Relational Expressions
----------------------

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.EqualExpression
                         pyVHDLModel.Expression.UnequalExpression
                         pyVHDLModel.Expression.GreaterThanExpression
                         pyVHDLModel.Expression.GreaterEqualExpression
                         pyVHDLModel.Expression.LessThanExpression
                         pyVHDLModel.Expression.LessEqualExpression
                         pyVHDLModel.Expression.MatchingEqualExpression
                         pyVHDLModel.Expression.MatchingUnequalExpression
                         pyVHDLModel.Expression.MatchingGreaterThanExpression
                         pyVHDLModel.Expression.MatchingGreaterEqualExpression
                         pyVHDLModel.Expression.MatchingLessThanExpression
                         pyVHDLModel.Expression.MatchingLessEqualExpression
   :parts: 1

.. todo::

   Write documentation.



.. _VHDLMODEL/LiteralsAndExpressions/Expressions/BinaryExpressions/ShiftingExpressions:

Shifting Expressions
--------------------

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.ShiftRightLogicExpression
                         pyVHDLModel.Expression.ShiftLeftLogicExpression
                         pyVHDLModel.Expression.ShiftRightArithmeticExpression
                         pyVHDLModel.Expression.ShiftLeftArithmeticExpression
                         pyVHDLModel.Expression.RotateRightExpression
                         pyVHDLModel.Expression.RotateLeftExpression
   :parts: 1

.. todo::

   Write documentation.



.. _VHDLMODEL/LiteralsAndExpressions/Expressions/TernaryExpressions:

Ternary Expressions
===================

.. rubric:: Class Hierarchy

.. inheritance-diagram:: pyVHDLModel.Expression.WhenElseExpression
   :parts: 1

.. todo::

   Write documentation.
