# ==================================================================================================================== #
#             __     ___   _ ____  _     __  __           _      _                                                     #
#   _ __  _   \ \   / / | | |  _ \| |   |  \/  | ___   __| | ___| |                                                    #
#  | '_ \| | | \ \ / /| |_| | | | | |   | |\/| |/ _ \ / _` |/ _ \ |                                                    #
#  | |_) | |_| |\ V / |  _  | |_| | |___| |  | | (_) | (_| |  __/ |                                                    #
#  | .__/ \__, | \_/  |_| |_|____/|_____|_|  |_|\___/ \__,_|\___|_|                                                    #
#  |_|    |___/                                                                                                        #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2017-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
# Copyright 2016-2017 Patrick Lehmann - Dresden, Germany                                                               #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
"""
This package contains library and package declarations for VHDL library ``IEEE``.

Each predefined VHDL package of the library is declared in a module of its own, e.g. ``ieee.std_logic_1164`` in
:mod:`~pyVHDLModel.IEEE.StdLogic1164Pkg`.
"""
from typing                                 import Optional as Nullable

from pyTooling.Decorators                   import export, readonly

from pyVHDLModel                            import VHDLVersion, IEEEFlavor, Package, PackageBody
from pyVHDLModel.Exception                  import UnknownIEEEFlavorError, IEEEFlavorChangeError
from pyVHDLModel.Predefined                 import PredefinedLibrary
from pyVHDLModel.IEEE.MathRealPkg           import Math_Real, Math_Real_Body
from pyVHDLModel.IEEE.MathComplexPkg        import Math_Complex, Math_Complex_Body
from pyVHDLModel.IEEE.StdLogic1164Pkg       import Std_Logic_1164, Std_Logic_1164_Body
from pyVHDLModel.IEEE.StdLogicTextIOPkg     import Std_Logic_TextIO, Std_Logic_TextIO_Synopsys
from pyVHDLModel.IEEE.NumericBitPkg         import Numeric_Bit, Numeric_Bit_Body
from pyVHDLModel.IEEE.NumericBitUnsignedPkg import Numeric_Bit_Unsigned, Numeric_Bit_Unsigned_Body
from pyVHDLModel.IEEE.NumericStdPkg         import Numeric_Std, Numeric_Std_Body
from pyVHDLModel.IEEE.NumericStdUnsignedPkg import Numeric_Std_Unsigned, Numeric_Std_Unsigned_Body
from pyVHDLModel.IEEE.FixedFloatTypesPkg    import Fixed_Float_Types
from pyVHDLModel.IEEE.FixedGenericPkg       import Fixed_Generic_Pkg, Fixed_Generic_Pkg_Body
from pyVHDLModel.IEEE.FixedPkg              import Fixed_Pkg
from pyVHDLModel.IEEE.FloatGenericPkg       import Float_Generic_Pkg, Float_Generic_Pkg_Body
from pyVHDLModel.IEEE.FloatPkg              import Float_Pkg
from pyVHDLModel.IEEE.StdLogicArithPkg      import Std_Logic_Arith_MentorGraphics, \
                                                   Std_Logic_Arith_Body_MentorGraphics, Std_Logic_Arith_Synopsys
from pyVHDLModel.IEEE.VITALTimingPkg        import VITAL_Timing, VITAL_Timing_Body
from pyVHDLModel.IEEE.VITALPrimitivesPkg    import VITAL_Primitives, VITAL_Primitives_Body
from pyVHDLModel.IEEE.VITALMemoryPkg        import VITAL_Memory, VITAL_Memory_Body
from pyVHDLModel.IEEE.StdLogicMiscPkg       import Std_Logic_Misc, Std_Logic_Misc_Body
from pyVHDLModel.IEEE.StdLogicSignedPkg     import Std_Logic_Signed
from pyVHDLModel.IEEE.StdLogicUnsignedPkg   import Std_Logic_Unsigned
from pyVHDLModel.IEEE.IeeeStdContext        import Ieee_Std_Context
from pyVHDLModel.IEEE.IeeeBitContext        import Ieee_Bit_Context


@export
class Ieee(PredefinedLibrary):
	"""
	Predefined VHDL library ``ieee``.

	The following predefined packages are in this library:

	* Math

	  * :class:`~pyVHDLModel.IEEE.MathRealPkg.Math_Real`
	  * :class:`~pyVHDLModel.IEEE.MathComplexPkg.Math_Complex`

	* Std_logic

	  * :class:`~pyVHDLModel.IEEE.StdLogic1164Pkg.Std_Logic_1164`
	  * :class:`~pyVHDLModel.IEEE.StdLogicTextIOPkg.Std_Logic_TextIO`

	* Numeric

	  * :class:`~pyVHDLModel.IEEE.NumericBitPkg.Numeric_Bit`
	  * :class:`~pyVHDLModel.IEEE.NumericBitUnsignedPkg.Numeric_Bit_Unsigned`
	  * :class:`~pyVHDLModel.IEEE.NumericStdPkg.Numeric_Std`
	  * :class:`~pyVHDLModel.IEEE.NumericStdUnsignedPkg.Numeric_Std_Unsigned`

	* Fixed/floating point

	  * :class:`~pyVHDLModel.IEEE.FixedFloatTypesPkg.Fixed_Float_Types`
	  * :class:`~pyVHDLModel.IEEE.FixedGenericPkg.Fixed_Generic_Pkg`
	  * :class:`~pyVHDLModel.IEEE.FixedPkg.Fixed_Pkg`
	  * :class:`~pyVHDLModel.IEEE.FloatGenericPkg.Float_Generic_Pkg`
	  * :class:`~pyVHDLModel.IEEE.FloatPkg.Float_Pkg`

	* Contexts

	  * :class:`~pyVHDLModel.IEEE.IeeeStdContext.Ieee_Std_Context`
	  * :class:`~pyVHDLModel.IEEE.IeeeBitContext.Ieee_Bit_Context`

	* Synopsys packages

	  * :class:`~pyVHDLModel.IEEE.StdLogicArithPkg.Std_Logic_Arith_Synopsys`
	  * :class:`~pyVHDLModel.IEEE.StdLogicMiscPkg.Std_Logic_Misc`
	  * :class:`~pyVHDLModel.IEEE.StdLogicSignedPkg.Std_Logic_Signed`
	  * :class:`~pyVHDLModel.IEEE.StdLogicTextIOPkg.Std_Logic_TextIO`
	  * :class:`~pyVHDLModel.IEEE.StdLogicUnsignedPkg.Std_Logic_Unsigned`

	* Mentor Graphics packages

	  * :class:`~pyVHDLModel.IEEE.StdLogicArithPkg.Std_Logic_Arith_MentorGraphics`

	* VITAL packages

	  * :class:`~pyVHDLModel.IEEE.VITALTimingPkg.VITAL_Timing`
	  * :class:`~pyVHDLModel.IEEE.VITALPrimitivesPkg.VITAL_Primitives`
	  * :class:`~pyVHDLModel.IEEE.VITALMemoryPkg.VITAL_Memory`

	.. seealso::

	   Other predefined libraries:
	     * Library :class:`~pyVHDLModel.STD.Std`
	"""

	_flavor: IEEEFlavor  #: The flavor of the ``ieee`` library this instance provides.

	def __init__(self, vhdlVersion: VHDLVersion = VHDLVersion.VHDL2008, flavor: Nullable[IEEEFlavor] = None) -> None:
		"""
		Initializes the ``ieee`` library.

		:param vhdlVersion:             Optional, the VHDL version of the library's packages.
		                                Default: ``VHDLVersion.VHDL2008``.
		:param flavor:                  Optional, the flavor of the ``ieee`` library this instance provides.
		                                Default: ``None``, the IEEE flavor.
		:raises ValueError:             If parameter 'vhdlVersion' is None.
		:raises TypeError:              If parameter 'vhdlVersion' is not of type :class:`~pyVHDLModel.VHDLVersion`.
		:raises ValueError:             If parameter 'vhdlVersion' is not a supported VHDL version (VHDL-2008, VHDL-2019).
		:raises UnknownIEEEFlavorError: If the given IEEE library flavor is unknown.
		"""
		super().__init__(PACKAGES, vhdlVersion)
		self.AddContexts(CONTEXTS)

		self._flavor = IEEEFlavor.IEEE
		if flavor is None:
			return
		elif IEEEFlavor.IEEE in flavor:
			pass
		elif IEEEFlavor.Synopsys in flavor:
			self.LoadSynopsysPackages()
		elif IEEEFlavor.MentorGraphics in flavor:
			self.LoadMentorGraphicsPackages()
		else:
			raise UnknownIEEEFlavorError(f"Unknown IEEE library flavor '{flavor}'.", flavor=flavor)

		if IEEEFlavor.WithVITAL in flavor:
			self.LoadVITALPackages()

	@readonly
	def Flavor(self) -> IEEEFlavor:
		"""
		Read-only property to access the flavor (:attr:`_flavor`).

		:returns: The flavor.
		"""
		return self._flavor

	def LoadSynopsysPackages(self) -> None:
		"""
		Add the Synopsys packages to this library and change its flavor from :attr:`~pyVHDLModel.IEEEFlavor.IEEE` to
		:attr:`~pyVHDLModel.IEEEFlavor.Synopsys`.

		The Synopsys packages are e.g. ``std_logic_arith``, ``std_logic_unsigned`` and ``std_logic_misc``.

		To load a design's ``ieee`` library with the Synopsys packages, use
		:meth:`Design.LoadIEEELibrary() <pyVHDLModel.Design.LoadIEEELibrary>` with this flavor.

		:raises IEEEFlavorChangeError: If the library's flavor isn't :attr:`~pyVHDLModel.IEEEFlavor.IEEE`.
		"""
		if IEEEFlavor.IEEE not in self._flavor:
			raise IEEEFlavorChangeError(
				f"IEEE library flavor is '{self._flavor}' and can't be changed to '{IEEEFlavor.Synopsys}'.",
				currentFlavor=self._flavor,
				flavor=IEEEFlavor.Synopsys
			)

		self._flavor = (self._flavor & ~IEEEFlavor.IEEE) | IEEEFlavor.Synopsys
		self.AddPackages(SYNOPSYS_PACKAGES)

	def LoadMentorGraphicsPackages(self) -> None:
		"""
		Add the Mentor Graphics package ``std_logic_arith`` to this library and change its flavor from
		:attr:`~pyVHDLModel.IEEEFlavor.IEEE` to :attr:`~pyVHDLModel.IEEEFlavor.MentorGraphics`.

		To load a design's ``ieee`` library with the Mentor Graphics package, use
		:meth:`Design.LoadIEEELibrary() <pyVHDLModel.Design.LoadIEEELibrary>` with this flavor.

		:raises IEEEFlavorChangeError: If the library's flavor isn't :attr:`~pyVHDLModel.IEEEFlavor.IEEE`.
		"""
		if IEEEFlavor.IEEE not in self._flavor:
			raise IEEEFlavorChangeError(
				f"IEEE library flavor is '{self._flavor}' and can't be changed to '{IEEEFlavor.MentorGraphics}'.",
				currentFlavor=self._flavor,
				flavor=IEEEFlavor.MentorGraphics
			)

		self._flavor = (self._flavor & ~IEEEFlavor.IEEE) | IEEEFlavor.MentorGraphics
		self.AddPackages(MENTOR_GRAPHICS_PACKAGES)

	def LoadVITALPackages(self) -> tuple[Package | PackageBody, ...]:
		"""
		Add the VITAL packages (IEEE Std 1076.4) to this library.

		To add them to a design's ``ieee`` library and its virtual document, use
		:meth:`Design.LoadVITALPackages() <pyVHDLModel.Design.LoadVITALPackages>`.

		:returns:                      A tuple containing the added packages and package bodies, each package followed by
		                               its body.
		:raises IEEEFlavorChangeError: If the library has the VITAL packages already.
		"""
		if IEEEFlavor.WithVITAL in self._flavor:
			raise IEEEFlavorChangeError(
				f"IEEE library flavor is '{self._flavor}' and has the VITAL packages already.",
				currentFlavor=self._flavor,
				flavor=IEEEFlavor.WithVITAL
			)

		self._flavor |= IEEEFlavor.WithVITAL
		return self.AddPackages(VITAL_PACKAGES)


PACKAGES = (
	(Math_Real,            Math_Real_Body),
	(Math_Complex,         Math_Complex_Body),
	(Std_Logic_1164,       Std_Logic_1164_Body),
	(Std_Logic_TextIO,     None),
	(Numeric_Bit,          Numeric_Bit_Body),
	(Numeric_Bit_Unsigned, Numeric_Bit_Unsigned_Body),
	(Numeric_Std,          Numeric_Std_Body),
	(Numeric_Std_Unsigned, Numeric_Std_Unsigned_Body),
	(Fixed_Float_Types,    None),
	(Fixed_Generic_Pkg,    Fixed_Generic_Pkg_Body),
	(Fixed_Pkg,            None),
	(Float_Generic_Pkg,    Float_Generic_Pkg_Body),
	(Float_Pkg,            None),
)


CONTEXTS = (
	Ieee_Std_Context,
	Ieee_Bit_Context
)


MENTOR_GRAPHICS_PACKAGES = (
	(Std_Logic_Arith_MentorGraphics, Std_Logic_Arith_Body_MentorGraphics),
)


VITAL_PACKAGES = (
	(VITAL_Timing,     VITAL_Timing_Body),
	(VITAL_Primitives, VITAL_Primitives_Body),
	(VITAL_Memory,     VITAL_Memory_Body)
)


SYNOPSYS_PACKAGES = (
	(Std_Logic_Arith_Synopsys,    None),
	(Std_Logic_Misc,     Std_Logic_Misc_Body),
	(Std_Logic_Signed,   None),
	(Std_Logic_TextIO_Synopsys,   None),
	(Std_Logic_Unsigned, None),
)
