# Bank File Merger Agent

An intelligent agent powered by Google Gemini 2.5 Pro that merges multiple bank transaction files (CSV, XLS, XLSX) into a single standardized CSV file.

## Features

- **Multi-format Support**: Handles CSV, XLS, and XLSX files
- **AI-Powered Intelligence**: Uses Gemini 2.5 Pro to:
  - Extract bank names from filenames
  - Intelligently identify Date, Description, and Amount columns
  - Determine if transactions are spends (positive) or credits/refunds (negative)
- **Data Transformation**:
  - Reformats dates to `dd-mmm-yy` format
  - Standardizes amount signs (positive for spends, negative for credits)
  - Extracts only relevant fields, ignoring sensitive information
- **Merged Output**: Generates a single CSV with columns: Date, Bank Name, Description, Amount

## Requirements

- Python 3.8 or higher
- Google AI API key (for Gemini 2.5 Pro)

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd test_repo
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up your Gemini API key:
```bash
export GEMINI_API_KEY="your-api-key-here"
```

To get a Gemini API key:
- Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
- Sign in with your Google account
- Create a new API key

## Usage

### Basic Usage

Merge multiple bank files:
```bash
python bank_file_merger.py chase_jan.csv hsbc_feb.xlsx wells_fargo_mar.xls
```

This will create `merged_transactions.csv` in the current directory.

### Specify Output File

```bash
python bank_file_merger.py file1.csv file2.xlsx output_name.csv
```

### Using Wildcards

Merge all CSV files in a directory:
```bash
python bank_file_merger.py *.csv
```

Merge all supported files:
```bash
python bank_file_merger.py *.csv *.xlsx *.xls merged_output.csv
```

## Input File Requirements

### File Naming
- Filenames should contain the bank name (e.g., `chase_transactions.csv`, `HSBC-statement.xlsx`)
- The agent will intelligently extract the bank name

### File Content
Each file should contain transaction data with at least these fields (column names can vary):
- **Date**: Transaction date (various formats supported)
- **Description**: Purpose of the transaction
- **Amount**: Transaction amount (positive or negative)

Example input file formats:

**chase_jan.csv:**
```csv
Transaction Date,Description,Amount,Account Number
01/15/2024,Amazon Purchase,45.99,****1234
01/16/2024,Salary Deposit,-2500.00,****1234
01/17/2024,Coffee Shop,5.50,****1234
```

**hsbc_feb.xlsx:**
```
Date       | Merchant           | Debit  | Credit | Balance
-----------|--------------------|---------|---------|---------
2024-02-01 | Grocery Store     | 125.00 |        | 5000.00
2024-02-05 | Refund - Amazon   |        | 45.99  | 5045.99
```

## Output Format

The merged CSV will have exactly 4 columns:

```csv
Date,Bank Name,Description,Amount
15-Jan-24,Chase,Amazon Purchase,45.99
16-Jan-24,Chase,Salary Deposit,-2500.00
17-Jan-24,Chase,Coffee Shop,5.50
01-Feb-24,HSBC,Grocery Store,125.00
05-Feb-24,HSBC,Refund - Amazon,-45.99
```

### Output Specifications

- **Date**: Formatted as `dd-mmm-yy` (e.g., `15-Jan-24`)
- **Bank Name**: Extracted from filename
- **Description**: Transaction description/merchant
- **Amount**:
  - Positive numbers = money spent (purchases, fees, etc.)
  - Negative numbers = money credited (refunds, deposits, interest, etc.)

## How It Works

1. **File Reading**: Reads CSV, XLS, and XLSX files using pandas
2. **Bank Identification**: Extracts bank name from filename using Gemini AI
3. **Column Mapping**: Analyzes file structure to identify Date, Description, and Amount columns
4. **Data Cleaning**: Filters out sensitive information (account numbers, card details, etc.)
5. **Date Reformatting**: Converts all dates to standardized `dd-mmm-yy` format
6. **Amount Sign Determination**: Uses AI to determine if transactions should be positive (spend) or negative (credit)
7. **Merging**: Combines all transactions into a single DataFrame
8. **Output**: Saves to CSV with standardized columns

## Troubleshooting

### "Gemini API key not found"
- Make sure you've set the `GEMINI_API_KEY` environment variable
- Or pass it directly: `BankFileMergerAgent(api_key='your-key')`

### "Could not identify columns"
- Ensure your files have clear column headers
- The file should contain at least Date, Description, and Amount information
- Check that the file isn't empty or corrupted

### Encoding Errors
- The agent tries multiple encodings automatically
- If issues persist, try converting your CSV to UTF-8 encoding first

### Date Parsing Issues
- The agent supports many date formats
- If dates aren't parsing correctly, they'll be kept as-is
- Check the output and manually correct if needed

## Example: Programmatic Usage

```python
from bank_file_merger import BankFileMergerAgent

# Initialize agent
agent = BankFileMergerAgent(api_key='your-gemini-api-key')

# Merge files
files = ['chase_jan.csv', 'hsbc_feb.xlsx', 'wells_fargo_mar.xls']
agent.merge_files(files, output_path='merged_2024_q1.csv')
```

## Advanced Features

### Custom Bank Name Extraction
The agent uses AI to intelligently extract bank names from various filename formats:
- `Chase_Transactions_2024.csv` → "Chase"
- `HSBC-statement-january.xlsx` → "HSBC"
- `wells_fargo_Q1_2024.xls` → "Wells Fargo"

### Intelligent Amount Sign Detection
The agent analyzes transaction descriptions to determine the correct sign:
- **Positive (spends)**: Purchase, Payment, Fee, Charge, Withdrawal
- **Negative (credits)**: Refund, Return, Credit, Interest, Deposit, Cashback

## Security & Privacy

- The agent **ignores** columns containing:
  - Card numbers
  - Account numbers
  - Account balances
  - Comments or notes
  - Any other sensitive information

- Only Date, Description, and Amount fields are extracted
- All processing is done locally; only column headers and sample data are sent to Gemini API for analysis

## License

MIT License

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

If you encounter any issues or have questions, please open an issue on GitHub.
