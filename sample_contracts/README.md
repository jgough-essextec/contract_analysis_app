# Sample Contracts for Testing

This directory contains sample contract files for testing the Contract Management Application.

## Available Contracts

1. **software_license_agreement.txt** - A standard software licensing agreement
   - Includes: Limited liability, warranty, termination clauses
   - Excludes: Product sales

2. **service_agreement.txt** - A professional services consulting agreement
   - Includes: Limited liability, termination clauses
   - Excludes: Product sales, warranty

3. **purchase_agreement.txt** - A product purchase and sales agreement
   - Includes: Product sales, warranty, limited liability, termination

## Testing Default Questions

These contracts are designed to test the default questions:
- "Does this cover limited liability?" ✓ (All contracts)
- "Does this cover product sales?" ✓ (Only purchase_agreement.txt)
- "Does this cover warranty?" ✓ (software_license_agreement.txt and purchase_agreement.txt)
- "Does this cover termination?" ✓ (All contracts)
- "What is the effective date?" ✓ (All contracts have different dates)

## How to Use

1. Start the application and navigate to "Add Contract"
2. Upload one of these sample files
3. Wait for processing to complete
4. View the contract detail page to see:
   - Formatted document content
   - Answers to default questions
   - Query interface for asking custom questions

## Sample Queries to Try

- "What is the payment terms?"
- "Who are the parties to this agreement?"
- "What is the duration of this contract?"
- "What are the termination conditions?"
- "What products are being sold?" (for purchase_agreement.txt)
- "What services are included?" (for service_agreement.txt)
- "What is the license fee?" (for software_license_agreement.txt)