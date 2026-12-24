<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Use the toolbox in Google Sheets

There is one workbook for every spreadsheet tool. It uses only formulas and features
that Google Sheets also supports, so you import the Excel file.

## Import the workbook

1. Download
   [`AISVS-Assessment-Toolbox-v1.01.xlsx`](../excel/AISVS-Assessment-Toolbox-v1.01.xlsx).
2. Open [Google Sheets](https://sheets.google.com) and create a blank spreadsheet.
3. Choose **File → Import → Upload** and select the downloaded file.
4. Choose **Replace spreadsheet**, then **Import data**.
5. Rename the spreadsheet, for example "AISVS assessment: my-application".

You now have a native Google Sheet. Share it with your team as usual.

Alternatively, upload the file to Google Drive, open it, and choose
**File → Save as Google Sheets**.

## Make a template for your organisation

Import the workbook once, then share that sheet as view-only. Each team opens it and
chooses **File → Make a copy** to start an assessment.

## Check after importing

- Dropdowns appear in the **Status** column of the Self-Assessment sheet.
- The **Scorecard** shows numbers. A blank workbook shows 0% coverage.
- Changing an answer on the **Applicability** sheet changes the suggestions.

## Known differences

- Colours and column widths can look slightly different from Excel.
- The chart on the Scorecard is converted by Google Sheets and may need resizing.

The workbook is tested automatically with a formula engine, and its formulas were
recalculated in LibreOffice Calc with the same results and no errors. It is built from
functions that Excel and Google Sheets share. It has not been opened by this project in
Google Sheets or Microsoft Excel themselves. If something does not work, please
[open an issue](https://github.com/Kaademos/aisvs-toolkit/issues/new/choose).

## Sharing and licence

Keep the **About & License** sheet in every copy. The content is licensed under
[CC BY-SA 4.0](../../LICENSES/CC-BY-SA-4.0.txt). Your own assessment results stay
private unless you choose to share them. See [licensing](../../LICENSING.md).
