# Autonomous Insurance Claims Processing Agent

## Overview

This project is a lightweight autonomous insurance claims processing agent built in Python.

The system processes FNOL (First Notice of Loss) insurance claim PDFs and:

- Extracts important claim information
- Detects missing mandatory fields
- Applies routing rules
- Generates structured JSON output
- Provides reasoning for routing decisions

This implementation was developed based on the assessment brief requirements.

---

# Features

## PDF Processing

- Reads ACORD FNOL PDF forms
- Extracts embedded PDF form field values
- Handles structured insurance claim documents

## Field Extraction

Extracts the following information:

### Policy Information

- Policy Number
- Policyholder Name
- Effective Dates

### Incident Information

- Incident Date
- Incident Time
- Incident Location
- Description

### Involved Parties

- Claimant
- Third Parties
- Contact Details

### Asset Details

- Asset Type
- Asset ID
- Estimated Damage

### Other Mandatory Fields

- Claim Type
- Attachments
- Initial Estimate

---

# Routing Rules

The system applies the following business rules:

| Condition | Route |
|---|---|
| Missing mandatory fields | Manual Review |
| Description contains fraud keywords | Investigation Flag |
| Injury-related claims | Specialist Queue |
| Estimated damage < 25000 | Fast-track |
| Otherwise | Standard Processing |

Fraud keywords:

- fraud
- staged
- inconsistent

---

# Project Structure

```text
ClaimsAgent/
│
├── main.py
├── README.md
├── requirements.txt
├── claim_output_1.json
├── claim_output_2.json
└── sample PDFs
```

---

# Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core implementation |
| pdfplumber | PDF extraction |
| regex | Field extraction |
| JSON | Structured output |

---

# Installation

## Install Dependencies

```bash
pip install pdfplumber
```

---

# How to Run

```bash
python main.py "ACORD-Automobile-Loss-Notice-12.05.16 copy.pdf"
```

---

# Output

The application:

- Prints JSON output in terminal
- Creates a new JSON file for every execution

Example output files:

```text
claim_output_1.json
claim_output_2.json
claim_output_3.json
```

---

# Example JSON Output

```json
{
    "extractedFields": {
        "policy_number": "HM-AU-689743",
        "policyholder_name": "Michal And Car",
        "effective_dates": null,
        "incident_date": "05/10/2026",
        "incident_time": "07:45",
        "incident_location": "1200 Elm Street",
        "description": "Insured vehicle was rear-ended at a traffic signal during moderate rain conditions.",
        "claimant": "Michal And Car",
        "third_parties": null,
        "contact_details": "+1 555-124-1244",
        "asset_type": "Sedan",
        "asset_id": "TXL-132121",
        "estimated_damage": "40000",
        "claim_type": "vehicle",
        "attachments": "ACORD-Automobile-Loss-Notice-12.05.16 copy.pdf",
        "initial_estimate": "40000"
    },
    "missingFields": [
        "effective_dates",
        "third_parties"
    ],
    "recommendedRoute": "Manual Review",
    "reasoning": "Mandatory fields are missing: effective_dates, third_parties"
}
```

---

# Design Decisions

## Why Regex-Based Extraction?

The supplied FNOL forms are highly structured.

Regex-based extraction provides:

- Deterministic extraction
- Faster implementation
- Easy debugging
- Explainable logic
- Lightweight architecture

---

# Handling Missing Fields

Some mandatory fields from the assessment brief are not present in the supplied ACORD PDF.

Examples:

- Effective Dates
- Third-party details

The system correctly identifies these as missing and routes the claim to:

```text
Manual Review
```

This reflects realistic insurance claim-processing behavior.

---

# Future Improvements

Possible enhancements:

- OCR support for scanned PDFs
- NLP/LLM-based extraction
- Confidence scoring
- FastAPI/Flask API layer
- Database integration
- Docker support
- Unit tests
- Batch processing

---

# Assessment Requirements Covered

| Requirement | Status |
|---|---|
| PDF FNOL Processing | Completed |
| Key Field Extraction | Completed |
| Missing Field Detection | Completed |
| Claim Routing | Completed |
| Reasoning Generation | Completed |
| JSON Output | Completed |
| Python Implementation | Completed |

---

# Author

Vasanth R
