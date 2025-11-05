#!/usr/bin/env python3
"""
Bank File Merger Agent
Powered by Gemini 2.5 Pro

This agent processes multiple bank transaction files (CSV, XLS, XLSX) and merges them
into a single CSV with standardized fields: Date, Bank Name, Description, Amount.
"""

import os
import sys
import json
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import pandas as pd
import google.generativeai as genai


class BankFileMergerAgent:
    """Agent that uses Gemini 2.5 Pro to intelligently merge bank transaction files."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the agent with Gemini API credentials.

        Args:
            api_key: Google AI API key. If not provided, reads from GEMINI_API_KEY env var.
        """
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError(
                "Gemini API key not found. Please provide it via constructor or "
                "set the GEMINI_API_KEY environment variable."
            )

        # Configure Gemini
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')

    def extract_bank_name(self, filename: str) -> str:
        """
        Extract bank name from filename.

        Args:
            filename: Name of the file (without path)

        Returns:
            Extracted bank name
        """
        # Remove file extension
        name_without_ext = Path(filename).stem

        # Use Gemini to extract bank name intelligently
        prompt = f"""
        Extract the bank name from this filename: "{name_without_ext}"

        The filename contains a string which represents the bank name.
        Please identify and return ONLY the bank name, nothing else.

        Examples:
        - "chase_transactions_2024.csv" -> "Chase"
        - "HSBC-statement-jan.xlsx" -> "HSBC"
        - "Wells_Fargo_Q1.xls" -> "Wells Fargo"

        Return only the bank name in proper case.
        """

        try:
            response = self.model.generate_content(prompt)
            bank_name = response.text.strip()
            return bank_name
        except Exception as e:
            print(f"Warning: Could not extract bank name using AI, falling back to filename: {e}")
            # Fallback: just clean up the filename
            return re.sub(r'[_-]', ' ', name_without_ext).title()

    def read_file(self, filepath: str) -> pd.DataFrame:
        """
        Read a file (CSV, XLS, or XLSX) into a DataFrame.

        Args:
            filepath: Path to the file

        Returns:
            DataFrame containing the file data
        """
        file_ext = Path(filepath).suffix.lower()

        try:
            if file_ext == '.csv':
                # Try different encodings
                for encoding in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
                    try:
                        return pd.read_csv(filepath, encoding=encoding)
                    except UnicodeDecodeError:
                        continue
                raise ValueError(f"Could not read CSV file with any common encoding: {filepath}")
            elif file_ext in ['.xls', '.xlsx']:
                return pd.read_excel(filepath)
            else:
                raise ValueError(f"Unsupported file format: {file_ext}")
        except Exception as e:
            raise ValueError(f"Error reading file {filepath}: {e}")

    def identify_columns(self, df: pd.DataFrame, filename: str) -> Dict[str, str]:
        """
        Use Gemini to identify which columns correspond to Date, Description, and Amount.

        Args:
            df: DataFrame containing the transaction data
            filename: Name of the file (for context)

        Returns:
            Dictionary mapping field names to actual column names
        """
        # Get column names and sample data
        columns = df.columns.tolist()
        sample_data = df.head(3).to_dict('records')

        prompt = f"""
        You are analyzing a bank transaction file. Your task is to identify which columns
        contain the following information:
        1. Date - the transaction date
        2. Description - the purpose/description of the transaction
        3. Amount - the monetary amount (could be labeled as debit, credit, amount, etc.)

        File: {filename}
        Available columns: {columns}

        Sample data (first 3 rows):
        {json.dumps(sample_data, indent=2, default=str)}

        IMPORTANT INSTRUCTIONS:
        - Ignore any columns with sensitive information (card numbers, account numbers, account balances, etc.)
        - Return your answer as a JSON object with this exact structure:
        {{
            "date_column": "exact_column_name",
            "description_column": "exact_column_name",
            "amount_column": "exact_column_name"
        }}

        - Use the EXACT column names as they appear in the list above
        - If a field cannot be found, use null
        - Return ONLY the JSON object, no other text
        """

        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()

            # Extract JSON from response (in case there's markdown formatting)
            json_match = re.search(r'\{[^}]+\}', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(0)

            column_mapping = json.loads(response_text)

            # Validate the mapping
            required_fields = ['date_column', 'description_column', 'amount_column']
            for field in required_fields:
                if field not in column_mapping or column_mapping[field] is None:
                    raise ValueError(f"Could not identify {field}")
                if column_mapping[field] not in columns:
                    raise ValueError(f"Identified column '{column_mapping[field]}' not found in DataFrame")

            return column_mapping
        except Exception as e:
            raise ValueError(f"Error identifying columns for {filename}: {e}\nResponse: {response_text if 'response_text' in locals() else 'N/A'}")

    def determine_amount_sign(self, description: str, amount: float) -> float:
        """
        Use Gemini to determine if an amount should be positive (spend) or negative (credit/refund).

        Args:
            description: Transaction description
            amount: Original amount value

        Returns:
            Amount with correct sign
        """
        # Make amount positive first
        amount = abs(amount)

        prompt = f"""
        Analyze this transaction description and determine if it represents:
        - A SPEND (money going out) -> should be POSITIVE
        - A CREDIT/REFUND (money coming in) -> should be NEGATIVE

        Description: "{description}"

        Keywords for CREDITS/REFUNDS (should be negative):
        - Refund, Return, Credit, Interest earned, Deposit, Payment received, Cashback, Reward

        Keywords for SPENDS (should be positive):
        - Purchase, Payment, Withdrawal, Fee, Charge, Debit

        Answer with ONLY one word: "POSITIVE" or "NEGATIVE"
        """

        try:
            response = self.model.generate_content(prompt)
            decision = response.text.strip().upper()

            if 'NEGATIVE' in decision:
                return -amount
            else:
                return amount
        except Exception as e:
            print(f"Warning: Could not determine amount sign, defaulting to positive: {e}")
            return amount

    def reformat_date(self, date_value: any) -> str:
        """
        Reformat date to dd-mmm-yy format.

        Args:
            date_value: Date value (could be string, datetime, or other format)

        Returns:
            Formatted date string in dd-mmm-yy format
        """
        try:
            # If it's already a datetime object
            if isinstance(date_value, pd.Timestamp) or isinstance(date_value, datetime):
                return date_value.strftime('%d-%b-%y')

            # Try to parse as string
            date_str = str(date_value)

            # Try multiple date formats
            date_formats = [
                '%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y', '%m-%d-%Y',
                '%Y/%m/%d', '%d.%m.%Y', '%m.%d.%Y', '%d %b %Y', '%d %B %Y',
                '%b %d, %Y', '%B %d, %Y', '%Y%m%d'
            ]

            for fmt in date_formats:
                try:
                    parsed_date = datetime.strptime(date_str, fmt)
                    return parsed_date.strftime('%d-%b-%y')
                except ValueError:
                    continue

            # If all else fails, use pandas
            parsed_date = pd.to_datetime(date_value)
            return parsed_date.strftime('%d-%b-%y')

        except Exception as e:
            print(f"Warning: Could not parse date '{date_value}': {e}")
            return str(date_value)

    def process_file(self, filepath: str) -> pd.DataFrame:
        """
        Process a single bank file and extract relevant transactions.

        Args:
            filepath: Path to the file

        Returns:
            DataFrame with standardized columns: Date, Bank Name, Description, Amount
        """
        print(f"\nProcessing: {filepath}")

        # Extract bank name from filename
        filename = Path(filepath).name
        bank_name = self.extract_bank_name(filename)
        print(f"  Bank identified: {bank_name}")

        # Read the file
        df = self.read_file(filepath)
        print(f"  Loaded {len(df)} rows")

        # Identify columns using Gemini
        column_mapping = self.identify_columns(df, filename)
        print(f"  Column mapping: {column_mapping}")

        # Extract relevant columns
        date_col = column_mapping['date_column']
        desc_col = column_mapping['description_column']
        amount_col = column_mapping['amount_column']

        # Create standardized DataFrame
        processed_data = []

        for idx, row in df.iterrows():
            try:
                date_value = row[date_col]
                description = str(row[desc_col])
                amount_value = float(row[amount_col])

                # Skip rows with missing data
                if pd.isna(date_value) or pd.isna(description) or pd.isna(amount_value):
                    continue

                # Reformat date
                formatted_date = self.reformat_date(date_value)

                # Determine correct sign for amount
                signed_amount = self.determine_amount_sign(description, amount_value)

                processed_data.append({
                    'Date': formatted_date,
                    'Bank Name': bank_name,
                    'Description': description,
                    'Amount': signed_amount
                })
            except Exception as e:
                print(f"  Warning: Skipping row {idx}: {e}")
                continue

        result_df = pd.DataFrame(processed_data)
        print(f"  Processed {len(result_df)} valid transactions")

        return result_df

    def merge_files(self, file_paths: List[str], output_path: str = 'merged_transactions.csv'):
        """
        Merge multiple bank files into a single CSV.

        Args:
            file_paths: List of paths to bank files
            output_path: Path for the output merged CSV file
        """
        print(f"Starting Bank File Merger Agent")
        print(f"Files to process: {len(file_paths)}")
        print("=" * 60)

        all_transactions = []

        for filepath in file_paths:
            try:
                df = self.process_file(filepath)
                all_transactions.append(df)
            except Exception as e:
                print(f"ERROR processing {filepath}: {e}")
                continue

        if not all_transactions:
            raise ValueError("No files were successfully processed!")

        # Merge all DataFrames
        merged_df = pd.concat(all_transactions, ignore_index=True)

        # Sort by date (attempt to parse and sort)
        try:
            merged_df['_date_sort'] = pd.to_datetime(merged_df['Date'], format='%d-%b-%y')
            merged_df = merged_df.sort_values('_date_sort')
            merged_df = merged_df.drop('_date_sort', axis=1)
        except:
            print("Warning: Could not sort by date")

        # Save to CSV
        merged_df.to_csv(output_path, index=False)

        print("\n" + "=" * 60)
        print(f"SUCCESS! Merged {len(merged_df)} transactions")
        print(f"Output saved to: {output_path}")
        print("\nSummary:")
        print(f"  Total transactions: {len(merged_df)}")
        print(f"  Banks: {merged_df['Bank Name'].nunique()}")
        print(f"  Date range: {merged_df['Date'].min()} to {merged_df['Date'].max()}")
        print(f"  Total amount: ${merged_df['Amount'].sum():.2f}")


def main():
    """Main entry point for the CLI."""
    if len(sys.argv) < 2:
        print("Usage: python bank_file_merger.py <file1> <file2> ... [output.csv]")
        print("\nExample:")
        print("  python bank_file_merger.py chase_jan.csv hsbc_jan.xlsx wells_fargo.xls")
        print("  python bank_file_merger.py *.csv merged_output.csv")
        print("\nEnvironment Variables:")
        print("  GEMINI_API_KEY - Your Google AI API key (required)")
        sys.exit(1)

    # Parse arguments
    file_paths = []
    output_path = 'merged_transactions.csv'

    for arg in sys.argv[1:]:
        if arg.endswith('.csv') and '/' not in arg and len(sys.argv) > 2 and arg == sys.argv[-1]:
            # Last argument might be output file if it doesn't exist
            if not os.path.exists(arg):
                output_path = arg
                continue
        file_paths.append(arg)

    # Filter out non-existent files
    valid_files = [f for f in file_paths if os.path.exists(f)]

    if not valid_files:
        print("ERROR: No valid input files found!")
        sys.exit(1)

    # Create agent and merge files
    try:
        agent = BankFileMergerAgent()
        agent.merge_files(valid_files, output_path)
    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
