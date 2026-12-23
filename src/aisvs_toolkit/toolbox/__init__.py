# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Generate the AISVS Assessment Toolbox workbook (Excel, also usable in Google Sheets)."""

from aisvs_toolkit.toolbox.workbook import build_workbook, save_workbook

__all__ = ["build_workbook", "save_workbook"]
