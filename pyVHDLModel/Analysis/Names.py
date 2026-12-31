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
# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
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
This module contains name lookups for the analyses of this package, which work with and without a previous
:meth:`Design.Analyze <pyVHDLModel.Design.Analyze>`.
"""
from __future__             import annotations

from typing                 import Optional as Nullable

from pyTooling.Decorators   import export

from pyVHDLModel.Base       import ModelEntity
from pyVHDLModel.DesignUnit import Architecture, PackageBody
from pyVHDLModel.Regions    import DeclarativeRegionMixin


@export
def enclosingRegionOf(entity: ModelEntity) -> Nullable[DeclarativeRegionMixin]:
	"""
	Return the innermost declarative region enclosing a model entity.

	The model entity is e.g. a declaration, a statement or a declarative region.

	An architecture continues the declarative region of its entity, a package body the one of its package. If the design
	isn't analyzed, the entity or package is looked up by name in the library, or in the document of a design unit without
	a library.

	:param entity: The model entity.
	:returns:      The enclosing declarative region, or ``None`` if there is none.
	"""
	if isinstance(entity, (Architecture, PackageBody)):
		symbol = entity._entity if isinstance(entity, Architecture) else entity._package
		if symbol._reference is not None:
			return symbol._reference

		container = entity._document if entity._parent is None else entity._parent
		if container is None:
			return None

		primaryUnits = container._entities if isinstance(entity, Architecture) else container._packages
		return primaryUnits.get(symbol._name._normalizedIdentifier)

	enclosing = entity._parent
	while enclosing is not None and not isinstance(enclosing, DeclarativeRegionMixin):
		enclosing = enclosing._parent

	return enclosing
