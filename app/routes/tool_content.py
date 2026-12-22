"""SEO and help copy shown under each tool on its own page.

Each entry: about (paragraphs), uses ((title, text) pairs), steps, errors
((problem, fix) pairs), faqs ((question, answer) pairs) and related tool slugs.
"""
from __future__ import annotations

from typing import TypedDict


class ToolContent(TypedDict):
    about: list[str]
    uses: list[tuple[str, str]]
    steps: list[str]
    errors: list[tuple[str, str]]
    faqs: list[tuple[str, str]]
    related: list[str]


_PRIVACY = "Your file is deleted from the server as soon as you download the result."

TOOL_CONTENT: dict[str, ToolContent] = {
    # ------------------------------------------------------------ service tools
    "marketplace-payout-converter": {
        "about": [
            "The Marketplace Payout Converter turns the payout or settlement report from an online marketplace into a file your accounting software can import. Marketplaces pay you the net amount after fees, refunds and sometimes tax, so a single deposit in your bank hides dozens of sales. This tool splits each day back into sales, shipping, tax, fees and refunds, then posts them as a balanced journal entry.",
            "It reads reports from Etsy, Amazon, Shopify, Stripe, eBay, Walmart, TikTok Shop, Poshmark, Depop, Mercari, Whatnot, Faire and Gumroad. The marketplace is detected from the column headers, and you can override it with the dropdown. Before you download, a reconciliation panel proves the entry balances and compares the net with the amount that actually reached your bank.",
        ],
        "uses": [
            ("Monthly bookkeeping close", "Convert each marketplace's monthly report so revenue, fees and refunds are recorded accurately instead of one lump deposit."),
            ("Fee tracking", "See exactly what each marketplace costs you across a month, separate from your sales."),
            ("Multi-marketplace sellers", "Use the same account mapping for every marketplace so reports are comparable."),
            ("Bookkeepers with many clients", "Turn a client's raw export into an import-ready file without rekeying numbers."),
        ],
        "steps": [
            "Download the payout, settlement or transaction report from your marketplace.",
            "Upload the CSV on this page. The marketplace is detected automatically.",
            "Check the preview and the reconciliation panel. Enter your bank deposit amount if you want it compared.",
            "Choose QuickBooks Online journal, Xero manual journal or Excel, then press Reconcile & Export.",
            "Download the file and import it into your accounting software.",
        ],
        "errors": [
            ("The file is not recognised", "Choose the marketplace from the dropdown. Detection relies on column headers; if you edited the file in Excel, headers may have changed."),
            ("The journal total differs from my bank deposit", "Marketplaces release money in batches. Upload the report for the exact payout period, and see the reconciliation panel for which part differs."),
            ("QuickBooks says an account does not exist", "Account names in the file must match your chart of accounts. Open Settings to set them before exporting."),
        ],
        "faqs": [
            ("Is this accounting advice?", "No. It formats data your marketplace already reported. Ask an accountant how to book fees, sales tax and refunds for your business."),
            ("Can I convert more than one marketplace at once?", "Upload one report at a time. Each file is checked on its own."),
            ("Does it connect to my marketplace account?", "No logins or API keys are needed. You upload a file you downloaded yourself. " + _PRIVACY),
            ("What if my marketplace is not listed?", "Contact us with the report layout and we can add it. Meanwhile the Excel export of the cleaned data works with any bookkeeping tool."),
        ],
        "related": ["bank-statement-converter", "sales-tax-summary", "csv-to-invoice", "csv-to-excel"],
    },
    "bank-statement-converter": {
        "about": [
            "The Bank Statement Converter extracts transactions from a bank statement PDF or CSV and turns them into a clean spreadsheet or an accounting journal. Statements are designed to be read, not imported, so copying them into Excel by hand breaks dates, splits descriptions and misses rows.",
            "It reads text-based statements from Chase, Bank of America, Mercury and Wells Fargo. Dates, descriptions, amounts and balances are pulled into columns, and a balance proof checks that the opening balance plus the extracted activity equals the closing balance, so you know nothing was missed before you download.",
        ],
        "uses": [
            ("Month-end reconciliation", "Get every transaction into a spreadsheet to tick against your books."),
            ("Loading history into accounting software", "Export a QuickBooks or Xero journal or a clean CSV for your import mapping."),
            ("Reviewing spending", "Sort and filter a statement in Excel instead of scrolling through a PDF."),
            ("Preparing for a tax preparer or lender", "Provide structured data instead of a stack of PDFs."),
        ],
        "steps": [
            "Download your statement from online banking as a text-based PDF (or CSV).",
            "Upload it here. The bank is detected from the statement text.",
            "Review the extracted transactions and the balance proof.",
            "Choose CSV, Excel or a journal format and press Reconcile & Export.",
            "Download the result.",
        ],
        "errors": [
            ("The PDF has no readable text", "Scanned or photographed statements need OCR, which this tool does not do. Download the PDF directly from your bank."),
            ("The balance proof fails", "A transaction was missed or duplicated. Compare the preview with the statement around page breaks."),
            ("The bank is not recognised", "Pick the bank manually. If the layout differs from the supported banks, the preview shows what was extracted."),
        ],
        "faqs": [
            ("Which banks are supported?", "Chase, Bank of America, Mercury and Wells Fargo statements are supported today."),
            ("Is my statement stored?", _PRIVACY),
            ("Can it read scanned statements?", "No. Only PDFs with selectable text can be read."),
        ],
        "related": ["marketplace-payout-converter", "csv-to-excel", "sort-rows", "filter-rows"],
    },
    "csv-to-invoice": {
        "about": [
            "CSV to PDF Invoices turns an order export or a timesheet into ready-to-send PDF invoices. You choose whether each order or each customer gets its own invoice, and orders can also produce packing slips. The totals are recalculated and compared with your file before you download.",
            "It is useful when your shop or time tracker can export data but cannot produce branded invoices, or when a client asks for an invoice for orders that were paid through a marketplace.",
        ],
        "uses": [
            ("Wholesale and B2B orders", "Send a proper invoice with line items, tax and shipping for orders that were not invoiced at checkout."),
            ("Freelancers and agencies", "Convert tracked hours and rates into one invoice per client."),
            ("Shipping", "Print packing slips that match each invoice."),
            ("Bookkeeping records", "Keep a PDF per order as supporting documentation."),
        ],
        "steps": [
            "Add your business name and address in Settings so they appear on invoices.",
            "Upload your order or timesheet CSV.",
            "Check the preview and invoice count.",
            "Choose one PDF per order or per customer, then press Generate PDF Invoices ZIP.",
            "Download the ZIP of PDFs.",
        ],
        "errors": [
            ("My business details are missing", "Fill them in under Settings before exporting; they are stored in your browser."),
            ("Customers are split across several invoices", "Grouping uses the customer name. Make sure names are spelled consistently, or use one PDF per order."),
            ("Totals do not match my file", "The check shows which side differs; common causes are rounding and discounts."),
        ],
        "faqs": [
            ("Can I add a logo?", "Not yet. You can set your name, address, accent colour and a footer note."),
            ("Does it support timesheets?", "Yes. Files with Hours and Rate columns are detected as timesheets."),
            ("Are the PDFs stored?", _PRIVACY),
        ],
        "related": ["marketplace-payout-converter", "sales-tax-summary", "csv-to-excel", "filter-rows"],
    },
    "sales-tax-summary": {
        "about": [
            "The Sales Tax Summary adds up what you collected in sales tax for each state, from an order export. It builds one row per order (even when an order has many line items), groups orders by ship-to state and produces an Excel workbook with totals by state, a state-by-month breakdown, the cleaned orders and a checks sheet.",
            "It does not calculate what you owe or tell you where you must register. It gives you the numbers you collected, grouped the way tax filings are, so you can hand them to an accountant or fill in a return.",
        ],
        "uses": [
            ("Preparing a sales tax filing", "Get collected tax per state and per month in one sheet."),
            ("Checking nexus exposure", "See how much you sell into each state before you decide whether to register."),
            ("Reconciling tax payable", "Compare the total with the tax liability in your books."),
            ("Handing data to your accountant", "Send a tidy workbook instead of a raw export."),
        ],
        "steps": [
            "Export your orders as a CSV with a tax column and a ship-to state column.",
            "Upload it here.",
            "Check the tie-out panel: state totals must equal the tax in your file.",
            "Choose whether to include the state-by-month sheet, then build the summary.",
            "Download the Excel workbook.",
        ],
        "errors": [
            ("Orders appear under Unknown / missing state", "Those orders had no recognisable state. Fix the state in your export or review them in the Orders sheet."),
            ("Tax looks double counted", "Some exports repeat order-level tax on every line item. Those orders are counted once and flagged in the checks."),
            ("Tax is zero for some states", "Marketplaces often collect and remit tax themselves, so those orders show no tax in your export."),
        ],
        "faqs": [
            ("Does this tell me what I owe?", "No. It summarises what you collected. Tax rules differ by state, so confirm with an accountant or the state agency."),
            ("Which exports work?", "Any order file with a tax and a state column, including Shopify, WooCommerce, Etsy and Square exports."),
            ("Is my order data stored?", _PRIVACY),
        ],
        "related": ["marketplace-payout-converter", "csv-to-invoice", "filter-rows", "csv-to-excel"],
    },
    # ------------------------------------------------------------ convert tools
    "csv-to-excel": {
        "about": [
            "CSV to Excel converts a comma- or tab-separated file into a real .xlsx workbook. Opening a CSV directly in Excel often mangles leading zeros, dates and long numbers; converting it here keeps columns intact and gives you a file that opens cleanly everywhere.",
            "It is the quickest way to hand a data export to someone who works in Excel, or to prepare a file before sorting, filtering and charting.",
        ],
        "uses": [("Sharing exports", "Send a workbook instead of a CSV."), ("Keeping IDs intact", "Avoid Excel turning long codes into scientific notation."), ("Cleaning first", "Convert, then use the cleaning tools on the same file."), ("Archiving", "Store exports in a format that keeps column widths and types.")],
        "steps": ["Upload your CSV or TSV file.", "Check the preview.", "Press Convert to Excel.", "Download the .xlsx file."],
        "errors": [("Columns are merged into one", "Your file may use semicolons or another delimiter. Convert it to a comma or tab separated file first."), ("Special characters look wrong", "Save the source as UTF-8 before uploading."), ("The file is too large", "Split it into smaller files; there is a size and row limit per upload.")],
        "faqs": [("Does it keep formulas?", "CSV files do not contain formulas, so the workbook holds the values."), ("Can I convert several sheets?", "One CSV becomes one sheet."), ("Is my file stored?", _PRIVACY)],
        "related": ["excel-to-csv", "csv-to-json", "remove-duplicates", "visualize"],
    },
    "excel-to-csv": {
        "about": [
            "Excel to CSV converts the first sheet of an .xlsx or .xls workbook into a plain CSV file. CSV is the format most import tools, databases and accounting programs accept, but Excel's own Save As often adds odd quotes, drops leading zeros or exports the wrong sheet.",
            "Use it when a system asks for a CSV upload and all you have is a workbook.",
        ],
        "uses": [("Importing into other software", "Most importers want CSV."), ("Removing formatting", "Strip colours, merged cells and formulas down to plain values."), ("Preparing data for scripts", "Give a script or database a simple text file."), ("Sharing safely", "Send values only, without hidden sheets or macros.")],
        "steps": ["Upload your Excel file.", "Check the preview of the first sheet.", "Press Convert to CSV.", "Download the CSV."],
        "errors": [("Only one sheet is converted", "The first sheet is used. Move the sheet you need to the front and upload again."), ("Dates look different", "Dates are written in a standard format. Use Change Column Type if you need another."), ("Formulas show values only", "That is expected; CSV stores values, not formulas.")],
        "faqs": [("Does it support .xls and .xlsx?", "Yes, both."), ("Does it keep multiple sheets?", "No. CSV holds one table."), ("Is my file stored?", _PRIVACY)],
        "related": ["csv-to-excel", "csv-to-json", "trim-whitespace", "remove-empty-rows"],
    },
    "csv-to-json": {
        "about": [
            "CSV to JSON turns each row of a spreadsheet into a JSON object, producing an array of records ready for web apps, APIs and scripts. Column headers become the keys.",
            "It saves you from writing a conversion script when you just need data in JSON for a quick test or an import.",
        ],
        "uses": [("API testing", "Create sample payloads from a spreadsheet."), ("Web development", "Load tabular data into a front end."), ("Data hand-off", "Give developers your data in the format they prefer."), ("Config and seed data", "Generate records for apps and databases.")],
        "steps": ["Upload your CSV or TSV file.", "Check the preview.", "Press Convert to JSON.", "Download the .json file."],
        "errors": [("Duplicate or blank headers", "Rename columns first so each key is unique and meaningful."), ("Numbers become text", "Use Change Column Type before converting to control types."), ("Nested data is needed", "This tool produces flat records; nesting must be added in code.")],
        "faqs": [("What shape is the output?", "A JSON array where each item is one row."), ("Can I convert JSON back?", "Yes, with JSON to CSV."), ("Is my file stored?", _PRIVACY)],
        "related": ["json-to-csv", "csv-to-excel", "rename-columns", "change-data-type"],
    },
    "json-to-csv": {
        "about": [
            "JSON to CSV flattens an array of JSON records into a table you can open in Excel or import elsewhere. Each object becomes a row and each key becomes a column.",
            "It is helpful when an API or export gives you JSON but the person who needs the data works in spreadsheets.",
        ],
        "uses": [("Reading API output", "Open API data in a spreadsheet."), ("Data analysis", "Sort, filter and chart JSON data."), ("Importing into accounting or CRM tools", "Most want CSV."), ("Auditing exports", "Inspect records row by row.")],
        "steps": ["Upload a JSON file containing an array of records.", "Check the preview.", "Press Convert to CSV.", "Download the CSV."],
        "errors": [("The file is not an array", "Wrap your records in a JSON array: [ {...}, {...} ]."), ("Nested objects appear as text", "Flatten them in the source or split them with Split Column."), ("Missing keys leave blanks", "Records without a key get an empty cell, which is expected.")],
        "faqs": [("Does it handle nested JSON?", "Top-level keys become columns; deeper levels are kept as text."), ("Can I convert big files?", "Up to the upload size limit."), ("Is my file stored?", _PRIVACY)],
        "related": ["csv-to-json", "csv-to-excel", "split-column", "rename-columns"],
    },
    # ------------------------------------------------------------ clean tools
    "remove-duplicates": {
        "about": [
            "Remove Duplicate Rows deletes rows that are exact copies of an earlier row, keeping the first one. Duplicates sneak in when exports are merged, when a report is downloaded twice, or when a form is submitted twice.",
            "Cleaning them out before totals, charts or imports prevents double counting.",
        ],
        "uses": [("Merged exports", "Combine two downloads without repeated rows."), ("Mailing lists", "Avoid contacting the same person twice."), ("Financial data", "Stop the same transaction being counted twice."), ("Before charts", "Keep counts accurate.")],
        "steps": ["Upload your file.", "Check the preview.", "Press Remove Duplicates.", "Download the cleaned file."],
        "errors": [("Near duplicates remain", "Only exact copies are removed. Trim whitespace and fix capitalisation first."), ("Too many rows removed", "Rows identical in every column are removed. Add an ID column if some rows should stay."), ("Order changed", "The first occurrence is kept in its original position.")],
        "faqs": [("Which copy is kept?", "The first one."), ("Does it check one column only?", "It compares entire rows."), ("Is my file stored?", _PRIVACY)],
        "related": ["trim-whitespace", "remove-empty-rows", "sort-rows", "find-replace"],
    },
    "remove-empty-rows": {
        "about": [
            "Remove Empty Rows deletes rows where every cell is blank. Exports often end with empty lines or have gaps between sections that break sorting, filtering and imports.",
            "Rows that have even one value are kept, so no data is lost.",
        ],
        "uses": [("Cleaning exports", "Remove blank spacer rows."), ("Before imports", "Many importers reject empty lines."), ("Before charts", "Blank rows distort counts."), ("After copy and paste", "Tidy up pasted tables.")],
        "steps": ["Upload your file.", "Check the preview.", "Press Remove Empty Rows.", "Download the result."],
        "errors": [("Rows with spaces remain", "Cells holding only spaces are not empty. Run Trim Whitespace first."), ("Rows with a single value remain", "Only fully blank rows are removed."), ("Nothing changed", "Your file had no fully empty rows.")],
        "faqs": [("Does it remove partly empty rows?", "No."), ("Will it change my columns?", "No."), ("Is my file stored?", _PRIVACY)],
        "related": ["remove-empty-columns", "trim-whitespace", "remove-duplicates", "fill-missing-values"],
    },
    "remove-empty-columns": {
        "about": [
            "Remove Empty Columns deletes columns that contain no data at all. Wide exports often include dozens of unused fields that make files hard to read and slow to import.",
            "Only columns that are blank in every row are removed.",
        ],
        "uses": [("Simplifying exports", "Drop unused fields."), ("Smaller files", "Cut file size before sharing."), ("Easier reading", "See only the data that exists."), ("Cleaner imports", "Avoid mapping empty fields.")],
        "steps": ["Upload your file.", "Check the preview.", "Press Remove Empty Columns.", "Download the result."],
        "errors": [("A column with spaces remains", "Run Trim Whitespace first so blank-looking cells become empty."), ("A needed column disappeared", "It was fully blank. Keep a copy of the original if you need empty template columns."), ("Nothing changed", "Every column held at least one value.")],
        "faqs": [("Are headers kept?", "Yes, for the columns that stay."), ("Does it remove partly empty columns?", "No."), ("Is my file stored?", _PRIVACY)],
        "related": ["remove-empty-rows", "trim-whitespace", "rename-columns", "csv-to-excel"],
    },
    "trim-whitespace": {
        "about": [
            "Trim Whitespace removes leading and trailing spaces from every text cell. Hidden spaces make identical-looking values different, which breaks lookups, duplicate detection and imports.",
            "It is a good first step before almost any other cleaning task.",
        ],
        "uses": [("Before removing duplicates", "Make duplicates match."), ("Before lookups", "Ensure keys match exactly."), ("Cleaning copied data", "Fix pasted values."), ("Importing", "Avoid rejected rows caused by stray spaces.")],
        "steps": ["Upload your file.", "Check the preview.", "Press Trim Whitespace.", "Download the result."],
        "errors": [("Spaces inside values remain", "Only leading and trailing spaces are removed. Use Find & Replace for inner spaces."), ("Non-breaking spaces remain", "Replace them with Find & Replace."), ("Numbers did not change", "Numeric cells have no spaces to trim.")],
        "faqs": [("Does it change numbers?", "No, only text cells."), ("Does it change capitalisation?", "No."), ("Is my file stored?", _PRIVACY)],
        "related": ["remove-duplicates", "find-replace", "remove-empty-rows", "fill-missing-values"],
    },
    "fill-missing-values": {
        "about": [
            "Fill Missing Values replaces blank cells in a column with a value you choose, or drops the rows that have blanks. Gaps cause errors in imports, totals and charts.",
            "Pick the column, choose how to fill and apply.",
        ],
        "uses": [("Defaults for imports", "Put a standard value like Unknown where data is missing."), ("Zero for totals", "Replace blanks in number columns with 0."), ("Dropping incomplete rows", "Remove records that lack a key field."), ("Preparing charts", "Avoid gaps.")],
        "steps": ["Upload your file.", "Choose the column.", "Choose how to fill, or type a custom value.", "Apply and download the result."],
        "errors": [("Cells with spaces are not filled", "Trim Whitespace first so they count as blank."), ("Wrong type after filling", "Use Change Column Type to convert the column."), ("Rows disappeared", "The drop option removes rows with blanks in that column.")],
        "faqs": [("How can missing values be filled?", "With the mean, median, most common value or a custom value you type, or by dropping rows that have a blank in that column."), ("Does it change other columns?", "No, only the selected column."), ("Is my file stored?", _PRIVACY)],
        "related": ["trim-whitespace", "change-data-type", "remove-empty-rows", "filter-rows"],
    },
    "find-replace": {
        "about": [
            "Find & Replace changes text across one column or the whole sheet. You can match case and choose whole cell matches, so you replace exactly what you mean.",
            "It is useful for standardising names, fixing typos in exports and removing characters that break imports.",
        ],
        "uses": [("Standardising categories", "Turn NY and New York into one value."), ("Removing symbols", "Strip dollar signs or stray characters."), ("Fixing typos", "Correct repeated mistakes."), ("Preparing imports", "Match the values the target system expects.")],
        "steps": ["Upload your file.", "Choose a column or all text columns.", "Enter the text to find and its replacement.", "Set match options, apply, and download."],
        "errors": [("Too many cells changed", "Turn on whole cell matching or match case."), ("Nothing was replaced", "Check capitalisation and spaces; use Trim Whitespace first."), ("Numbers did not change", "Only text is searched. Convert the column to text first.")],
        "faqs": [("Is it case sensitive?", "Only when Match case is ticked."), ("Can I use wildcards?", "No, matching is plain text."), ("Is my file stored?", _PRIVACY)],
        "related": ["trim-whitespace", "change-data-type", "rename-columns", "split-column"],
    },
    # ------------------------------------------------------------ transform tools
    "change-data-type": {
        "about": [
            "Change Column Type converts a column to text, integer, decimal, boolean or date. The right type matters: numbers stored as text will not sort or sum, and dates stored as text cannot be filtered by month.",
            "Pick a column, choose the target type and apply.",
        ],
        "uses": [("Fixing numbers stored as text", "Make columns sortable and summable."), ("Standardising dates", "Convert mixed date formats."), ("Keeping codes intact", "Convert to text to preserve leading zeros."), ("True/false flags", "Convert yes/no columns to booleans.")],
        "steps": ["Upload your file.", "Choose the column.", "Choose the target type.", "Apply and download the result."],
        "errors": [("Some values became blank", "They could not be parsed as the target type. Clean them with Find & Replace first."), ("Dates are misread", "Ambiguous formats like 03/04/2026 depend on region. Standardise them first."), ("Leading zeros disappeared", "Convert to text before saving as a number.")],
        "faqs": [("Can I convert several columns?", "One column per run; apply again for the next."), ("Does it change the original?", "No, you download a new file."), ("Is my file stored?", _PRIVACY)],
        "related": ["find-replace", "fill-missing-values", "sort-rows", "visualize"],
    },
    "rename-columns": {
        "about": [
            "Rename Columns lets you change header names in one step. Clear, consistent headers make files easier to read and are often required by import tools.",
            "Edit as many names as you need and download the result.",
        ],
        "uses": [("Matching import templates", "Use the names a system expects."), ("Clearer reports", "Replace cryptic export headers."), ("Consistency", "Keep names the same across files."), ("Preparing JSON", "Headers become keys.")],
        "steps": ["Upload your file.", "Type new names for the columns you want to change.", "Apply the rename.", "Download the result."],
        "errors": [("Two columns have the same name", "Give each column a unique name."), ("Import still fails", "Check the exact capitalisation the target expects."), ("Spaces in names", "Some tools prefer underscores; rename accordingly.")],
        "faqs": [("Does it change the data?", "No, only headers."), ("Can I reorder columns?", "No."), ("Is my file stored?", _PRIVACY)],
        "related": ["csv-to-json", "split-column", "remove-empty-columns", "change-data-type"],
    },
    "split-column": {
        "about": [
            "Split Column breaks a text column into several columns using a delimiter such as a comma, space or dash. It handles full names, addresses, tags and combined codes.",
            "The new columns are inserted right after the original, which is kept, so you can check the result.",
        ],
        "uses": [("First and last names", "Split a full name on a space."), ("Addresses", "Separate city, state and ZIP."), ("Combined codes", "Split SKU-size-colour."), ("Tag lists", "Break comma-separated values apart.")],
        "steps": ["Upload your file.", "Choose the column.", "Enter the delimiter.", "Apply and download the result."],
        "errors": [("Rows have different numbers of parts", "Shorter rows leave blanks in the extra columns."), ("The delimiter is not found", "Check the exact character and spacing."), ("Names with middle names split unevenly", "Review the result and combine columns as needed.")],
        "faqs": [("How many columns can it create?", "Up to five parts per cell, named after the original column (for example Name_1, Name_2). Anything beyond the fifth part stays together in the last column."), ("Is the original column kept?", "Yes."), ("Is my file stored?", _PRIVACY)],
        "related": ["find-replace", "rename-columns", "trim-whitespace", "json-to-csv"],
    },
    # ------------------------------------------------------------ organize tools
    "sort-rows": {
        "about": [
            "Sort Rows orders your data by any column, ascending or descending. Numbers sort numerically and text alphabetically.",
            "Sorting is the fastest way to find the biggest, smallest, oldest or newest records.",
        ],
        "uses": [("Finding top items", "Sort by amount, descending."), ("Chronological order", "Sort by date."), ("Alphabetical lists", "Sort names A to Z."), ("Spotting outliers", "Check the ends of a sorted column.")],
        "steps": ["Upload your file.", "Choose the column.", "Choose ascending or descending.", "Apply and download the result."],
        "errors": [("Numbers sort like text (1, 10, 2)", "Convert the column with Change Column Type first."), ("Dates sort wrongly", "Convert to a date type first."), ("Blank cells at the end", "Blanks are placed last; fill them if needed.")],
        "faqs": [("Can I sort by two columns?", "Sort by the secondary column first, then the primary column."), ("Does it change values?", "No, only order."), ("Is my file stored?", _PRIVACY)],
        "related": ["filter-rows", "change-data-type", "remove-duplicates", "visualize"],
    },
    "filter-rows": {
        "about": [
            "Filter Rows keeps only the rows that match a condition, such as a status equal to Paid or an amount greater than 100. Everything else is removed from the output.",
            "Use it to pull out the part of a large export that you need.",
        ],
        "uses": [("One customer or product", "Keep rows where a column equals a value."), ("Date ranges", "Keep rows after a date."), ("Large amounts", "Keep amounts above a threshold."), ("Text matches", "Keep rows containing a word.")],
        "steps": ["Upload your file.", "Choose the column and condition.", "Enter the value.", "Apply and download the filtered file."],
        "errors": [("No rows left", "The condition matched nothing. Check spelling, capitalisation and spaces."), ("Number comparisons behave oddly", "Convert the column to a number first."), ("Need several conditions", "Apply filters one after another on the result.")],
        "faqs": [("Can I combine conditions?", "Run the tool again on the filtered file."), ("Is the original changed?", "No."), ("Is my file stored?", _PRIVACY)],
        "related": ["sort-rows", "remove-duplicates", "change-data-type", "visualize"],
    },
    # ------------------------------------------------------------ analyze tools
    "visualize": {
        "about": [
            "Visualize turns a column, or two columns, into a bar, line, pie, scatter or histogram chart. It also shows quick statistics for the data so you can see what a file contains before you work on it.",
            "It is meant for fast exploration, not for finished dashboards.",
        ],
        "uses": [("Seeing distributions", "Use a histogram on amounts."), ("Comparing categories", "Use a bar chart by category."), ("Trends over time", "Use a line chart on dates."), ("Relationships", "Use a scatter plot of two number columns.")],
        "steps": ["Upload your file.", "Choose the chart type.", "Choose the column or columns.", "Build the chart."],
        "errors": [("The chart is empty", "The selected column may contain text where numbers are required. Use Change Column Type."), ("Too many categories", "Filter the data first so the chart stays readable."), ("Dates are out of order", "Sort by date before charting.")],
        "faqs": [("Can I download the chart?", "Use your browser to save or copy the image."), ("Which chart should I use?", "Bars for categories, lines for time, histograms for spread, scatter for two numbers."), ("Is my file stored?", _PRIVACY)],
        "related": ["filter-rows", "sort-rows", "change-data-type", "csv-to-excel"],
    },
}
