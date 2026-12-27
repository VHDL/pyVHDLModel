.. include:: shields.inc

.. image:: _static/logo.svg
   :height: 90 px
   :align: center
   :target: https://GitHub.com/VHDL/pyVHDLModel

.. raw:: html

    <br>

.. raw:: latex

   \part{Introduction}

.. only:: html

   |  |SHIELD:svg:pyVHDLModel-github| |SHIELD:svg:pyVHDLModel-src-license| |SHIELD:svg:pyVHDLModel-ghp-doc| |SHIELD:svg:pyVHDLModel-doc-license|
   |  |SHIELD:svg:pyVHDLModel-pypi-tag| |SHIELD:svg:pyVHDLModel-pypi-status| |SHIELD:svg:pyVHDLModel-pypi-python|
   |  |SHIELD:svg:pyVHDLModel-gha-test| |SHIELD:svg:pyVHDLModel-lib-status| |SHIELD:svg:pyVHDLModel-codacy-quality| |SHIELD:svg:pyVHDLModel-codacy-coverage| |SHIELD:svg:pyVHDLModel-codecov-coverage|

.. Disabled shields: |SHIELD:svg:pyVHDLModel-lib-dep| |SHIELD:svg:pyVHDLModel-lib-rank|

.. only:: latex

   |SHIELD:png:pyVHDLModel-github| |SHIELD:png:pyVHDLModel-src-license| |SHIELD:png:pyVHDLModel-ghp-doc| |SHIELD:png:pyVHDLModel-doc-license|
   |SHIELD:png:pyVHDLModel-pypi-tag| |SHIELD:png:pyVHDLModel-pypi-status| |SHIELD:png:pyVHDLModel-pypi-python|
   |SHIELD:png:pyVHDLModel-gha-test| |SHIELD:png:pyVHDLModel-lib-status| |SHIELD:png:pyVHDLModel-codacy-quality| |SHIELD:png:pyVHDLModel-codacy-coverage| |SHIELD:png:pyVHDLModel-codecov-coverage|

.. Disabled shields: |SHIELD:png:pyVHDLModel-lib-dep| |SHIELD:png:pyVHDLModel-lib-rank|

The pyVHDLModel Documentation
#############################

An abstract VHDL language model.


.. _GOALS:

Main Goals
**********

This package provides a unified abstract language model for VHDL. Projects reading
from source files can derive own classes and implement additional logic to create
a concrete language model for their tools.

Projects consuming pre-processed VHDL data (parsed, analyzed or elaborated) can
build higher level features and services on such a model, while supporting multiple
frontends.


.. _FEATURES:

Features
********

* :ref:`Language model <VHDLMODEL>` - classes for the elements of VHDL, e.g. design units, declarations, statements and
  expressions, up to VHDL-2019's :ref:`mode views <VHDLMODEL/InterfaceItems/ModeViews>`.
* :ref:`Analysis <ANALYZE>` - links design units, resolves names and type marks, and reports what can't be resolved.
* :ref:`Graphs <STRUCT/Graphs>` - :ref:`dependencies <STRUCT/DependencyGraph>`,
  :ref:`design hierarchy <STRUCT/HierarchyGraph>` and :ref:`compile order <STRUCT/CompileOrderGraph>` of a design.
* :ref:`VHDL writer <WRITER>` - writes a model or parts of it as formatted VHDL source text.
* Predefined packages - libraries :mod:`std <pyVHDLModel.STD>` and :mod:`ieee <pyVHDLModel.IEEE>` as part of the model,
  so a design is analyzed without reading their source files.


.. _KNOWNISSUES:

Known Issues
************

* Extended identifiers are compared case-insensitively, although they are case-sensitive (IEEE Std 1076-2008, 15.4.3):
  ``\Sig\`` and ``\sig\`` are one identifier for the model. Declaring both in a declarative region is reported as
  :exc:`~pyVHDLModel.Warning.DuplicateDeclarationWarning`, and a name may be resolved to the wrong declaration
  (:gh:`#405 <VHDL/pyVHDLModel/issues/405>`).
* The analysis stops with an exception at the first library or design unit, which is referenced but isn't part of the
  design. Only missing entities of components can be allowed
  (:attr:`~pyVHDLModel.Common.AllowBlackboxMixin.AllowBlackbox`) (:gh:`#83 <VHDL/pyVHDLModel/issues/83>`).
* ``pyVHDLModel.DesignUnit``, ``pyVHDLModel.Configuration``, ``pyVHDLModel.Namespace`` and ``pyVHDLModel.Subprogram`` are
  the classes of these names, not the modules, after ``import pyVHDLModel``. Import the needed classes from the module:
  ``from pyVHDLModel.DesignUnit import LibraryClause`` (:gh:`#100 <VHDL/pyVHDLModel/issues/100>`).


.. _USECASES:

Use Cases
*********

* High-level API for :gh:`GHDL's <ghdl/ghdl>` `libghdl` offered via
  `pyGHDL <https://ghdl.github.io/ghdl/pyGHDL/pyGHDL.html>`__.
* Code Document-Object-Model (Code-DOM) in `pyVHDLParser <https://paebbels.github.io/pyVHDLParser/>`__.
* :gh:`PyHDLio <amb5l/PyHDLio>` based on an ANTLR4 grammar.
* :gl:`pyVHDLModelTreesitter <dawalters/pyVHDLModelTreesitter>` based on
  :gh:`tree-sitter-vhdl <jpt13653903/tree-sitter-vhdl>`.


.. _CONTRIBUTORS:

Contributors
************

* :gh:`Patrick Lehmann <Paebbels>` (Maintainer)
* :gh:`Unai Martinez-Corral <umarcor>`
* `and more... <https://GitHub.com/VHDL/pyVHDLModel/graphs/contributors>`__


.. _LICENSE:

License
*******

This Python package (source code) is licensed under :ref:`Apache License 2.0 <CODELICENSE>`. |br|
The accompanying documentation is licensed under :ref:`Creative Commons - Attribution 4.0 (CC-BY 4.0) <DOCLICENSE>`.



.. toctree::
   :hidden:

   Used as a layer of EDA² ➚ <https://edaa-org.github.io/>


.. toctree::
   :caption: Introduction
   :hidden:

   News
   GettingStarted
   Installation
   Dependency


.. raw:: latex

   \part{Main Documentation}

.. toctree::
   :caption: Main Documentation
   :hidden:

   LanguageModel/index
   Analyze/index
   DataStructure/index
   Writer/index

.. raw:: latex

   \part{References and Reports}

.. toctree::
   :caption: References and Reports
   :hidden:

   Python Class Reference <pyVHDLModel/pyVHDLModel>
   unittests/index
   coverage/index
   Doc. Coverage Report <doccoverage/index>
   Static Type Check Report ➚ <typing/index>


.. raw:: latex

   \part{Appendix}

.. toctree::
   :caption: Appendix
   :hidden:

   License
   Doc-License
   Glossary
   genindex
   Python Module Index <modindex>
   TODO
