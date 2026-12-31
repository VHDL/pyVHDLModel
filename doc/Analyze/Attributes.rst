.. _ANALYZE/Attributes:

Attribute Index
###############

An attribute specification gives named entities a value of an attribute (IEEE Std 1076-2008, 7.2). Synthesis tools read
many attributes, e.g. ``keep`` or ``fsm_encoding``. :class:`~pyVHDLModel.Analysis.Attributes.AttributeIndex` collects
all attribute specifications and attribute declarations of a design, a library or a document. It answers these
questions:

* Which value of an attribute has a signal? |br|
  |rarr| :meth:`AttributeIndex.ValueOf <pyVHDLModel.Analysis.Attributes.AttributeIndex.ValueOf>`
* Which signals have an attribute, and where is it specified? |br|
  |rarr| :meth:`AttributeIndex.Find <pyVHDLModel.Analysis.Attributes.AttributeIndex.Find>`
* Where is an attribute declared, and of which type is it? |br|
  |rarr| :meth:`AttributeIndex.Declarations <pyVHDLModel.Analysis.Attributes.AttributeIndex.Declarations>`

The index is a snapshot: create a new one after the design was changed. It works on names, so a document can be indexed
without :meth:`Design.Analyze <pyVHDLModel.Design.Analyze>`.


.. _ANALYZE/Attributes/Example:

Example
*******

.. code-block:: VHDL

   entity traffic_light is
     port (
       clk   : in  bit;
       phase : out bit_vector(1 downto 0)
     );
     attribute fsm_state : boolean;
     attribute fsm_state of phase : signal is true;
   end entity;

   architecture rtl of traffic_light is
     signal count, mode : natural;
     attribute mark_debug : string;
     attribute mark_debug of count  : signal is "true";
     attribute mark_debug of others : signal is "false";
   begin
     -- ...
   end architecture;

The variable ``document`` contains this file, e.g. read by ``pyGHDL.dom`` (:ref:`GETTINGSTARTED/GHDLAsParser`):

.. code-block:: Python

   from pyVHDLModel.Analysis.Attributes import AttributeIndex

   index = AttributeIndex(document)

   # The value of an attribute of a signal
   print(index.ValueOf("count", "mark_debug").Value)  # "true"
   print(index.ValueOf("mode", "mark_debug").Value)   # "false"
   print(index.ValueOf("phase", "mark_debug"))        # None
   print(index.ValueOf("phase", "fsm_state").Value)   # true

   # All values of an attribute
   for value in index.Find("mark_debug"):
     print(value)
   # attribute mark_debug of count : signal is "true"
   # attribute mark_debug of others : signal is "false"

   # The declaration of an attribute
   print(index.Declarations("mark_debug")[0].Subtype.Name)  # string

``others`` in the architecture covers ``mode``, but not the port ``phase``: the entity declares it.

Each result is an :class:`~pyVHDLModel.Analysis.Attributes.AttributeValue`. Its property
:attr:`~pyVHDLModel.Analysis.Attributes.AttributeValue.Value` is the value as VHDL text, so a string has its quotation
marks. The property :attr:`~pyVHDLModel.Analysis.Attributes.AttributeValue.Specification` returns the
:class:`~pyVHDLModel.Declaration.AttributeSpecification`. If the parser stores positions, it has the position in the
source file.


.. _ANALYZE/Attributes/Rules:

Rules
*****

:meth:`AttributeIndex.ValueOf <pyVHDLModel.Analysis.Attributes.AttributeIndex.ValueOf>` follows the rules of VHDL. In a
declarative region, these attribute specifications are tried in this order:

1. An attribute specification naming the entity.
2. An attribute specification for ``others``: it covers the named entities of the entity class, which the same region
   declares.
3. An attribute specification for ``all``: it covers them, too.

The parameter ``region`` says, where the search starts. It continues in the enclosing regions, like a name is looked up:
a process, its architecture, then the entity. It ends at the region declaring the named entity. Without ``region``, all
regions are searched, and the first value is returned. Pass a region, if several regions declare the same name.

.. code-block:: Python

   architecture = document.Architectures["traffic_light"]["rtl"]

   print(index.ValueOf("mode", "mark_debug", region=architecture).Value)  # "false"
   print(index.ValueOf("mode", "mark_debug", region=document.Entities["traffic_light"]))  # None

An attribute of a port is specified in the entity. Some tools also accept it in the architecture. The index does, too,
if the attribute specification names the port.

The parameter ``entityClass`` is the class of the named entity, a :class:`~pyVHDLModel.Declaration.EntityClass`. The
default is ``EntityClass.Signal``. A port is a signal, a generic is a constant, and a labeled statement is a label:

.. code-block:: VHDL

   attribute keep_hierarchy of U_Counter : label is "yes";

.. code-block:: Python

   from pyVHDLModel.Declaration import EntityClass

   index.ValueOf("U_Counter", "keep_hierarchy", EntityClass.Label)


.. _ANALYZE/Attributes/Limits:

Limits
******

* Names are compared by their identifiers. Two attributes of the same name, declared in different packages, are not
  distinguished.
* A signature in an attribute specification is not supported by the language model: an attribute specification naming a
  subprogram is found for all overloads.
