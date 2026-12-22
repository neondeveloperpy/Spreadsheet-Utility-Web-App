"""Page-specific copy for the converter landing pages.

Every page needs content that only makes sense for *that* marketplace or bank:
how its columns are treated, the mistakes people hit with it, and its FAQs.
The expected headers and sample file are generated from the real sample files
in `app/samples`, so they can never drift from what the converter accepts.

Account names below are the defaults from Settings; users can change them.
"""
from __future__ import annotations

from typing import TypedDict


class PageContent(TypedDict):
    meta: str
    answer: str
    mapping: list[tuple[str, str, str]]
    errors: list[tuple[str, str]]
    faqs: list[tuple[str, str]]


CONTENT: dict[str, PageContent] = {
    # ------------------------------------------------------------------ Etsy
    "etsy": {
        "meta": "Convert an Etsy Payment Account or Sold Orders CSV into a balanced QuickBooks Online or Xero journal. Fees, shipping, tax and refunds split out; deposit rows skipped.",
        "answer": (
            "Upload your Etsy Payment Account CSV (or the Sold Orders CSV) and download a QuickBooks Online "
            "or Xero journal where each day's sales, fees, shipping, tax and refunds balance against the net "
            "payout. Etsy's own deposit rows are skipped so the money is not counted twice."
        ),
        "mapping": [
            ("Amount on Sale rows", "Gross sales", "Credit · Marketplace Sales"),
            ("Fees & Taxes (and Fee, Listing, Marketing, Ads rows)", "Etsy fees: listing, transaction, processing, ads", "Debit · Merchant Processing Fees"),
            ("Shipping or label rows", "Shipping collected from buyers", "Credit · Shipping Income"),
            ("Tax or VAT rows", "Sales tax collected", "Credit · Sales Tax Payable"),
            ("Refund rows", "Refunds to buyers", "Debit · Refunds and Allowances"),
            ("Net", "What actually reaches your bank", "Debit · Business Checking"),
            ("Deposit and Payout rows", "Skipped to avoid double counting", "No journal line"),
        ],
        "errors": [
            ("The journal total does not match the deposit in my bank", "Etsy releases funds in batches. Upload the Payment Account CSV for the exact date range of the deposit, then enter the bank amount in the reconciliation box."),
            ("Fees look too high compared with the Etsy dashboard", "Offsite Ads and listing fees appear as separate rows. They are all included in fees, so compare against the dashboard's total fees, not only transaction fees."),
            ("QuickBooks says the account does not exist", "Account names in the file must match your chart of accounts exactly. Set them once in Settings before exporting."),
        ],
        "faqs": [
            ("Which Etsy file should I download?", "Use the Payment Account CSV (Shop Manager, Finances, Payment Account) for a month-close, or the Sold Orders CSV if you only need order-level totals. This converter reads both layouts."),
            ("Does it handle Etsy refunds and partial fee credits?", "Yes. Refund rows go to your refunds account, and a fee credit that comes back with a refund reduces fees instead of inflating sales."),
            ("Is my Etsy data stored?", "No. Your upload and the generated journal are deleted from the server as soon as you download."),
        ],
    },
    # ---------------------------------------------------------------- Amazon
    "amazon": {
        "meta": "Convert an Amazon Seller Central settlement or date-range CSV into QuickBooks and Xero journals. FBA fees, selling fees, promotions and marketplace facilitator tax separated.",
        "answer": (
            "Upload an Amazon Date Range report or Settlement flat file and get a QuickBooks Online or Xero journal "
            "with product sales, shipping credits, FBA and selling fees, promotions, refunds and marketplace "
            "facilitator tax separated and balanced against the settlement total."
        ),
        "mapping": [
            ("product sales + promotional rebates", "Gross sales, net of promotions", "Credit · Marketplace Sales"),
            ("shipping credits", "Shipping collected", "Credit · Shipping Income"),
            ("sales tax collected + Marketplace Facilitator Tax", "Tax collected for states", "Credit · Sales Tax Payable"),
            ("selling fees + fba fees + other transaction fees", "All Amazon fees combined", "Debit · Merchant Processing Fees"),
            ("Refund rows (type = Refund)", "Refunded sales, shipping and tax", "Debit · Refunds and Allowances"),
            ("total", "Settlement amount paid out", "Debit · Business Checking"),
            ("Transfer and Deposit rows", "Skipped to avoid double counting", "No journal line"),
        ],
        "errors": [
            ("My settlement total does not match the bank deposit", "A settlement can span two deposits or include a reserve. Check the payout reconciliation panel: any gap between the formula and the reported total is posted to Marketplace Adjustments."),
            ("Sales tax looks too low", "Amazon remits marketplace facilitator tax itself. It is still listed in the file, so it is included in the tax line; compare with the Tax Collection report."),
            ("The report has no 'selling fees' column", "Use the Date Range or Settlement report, not the Orders report. The converter needs fee columns to build a balanced entry."),
        ],
        "faqs": [
            ("Which Amazon report works?", "The Seller Central Date Range report (with product sales and selling fees columns) and the settlement flat file with transaction-type and amount-description columns are both supported."),
            ("How are FBA fees treated?", "FBA, selling and other transaction fees are added together into one fees line, so your expense account stays tidy. The Excel export keeps the underlying rows."),
            ("Can I use it for several months at once?", "Yes. Entries are grouped by date, so one file with a whole month produces one journal entry per day."),
        ],
    },
    # --------------------------------------------------------------- Shopify
    "shopify": {
        "meta": "Convert a Shopify Payments payout transactions or payout summary CSV into QuickBooks Online and Xero journals, with charges, refunds, adjustments and fees split out.",
        "answer": (
            "Upload your Shopify Payments Payout Transactions CSV (or a Payout Summary) and download a QuickBooks "
            "Online or Xero journal. Charges, refunds, adjustments and processing fees are separated, and the "
            "payout total is checked against the net you enter from your bank."
        ),
        "mapping": [
            ("Amount on charge rows", "Gross sales (tax and shipping carved out when present)", "Credit · Marketplace Sales"),
            ("Fee", "Shopify Payments processing fees", "Debit · Merchant Processing Fees"),
            ("refund, chargeback and dispute rows", "Refunds and chargebacks", "Debit · Refunds and Allowances"),
            ("Net", "Payout amount", "Debit · Business Checking"),
            ("Charges / Refunds / Adjustments / Fees / Total (summary file)", "Same split from the payout summary layout", "Mapped to the same accounts"),
        ],
        "errors": [
            ("Payout Transactions and Payout Summary look different", "Both layouts are accepted. The transactions export has one row per charge; the summary has one row per payout with Charges, Refunds, Fees and Total columns."),
            ("The payout in my bank is split over two days", "Export transactions by Payout ID so each journal matches a single bank deposit."),
            ("Orders paid with PayPal or gift cards are missing", "Only Shopify Payments transactions appear in a payout file. Export those payment gateways separately if you need them."),
        ],
        "faqs": [
            ("Where do I find the Shopify payout CSV?", "In Shopify admin open Finances, then Payouts, choose a payout and export its transactions. The Payout Summary export is on the same page."),
            ("Does it include sales tax?", "If your export has a Tax column it is posted to your sales tax payable account. A standard payout transactions file has none, so tax stays inside the sales line."),
            ("Can I change the account names?", "Yes. Open Settings once; the names are kept in your browser and applied to every export."),
        ],
    },
    # ---------------------------------------------------------------- Stripe
    "stripe": {
        "meta": "Convert a Stripe Balance Transactions CSV into a balanced QuickBooks Online or Xero journal. Charges, refunds and fees separated; payout transfer rows excluded.",
        "answer": (
            "Upload a Stripe Balance Transactions export and download a journal where charges, refunds and Stripe "
            "fees are posted separately and balance against the net amount. Payout rows are excluded because "
            "they only move money you have already counted."
        ),
        "mapping": [
            ("Amount on charge and payment rows", "Gross revenue", "Credit · Marketplace Sales"),
            ("Fee", "Stripe processing fees", "Debit · Merchant Processing Fees"),
            ("refund, payment_refund, adjustment rows", "Refunds and adjustments", "Debit · Refunds and Allowances"),
            ("Net", "Amount that moves to your Stripe balance", "Debit · Business Checking"),
            ("payout, payout_cancel, payout_failure", "Skipped so deposits are not counted twice", "No journal line"),
        ],
        "errors": [
            ("Totals are off by the payout amount", "Make sure the export is Balance transactions, not Payouts. Payout rows are skipped on purpose."),
            ("A refunded fee shows a negative fee", "Stripe returns the fee on some refunds. It is kept as a negative fee so the fees account reflects the true cost."),
            ("Amounts are not in USD", "The converter does not convert currencies. Export one currency at a time and set the currency code in Settings."),
        ],
        "faqs": [
            ("Which Stripe export should I use?", "Dashboard, Reports, Balance, then download the balance transactions as CSV. The default columns (id, Type, Created, Amount, Fee, Net) are enough."),
            ("Does it handle Stripe Connect or subscriptions?", "Any row with Type, Amount, Fee and Net is read. Descriptions are carried into the journal so subscription lines stay recognisable."),
            ("How is it different from Stripe's own accounting sync?", "This is a one-off file converter with no account connection, useful when you want to review and import yourself."),
        ],
    },
    # ------------------------------------------------------------ TikTok Shop
    "tiktok-shop": {
        "meta": "Convert TikTok Shop settlement statements into balanced QuickBooks and Xero journals: gross sales, shipping, sales tax, commissions and customer refunds separated.",
        "answer": (
            "Upload a TikTok Shop settlement or statement CSV from Seller Center and download a QuickBooks Online "
            "or Xero journal. Gross sales, shipping, sales tax, total fees and refunds are separated, and the "
            "formula is checked against TikTok's settlement amount."
        ),
        "mapping": [
            ("Gross Sales (or Total revenue)", "Sales before fees", "Credit · Marketplace Sales"),
            ("Shipping Fee", "Shipping collected", "Credit · Shipping Income"),
            ("Sales Tax", "Tax collected", "Credit · Sales Tax Payable"),
            ("Total Fees (or Platform Commission, TikTok Commission Fee)", "Commissions and platform fees", "Debit · Merchant Processing Fees"),
            ("Customer Refund", "Refunds to customers", "Debit · Refunds and Allowances"),
            ("Total Settlement Amount", "Payout to your bank", "Debit · Business Checking"),
        ],
        "errors": [
            ("QuickBooks rejects the TikTok CSV I tried to import directly", "TikTok's statement is not in journal format. Convert it here first so every entry has a date, account and matching debit and credit."),
            ("Settlement amount differs from the formula", "Affiliate commissions or shipping subsidies are sometimes netted by TikTok. The difference is posted to Marketplace Adjustments and flagged in the check."),
            ("Dates are in the wrong format", "Exports use Statement Date or Order settled time. Output dates are YYYY-MM-DD; choose that format in the import wizard."),
        ],
        "faqs": [
            ("Which TikTok Shop report do I need?", "Finance, then Statements in Seller Center. Download the statement with order-level settlement details."),
            ("Are affiliate fees included?", "If they are inside the fee columns that TikTok exports they are included; otherwise they surface as the adjustment between formula net and settlement."),
            ("Can I import the result into Xero?", "Yes. Choose the Xero Manual Journal CSV format and import it under Accounting, Manual journals."),
        ],
    },
    # --------------------------------------------------------------- Whatnot
    "whatnot": {
        "meta": "Convert a Whatnot seller ledger or livestream payout CSV into QuickBooks and Xero journals, with commission, processing fees, shipping, sales tax and refunds split out.",
        "answer": (
            "Upload your Whatnot seller ledger CSV and download a QuickBooks Online or Xero journal. Sale price, "
            "shipping, sales tax, commission, processing fees and refunds are separated per day, with the net "
            "earnings checked before you download."
        ),
        "mapping": [
            ("Sale Price (or Gross Amount)", "Livestream and listing sales", "Credit · Marketplace Sales"),
            ("Shipping", "Shipping paid by buyers", "Credit · Shipping Income"),
            ("Sales Tax", "Tax collected", "Credit · Sales Tax Payable"),
            ("Commission Fee + Processing Fee", "Whatnot commission and payment processing, combined", "Debit · Merchant Processing Fees"),
            ("Refund", "Cancelled and refunded orders", "Debit · Refunds and Allowances"),
            ("Net Earnings", "Payout to your bank", "Debit · Business Checking"),
        ],
        "errors": [
            ("QuickBooks shows 'line account invalid' errors on my Whatnot file", "The raw ledger has no accounts. Convert it here so each line carries an account name that exists in your chart of accounts."),
            ("Commission looks different from the app", "Whatnot lists commission and processing separately. They are added together here; the Excel export keeps both columns."),
            ("Cancelled orders reduce sales", "Cancellations appear as refunds. They post to the refunds account rather than lowering gross sales, which keeps your top line honest."),
        ],
        "faqs": [
            ("Where do I get the Whatnot ledger?", "From the seller hub, export your payouts or sales ledger as CSV for the month you are closing."),
            ("Does it work for non-livestream sales?", "Yes. Any row with a sale price, fees and net earnings is read, whether it came from a show or a listing."),
            ("How are sales tax lines handled?", "Marketplace-collected tax is posted to your sales tax payable account so it does not inflate income."),
        ],
    },
    # ----------------------------------------------------------------- Faire
    "faire": {
        "meta": "Convert Faire wholesale payout CSVs into QuickBooks Online and Xero journals. Order totals, Faire commission, payout fees, shipping and returns separated.",
        "answer": (
            "Upload a Faire payout export and download a QuickBooks Online or Xero journal. Wholesale order totals, "
            "Faire commission, payout fees, shipping, tax and returns are separated and balanced against the net "
            "payout."
        ),
        "mapping": [
            ("Order Total (or Subtotal)", "Wholesale sales", "Credit · Marketplace Sales"),
            ("Shipping", "Shipping charged", "Credit · Shipping Income"),
            ("Tax", "Tax collected", "Credit · Sales Tax Payable"),
            ("Faire Commission + Payout Fee", "Commission and payout charges, combined", "Debit · Merchant Processing Fees"),
            ("Refunds (or Returns)", "Returned wholesale orders", "Debit · Refunds and Allowances"),
            ("Net Payout", "Amount deposited", "Debit · Business Checking"),
        ],
        "errors": [
            ("Net payout is lower than order total minus commission", "Faire deducts payout fees and returns from the same deposit. Both are included, so compare against the Payout Fee column."),
            ("One order appears in two payouts", "Partial shipments pay out separately. Each row is posted on its own payout date, so nothing is double counted."),
            ("Commission shows a different percentage per order", "Faire's rate varies for retailers you brought yourself. The converter uses the commission amount in your file, not a fixed rate."),
        ],
        "faqs": [
            ("Is this for wholesale sellers only?", "It reads Faire's brand payout export, so yes: it is built for brands receiving payouts from retailers."),
            ("Can I add my own wholesale terms?", "Net terms do not change the payout file. Use the invoices converter if you also need PDF invoices for retailers."),
            ("Will it separate returns from commission refunds?", "Returns go to your refunds account. A commission credit tied to a return reduces fees instead."),
        ],
    },
    # --------------------------------------------------------------- Gumroad
    "gumroad": {
        "meta": "Convert Gumroad sales CSVs into QuickBooks and Xero journals. Gumroad fees, affiliate fees, VAT or sales tax and refunded sales separated for clean creator books.",
        "answer": (
            "Upload your Gumroad sales CSV and download a QuickBooks Online or Xero journal. Price, Gumroad fees, "
            "affiliate fees, VAT or sales tax and refunds are separated, so creator earnings reconcile to the "
            "payout you received."
        ),
        "mapping": [
            ("Price", "Product sales", "Credit · Marketplace Sales"),
            ("Shipping", "Physical product shipping", "Credit · Shipping Income"),
            ("Sales Tax (or VAT)", "Tax Gumroad collected", "Credit · Sales Tax Payable"),
            ("Gumroad Fee + Affiliate Fee", "Platform and affiliate costs, combined", "Debit · Merchant Processing Fees"),
            ("Refunded (Yes/No or amount)", "A Yes flag refunds the full price", "Debit · Refunds and Allowances"),
            ("Creator Earnings", "Net amount for you", "Debit · Business Checking"),
        ],
        "errors": [
            ("Refunded sales still count as income", "The Refunded column can be Yes/No or an amount. Both forms are read; a Yes refunds the full price."),
            ("EU VAT does not match my payout", "Gumroad collects VAT as merchant of record. It is posted to your tax payable account so income is not overstated."),
            ("Earnings differ from the formula", "Currency conversion rounding is the usual cause. The small difference goes to Marketplace Adjustments and is shown in the checks."),
        ],
        "faqs": [
            ("Which Gumroad export do I use?", "Export your sales from the Sales page as CSV. It includes price, fees and creator earnings per sale."),
            ("Does it work for subscriptions and memberships?", "Each charge is a row, so recurring sales are read like any other sale."),
            ("Do I need an account to use it?", "No account is needed, and your file is deleted as soon as you download the result."),
        ],
    },
    # ------------------------------------------------------------------ eBay
    "ebay": {
        "meta": "Convert an eBay Seller Hub transaction report into a balanced QuickBooks Online or Xero journal. Final value fees, shipping labels, ad fees and refunds separated.",
        "answer": (
            "Upload the Transaction report from eBay Seller Hub and download a QuickBooks Online or Xero journal. "
            "Item sales, shipping, final value fees, shipping labels, ad fees and refunds are separated per day, "
            "and payout rows are skipped so the same money is not counted twice."
        ),
        "mapping": [
            ("Item subtotal on Order rows", "Item sales", "Credit · Marketplace Sales"),
            ("Shipping and handling", "Shipping charged to the buyer", "Credit · Shipping Income"),
            ("Seller collected tax", "Tax you collected yourself", "Credit · Sales Tax Payable"),
            ("Final Value Fee (fixed and variable), international and other fee columns", "All eBay selling fees combined", "Debit · Merchant Processing Fees"),
            ("Shipping label, Promoted Listings and other fee rows", "Costs of selling", "Debit · Merchant Processing Fees"),
            ("Refund rows", "Refunded item and shipping, with fee credits netted off fees", "Debit · Refunds and Allowances"),
            ("Net amount", "What eBay pays you for the row", "Debit · Business Checking"),
            ("Payout and transfer rows", "Skipped to avoid double counting", "No journal line"),
        ],
        "errors": [
            ("Sales tax is missing from my journal", "eBay collects and remits sales tax itself in most US states. That tax is in the report as eBay collected tax and is not your money, so it is not posted. Only tax you collected yourself is posted."),
            ("My payout in the bank is a different amount", "eBay pays out in batches. Download the report for the exact payout date range and enter the bank deposit in the reconciliation box; payout rows themselves are ignored."),
            ("Shipping labels make my fees look high", "Labels bought through eBay are listed as their own rows and treated as selling costs. If you keep a separate shipping expense account, map it in Settings."),
        ],
        "faqs": [
            ("Which eBay report do I need?", "In Seller Hub choose Payments, Reports, then download the Transaction report as CSV for your date range. This is the file with Transaction creation date, Type and Net amount columns."),
            ("Does it handle partial refunds and fee credits?", "Yes. A refund row posts the refunded amount to your refunds account, and any fee returned by eBay reduces your fees instead of inflating sales."),
            ("Can it read the older Sales or Earnings reports?", "This converter is built for the Transaction report. If a different eBay report is rejected, send it through the Marketplace dropdown or tell us the layout you need."),
        ],
    },
    # --------------------------------------------------------------- Walmart
    "walmart": {
        "meta": "Convert a Walmart Marketplace reconciliation report into QuickBooks and Xero journals. Item sales, shipping, commission, fulfillment fees and refunds grouped per day.",
        "answer": (
            "Upload a Walmart Marketplace reconciliation report and download a QuickBooks Online or Xero journal. "
            "Walmart lists every commission, fee and refund on its own row; they are grouped into one balanced "
            "entry per day."
        ),
        "mapping": [
            ("Amount where Amount Type is Product Price (positive)", "Item sales", "Credit · Marketplace Sales"),
            ("Amount where Amount Type is Shipping Price (positive)", "Shipping charged", "Credit · Shipping Income"),
            ("Commission on Product / Commission on Shipping", "Walmart referral commission", "Debit · Merchant Processing Fees"),
            ("Fulfillment, advertising and other fee rows", "Other marketplace costs", "Debit · Merchant Processing Fees"),
            ("Negative Product Price or Shipping Price rows", "Refunds and returns", "Debit · Refunds and Allowances"),
            ("Positive commission on a refund", "Commission returned to you, reducing fees", "Credit side of fees"),
            ("Product Tax rows", "Skipped: Walmart remits marketplace facilitator tax", "No journal line"),
        ],
        "errors": [
            ("There are hundreds of rows for a few orders", "That is normal: Walmart puts each price, shipping and commission component on a separate row. The converter groups them by day so your journal stays short."),
            ("Total Payable in the report does not equal the journal total", "The report repeats Total Payable on every row for the whole period. Compare it with the net total in the reconciliation panel, not row by row."),
            ("Some fees are not recognised by name", "Any row that is not a product price, shipping or commission row is treated as a fee or adjustment so the journal still balances. Review them in the Excel export."),
        ],
        "faqs": [
            ("Which Walmart report should I use?", "In Seller Center open Analytics, Reports, Payment Statements (the Reconciliation report). Use the CSV for the payment period you are closing."),
            ("Does it include WFS fees?", "Yes. WFS fulfillment, storage and similar charges arrive as fee rows and are included in your fees line."),
            ("Why is sales tax not in the journal?", "Walmart collects and pays marketplace facilitator tax itself, so it is not part of your payout and does not belong in your books as income or liability."),
        ],
    },
    # -------------------------------------------------------------- Poshmark
    "poshmark": {
        "meta": "Convert a Poshmark sales report into a QuickBooks Online or Xero journal. Posh fees, returns and cancelled orders separated, with prepaid shipping and tax kept out of income.",
        "answer": (
            "Upload your Poshmark sales report and download a QuickBooks Online or Xero journal. Each order's "
            "sale price and Posh fee are posted per day, returned orders are reversed, and the prepaid shipping "
            "label and sales tax Poshmark handles stay out of your income."
        ),
        "mapping": [
            ("Item Price", "Sale price", "Credit · Marketplace Sales"),
            ("Poshmark Fee", "Flat fee under $15 or 20 percent above", "Debit · Merchant Processing Fees"),
            ("Status = Returned, Cancelled or Refunded", "Order reversed: price refunded, fee not charged", "Debit · Refunds and Allowances"),
            ("Net Earnings", "What reaches your Poshmark balance", "Debit · Business Checking"),
            ("Buyer Shipping and Sales Tax", "Paid to Poshmark, not your money; not posted", "No journal line"),
        ],
        "errors": [
            ("Net earnings do not match my bank withdrawal", "Poshmark holds earnings until delivery and you withdraw when you choose. Match the journal to earnings credited, then record the withdrawal as a transfer to your bank."),
            ("Returned orders still count as sales", "Orders with a Returned, Cancelled or Refunded status are reversed. If your report uses another word, check the Status column."),
            ("Fees look wrong on cheap items", "Poshmark charges a flat fee on items under $15. The converter uses the fee in your file, not a formula."),
        ],
        "faqs": [
            ("Where do I download my Poshmark sales?", "From your seller account's sales or earnings history. If your export names its columns differently, pick Poshmark in the Marketplace dropdown and the common aliases are accepted."),
            ("Is Poshmark shipping income?", "No. Poshmark sells the prepaid label to the buyer, so it is not your income, and the converter leaves it out."),
            ("Do I need to charge sales tax?", "Poshmark collects and remits sales tax on your behalf in states that require it. Check with an accountant for your own situation."),
        ],
    },
    # ----------------------------------------------------------------- Depop
    "depop": {
        "meta": "Convert a Depop sales export into a balanced QuickBooks Online or Xero journal. Payment processing fees, shipping charged, label costs and refunds separated.",
        "answer": (
            "Upload your Depop sales export and download a QuickBooks Online or Xero journal. Item price, "
            "shipping charged, payment processing and Depop fees, label costs and refunds are separated and "
            "balanced against your net payout."
        ),
        "mapping": [
            ("Item price", "Item sales", "Credit · Marketplace Sales"),
            ("Shipping charged", "Shipping paid by the buyer", "Credit · Shipping Income"),
            ("Depop fee, Payment processing fee, Marketplace fee, Boosting fee", "Depop selling and payment costs", "Debit · Merchant Processing Fees"),
            ("Shipping label cost", "Postage you paid", "Debit · Merchant Processing Fees"),
            ("Status = Refunded or Cancelled", "Item and shipping refunded, fees not charged", "Debit · Refunds and Allowances"),
            ("Net payout", "Amount paid to you", "Debit · Business Checking"),
            ("Sales tax", "Collected and remitted by Depop; not posted", "No journal line"),
        ],
        "errors": [
            ("Fees are lower than I expected", "Depop dropped its selling fee in some regions, leaving mostly payment processing. The converter uses the fee columns in your file."),
            ("Postage costs reduce my profit more than the shipping I charged", "Shipping charged and label cost are separate lines, so the Excel export shows whether you break even on postage."),
            ("Refunded sales still show in my report", "Refunded rows are reversed so the sale and the refund cancel out, instead of silently disappearing."),
        ],
        "faqs": [
            ("Which Depop file do I use?", "The sales or transaction history download from your Depop seller account. Pick Depop in the Marketplace dropdown if your column names differ from the sample."),
            ("Does it work for UK sellers?", "The column logic is currency-neutral, but account names and tax treatment are US-style defaults. Rename accounts in Settings and set your currency."),
            ("Are boosted listing fees included?", "Yes, when the export has a boosting fee column it is included in fees."),
        ],
    },
    # --------------------------------------------------------------- Mercari
    "mercari": {
        "meta": "Convert a Mercari sales report into QuickBooks Online and Xero journals. Selling fee, payment processing fee, shipping label costs and refunds separated.",
        "answer": (
            "Upload your Mercari sales report and download a QuickBooks Online or Xero journal. Sale price, "
            "the selling fee, the payment processing fee and any shipping label you paid for are separated, "
            "cancelled and refunded orders are reversed, and net proceeds are checked."
        ),
        "mapping": [
            ("Sale Price", "Item sales", "Credit · Marketplace Sales"),
            ("Selling Fee", "Mercari's commission on the sale", "Debit · Merchant Processing Fees"),
            ("Payment Processing Fee", "Card and payment handling", "Debit · Merchant Processing Fees"),
            ("Shipping Label Cost", "Postage you paid when selling with free shipping", "Debit · Merchant Processing Fees"),
            ("Status = Refunded, Cancelled or Returned", "Sale reversed; fees not charged", "Debit · Refunds and Allowances"),
            ("Net Proceeds", "What you keep from the order", "Debit · Business Checking"),
        ],
        "errors": [
            ("Net proceeds do not equal price minus the fees I see", "If you offer free shipping the label cost comes out of your proceeds. It is its own column and is included as a cost."),
            ("Orders are missing from the report", "Mercari reports cover orders that are completed. Orders still in transit appear in a later report."),
            ("Sales tax is not in the journal", "Mercari collects and remits sales tax itself, so it does not belong in your income or liabilities."),
        ],
        "faqs": [
            ("What are Mercari's fees?", "A selling fee plus a payment processing fee per sale. The exact percentages change, so this tool always uses the amounts in your file."),
            ("Can I withdraw earnings and still reconcile?", "Yes. Reconcile the journal to net proceeds, then record each withdrawal as a transfer into your bank."),
            ("Does it support the Mercari mobile report?", "Any CSV with Sale Price, Selling Fee and Payment Processing Fee columns works. Pick Mercari manually if the file has no brand-specific column."),
        ],
    },
    # ----------------------------------------------------------------- Chase
    "chase": {
        "meta": "Convert a Chase statement PDF into CSV, Excel or a QuickBooks and Xero journal. Reads text-based PDFs, then proves opening balance plus activity equals closing balance.",
        "answer": (
            "Upload a Chase checking or business statement PDF (a text PDF, not a scan) and download clean CSV, "
            "Excel, or a QuickBooks or Xero journal. The converter proves that the beginning balance plus the "
            "extracted transactions equals the ending balance before you download."
        ),
        "mapping": [
            ("Beginning Balance (statement summary)", "Opening balance for the proof", "Used in the balance check"),
            ("Date and Description columns", "One row per transaction", "CSV: Date, Description"),
            ("Amount (withdrawals shown as negatives)", "Deposits positive, withdrawals negative", "CSV: Amount, Type"),
            ("Lines containing fee or service charge", "Bank fees separated", "Debit · Merchant Processing Fees (journal export)"),
            ("Ending Balance (statement summary)", "Closing balance for the proof", "Used in the balance check"),
        ],
        "errors": [
            ("The PDF has no readable text", "Scanned or photographed statements need OCR, which this converter does not do. Download the PDF again from Chase online banking."),
            ("A transaction is missing", "Page breaks sometimes split a description. The balance proof fails when rows are missing, so you will see it before downloading."),
            ("The closing balance check fails by a few dollars", "Enter the ending balance from your statement in the optional proof box; a mismatch usually points to one missed or duplicated row."),
        ],
        "faqs": [
            ("Does it work with Chase business and personal statements?", "It reads text-based statement PDFs from checking accounts. The layouts differ slightly, and the balance check tells you if a statement was not read completely."),
            ("Can I import the output into QuickBooks?", "Choose the QuickBooks journal export, or use the clean CSV for the bank-feed upload mapping in QuickBooks."),
            ("Is my statement kept on your server?", "Only until you download. The PDF and results are then deleted."),
        ],
    },
    # ------------------------------------------------------ Bank of America
    "bank-of-america": {
        "meta": "Convert a Bank of America statement PDF or CSV into clean transactions for Excel, QuickBooks and Xero. Deposits, withdrawals and fees are separated and balances proven.",
        "answer": (
            "Upload a Bank of America statement PDF or CSV and download clean transactions as CSV, Excel, or a "
            "QuickBooks or Xero journal. Deposits, withdrawals and fees are separated, and total deposits minus "
            "withdrawals is checked against the statement."
        ),
        "mapping": [
            ("Deposits and other credits", "Money in", "CSV: positive Amount"),
            ("Withdrawals and other debits", "Money out", "CSV: negative Amount"),
            ("Service fees, overdraft and ATM fees", "Bank fees separated", "Debit · Merchant Processing Fees (journal export)"),
            ("Daily or running balance", "Kept per row when printed", "CSV: Balance"),
            ("Beginning and ending balance", "Balance proof", "Used in the check"),
        ],
        "errors": [
            ("Dates are missing the year", "Statements often print month and day only. The converter fills in the year printed on the statement and rolls it forward when a statement crosses New Year, but check January rows on December statements."),
            ("Withdrawals appear as positive numbers", "Some CSV exports list debits in a separate column. Both layouts are read and normalised to negative values."),
            ("Check images and summaries create junk rows", "Only rows with a date and an amount are kept. Check the preview before downloading."),
        ],
        "faqs": [
            ("Does it read the PDF or the CSV?", "Both. PDFs are read with a text extractor; CSV downloads from Bank of America go through the same normaliser."),
            ("Will it detect the bank on its own?", "Yes. The statement text is checked for the bank name and the matching reader is picked; you can override it."),
            ("Can I reconcile against a different ending balance?", "Yes. Type the closing balance you expect and the proof recalculates."),
        ],
    },
    # --------------------------------------------------------------- Mercury
    "mercury": {
        "meta": "Convert Mercury bank statement PDFs or CSV exports into spreadsheets and QuickBooks or Xero journals. UTC dates handled, wire fees separated, ending balance cross-checked.",
        "answer": (
            "Upload a Mercury statement PDF or CSV export and download transactions as CSV, Excel or a QuickBooks "
            "or Xero journal. UTC dates are normalised, wire and bank fees are classified, and the ending balance "
            "is cross-checked."
        ),
        "mapping": [
            ("Date (UTC)", "Transaction date, normalised to YYYY-MM-DD", "CSV: Date"),
            ("Description / Bank Description", "Counterparty or memo", "CSV: Description"),
            ("Amount", "Money in positive, money out negative", "CSV: Amount"),
            ("Wire fee and similar lines", "Classified as bank fees", "Debit · Merchant Processing Fees (journal export)"),
            ("Ending balance", "Cross-check against extracted activity", "Used in the check"),
        ],
        "errors": [
            ("Transactions show the wrong day", "Mercury exports use UTC, so late evening activity can fall on the next day. Dates are kept as exported; shift them in Excel if you book by local time."),
            ("Internal transfers appear as income", "Transfers between your own Mercury accounts show as credits and debits. Filter them in the Excel export before posting."),
            ("The CSV and PDF totals differ", "The CSV covers the dates you chose when exporting, the PDF covers the statement period. Use the same range for both."),
        ],
        "faqs": [
            ("Does Mercury offer its own QuickBooks sync?", "It does, but a file conversion is useful when you do not want to connect an account or need to review entries before they post."),
            ("Can I convert several months?", "Upload one statement at a time; each is checked against its own balances."),
            ("Is my banking data safe?", "Files are processed on a temporary basis and deleted as soon as you download. No account login is ever requested."),
        ],
    },
    # ----------------------------------------------------------- Wells Fargo
    "wells-fargo": {
        "meta": "Convert Wells Fargo business checking statement PDFs or CSVs into CSV, Excel and QuickBooks-ready files. Dates, descriptions, amounts and balances extracted and reconciled.",
        "answer": (
            "Upload a Wells Fargo business checking statement as a PDF or CSV and download structured CSV, Excel, "
            "or QuickBooks and Xero journals. Dates, descriptions, amounts and balances are extracted, and the "
            "statement's cash flow is checked before download."
        ),
        "mapping": [
            ("Date", "Transaction date", "CSV: Date"),
            ("Transaction detail", "Description, cleaned of line breaks", "CSV: Description"),
            ("Deposits/Credits and Withdrawals/Debits", "Signed into a single Amount column", "CSV: Amount"),
            ("Ending daily balance", "Kept when printed", "CSV: Balance"),
            ("Monthly service fee lines", "Classified as bank fees", "Debit · Merchant Processing Fees (journal export)"),
        ],
        "errors": [
            ("Deposits and withdrawals are in separate columns", "That layout is handled; they are combined into one signed amount so the file imports cleanly."),
            ("Descriptions wrap onto two lines", "Wrapped lines are joined into one description. Review long merchant names in the preview."),
            ("Some pages are images", "Image-only pages cannot be read. Download a fresh PDF from Wells Fargo Online instead of printing to PDF from a scan."),
        ],
        "faqs": [
            ("Does it support the Business Choice and Simple Business checking layouts?", "It reads the common text-based statement layout. The balance proof will warn you if a particular statement was not extracted completely."),
            ("Can I get the result as an Excel workbook?", "Yes. The Excel export includes the transactions and a reconciliation sheet."),
            ("What happens to my file afterwards?", "It is deleted from the server when you download, or automatically after a short time if you do not."),
        ],
    },
    # -------------------------------------------------------------- Invoices
    "csv-to-invoice": {
        "meta": "Turn an order or timesheet CSV into branded PDF invoices and packing slips in one ZIP. One PDF per order or customer, with arithmetic checked before you download.",
        "answer": (
            "Upload an order CSV or a timesheet CSV and download a ZIP of PDF invoices, plus matching packing slips "
            "for orders. Choose one PDF per order or per customer, and the totals are checked against your file "
            "before you download."
        ),
        "mapping": [
            ("Order ID / Order Date / Customer Name", "Invoice number, date and bill-to block", "Invoice header"),
            ("SKU, Description, Quantity, Unit Price", "Line items", "Invoice and packing slip lines"),
            ("Tax, Shipping, Discount", "Order-level adjustments", "Invoice totals"),
            ("Billing Address / Shipping Address", "Bill-to and ship-to", "Invoice and packing slip"),
            ("Hours and Rate (timesheet CSV)", "Hours multiplied by rate per task", "Invoice lines"),
        ],
        "errors": [
            ("My invoice shows my sample company details", "Open Settings and enter your business name, address and invoice prefix before exporting. They are stored in your browser."),
            ("Two customers ended up on one invoice", "Grouping is by order or customer name. Use one PDF per order, or make sure customer names are spelled consistently."),
            ("Totals differ from my export", "If your file has a Total column it is compared with the computed total; the check shows which side differs."),
        ],
        "faqs": [
            ("Can I add my logo?", "Branding is limited to name, address, colour and footer note today. Colour is set in Settings."),
            ("Does it handle timesheets?", "Yes. A file with Hours and Rate columns is detected as a timesheet and defaults to one invoice per client."),
            ("Are packing slips included?", "For order files, tick the packing slip option and each order also gets a matching slip in the ZIP."),
        ],
    },
    # ------------------------------------------------------------- Sales tax
    "sales-tax": {
        "meta": "Turn a Shopify, Etsy, WooCommerce or Square order CSV into sales tax by state: orders, sales, shipping and tax collected per state in Excel, with a tie-out check.",
        "answer": (
            "Upload your order export and download an Excel workbook with orders, sales, shipping and tax collected "
            "for each ship-to state, plus a state-by-month breakdown. A tie-out check proves the state totals equal "
            "the tax in your file."
        ),
        "mapping": [
            ("Shipping Province Code / Ship State", "Destination state (full names and codes both work)", "Tax by State: State"),
            ("Taxes / Sales Tax / Total Tax", "Tax collected on the order", "Tax by State: Tax Collected"),
            ("Subtotal", "Sales before shipping and tax", "Tax by State: Sales (Subtotal)"),
            ("Shipping", "Shipping charged", "Tax by State: Shipping"),
            ("Created at / Order Date", "Month for the state-by-month sheet", "By State and Month"),
            ("Name / Order ID", "One row per order, even when an order has several line items", "Orders"),
        ],
        "errors": [
            ("Orders show under 'Unknown / missing state'", "Those orders had no recognisable state, for example digital goods or a blank address. They are listed separately so the totals still tie."),
            ("Tax is double counted on multi-item orders", "Shopify only fills order totals on the first line. Exports that repeat tax on every line are detected and counted once, with a warning."),
            ("Billing state was used instead of shipping state", "If the file has no shipping state column the billing state is used, and the checks tell you. Sales tax is usually based on where the order ships."),
        ],
        "faqs": [
            ("Does this tell me what I owe each state?", "No. It summarises what you collected per state. Filing, thresholds and rates depend on each state, so confirm with your accountant or the state tax agency."),
            ("Which exports work?", "Any order file with a tax column and a state column. Shopify, Etsy sold orders, WooCommerce, Square and BigCommerce exports typically qualify."),
            ("What about orders outside the US?", "They are grouped under 'Outside the US' so they do not mix into your state totals."),
        ],
    },
}
