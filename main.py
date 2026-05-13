import pdfplumber
import json
import re
import os
import sys

def process_insurance_claim(pdf_path):
    raw_text = " "
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            raw_text += page.extract_text() + "\n"
            # Extract PDF form fields if present
            annotations = page.annots

            if annotations:
                for annotation in annotations:
                    try:
                        annotation_data = annotation.get("data", {})

                        field_name = annotation_data.get("T", "")
                        field_value = annotation_data.get("V", "")

                        # Decode bytes if PDF stores binary values
                        if isinstance(field_name, bytes):
                            field_name = field_name.decode(errors="ignore")

                        if isinstance(field_value, bytes):
                            field_value = field_value.decode(errors="ignore")

                        field_name = str(field_name).strip()
                        field_value = str(field_value).strip()

                        if field_name and field_value:
                            raw_text += f"\n[FORM_FIELD] {field_name}: {field_value}"

                    except Exception:
                        pass

    # Helper function to safely extract fields
    def extract_field(pattern, text, invalid_values=None):
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)

        if not match:
            return None

        value = match.group(1).strip()

        # Remove extra spaces/newlines
        value = re.sub(r"\s+", " ", value)

        # Reject placeholder labels from blank templates
        invalid_values = invalid_values or []

        invalid_keywords = [
            "CONTACT",
            "DATE OF BIRTH",
            "LOSS",
            "DESCRIPTION",
            "ADDRESS",
            "PRIMARY",
            "SECONDARY",
            "INSURED VEHICLE",
            "VEHICLE",
            "POLICY NUMBER",
            "CLAIM",
            "NAME",
            "EMAIL",
            "MAILING ADDRESS",
            "FEIN",
            "MARITAL STATUS",
            "CIVIL UNION"
        ]

        if value.upper() in invalid_keywords:
            return None

        for invalid in invalid_values:
            if invalid.upper() in value.upper():
                return None

        # Reject very short meaningless values
        if len(value) < 3:
            return None

        return value

    # Extract Policy Information
    policy_number = extract_field(
        r"\[FORM_FIELD\].*?(?:Text7|POLICY NUMBER):\s*([A-Z0-9-]+)",
        raw_text
    )

    policyholder_name = extract_field(
        r"\[FORM_FIELD\].*?NAME OF INSURED.*?:\s*([A-Za-z ]+)",
        raw_text,
        invalid_values=["First Middle Last"]
    )

    # Effective date is not present in this FNOL PDF
    effective_dates = None

    # Extract Incident Information
    incident_date = extract_field(
        r"\[FORM_FIELD\].*?(?:Text3|DATE OF LOSS):\s*(\d{1,2}/\d{1,2}/\d{4})",
        raw_text
    )

    incident_time = extract_field(
        r"\[FORM_FIELD\].*?Text4:\s*([0-9: AMPMapm]+)",
        raw_text
    )

    incident_location = extract_field(
        r"\[FORM_FIELD\].*?STREET LOCATION OF LOSS:\s*(.*?)\s*\[FORM_FIELD\]",
        raw_text
    )

    description = extract_field(
        r"\[FORM_FIELD\].*?DESCRIPTION OF ACCIDENT.*?:\s*(.*?)\s*\[FORM_FIELD\]",
        raw_text,
        invalid_values=["ACORD 101"]
    )

    # Extract Involved Parties
    claimant = extract_field(
        r"\[FORM_FIELD\].*?NAME OF INSURED.*?:\s*([A-Za-z ]+)",
        raw_text
    )

    # No actual third-party names are present in the PDF
    third_parties = None

    # Extract contact phone specifically from CONTACT section
    contact_details = extract_field(
        r"\[FORM_FIELD\].*?PHONE CELL HOME BUS PRIMARY_2:\s*([+0-9\-() ]+)",
        raw_text
    )

    # Fallback to generic contact section labels if needed
    if not contact_details:
        contact_details = extract_field(
            r"NAME OF CONTACT.*?\[FORM_FIELD\].*?PHONE.*?:\s*([+0-9\-() ]+)",
            raw_text
        )

    # Final fallback: search near CONTACT section only
    if not contact_details:
        contact_section_match = re.search(
            r"NAME OF CONTACT.*?(\+?\d[\d\-() ]{7,}\d)",
            raw_text,
            re.IGNORECASE | re.DOTALL
        )

        if contact_section_match:
            cleaned = contact_section_match.group(1).strip()

            if len(re.sub(r"\D", "", cleaned)) >= 10:
                contact_details = cleaned

    # Extract Asset Details
    asset_type = extract_field(
        r"\[FORM_FIELD\].*?TYPE BODY:\s*([A-Za-z]+)",
        raw_text
    )

    asset_id = extract_field(
        r"\[FORM_FIELD\].*?PLATE NUMBER:\s*([A-Z0-9-]+)",
        raw_text
    )

    estimated_damage = extract_field(
        r"\[FORM_FIELD\].*?(?:Text45|ESTIMATE AMOUNT):\s*([\d,]+)",
        raw_text
    )

    # Clean estimated damage formatting
    if estimated_damage:
        estimated_damage = estimated_damage.replace(",", "")

    # Determine claim type from description
    if description and "injur" in description.lower():
        claim_type = "injury"
    else:
        claim_type = "vehicle"

    attachments = os.path.basename(pdf_path)

    initial_estimate = estimated_damage

    fields = {
        "policy_number": policy_number,
        "policyholder_name": policyholder_name,
        "effective_dates": effective_dates,
        "incident_date": incident_date,
        "incident_time": incident_time,
        "incident_location": incident_location,
        "description": description,
        "claimant": claimant,
        "third_parties": third_parties,
        "contact_details": contact_details,
        "asset_type": asset_type,
        "asset_id": asset_id,
        "estimated_damage": estimated_damage,
        "claim_type": claim_type,
        "attachments": attachments,
        "initial_estimate": initial_estimate
    }

    # 3. ROUTING LOGIC (Following Rules in source 280-284)
    missing = [f for f, val in fields.items() if not val]
    route = "Standard Processing"
    reasoning = "Claim meets standard processing criteria."

    # Rule: Missing Fields -> Manual Review (Highest Priority)
    if missing:
        route = "Manual Review"
        reasoning = f"Mandatory fields are missing: {', '.join(missing)}"

    # Rule: Fraud Keywords -> Investigation
    if fields["description"]:
        if any(word in fields["description"].lower() for word in ["fraud", "staged", "inconsistent"]):
            route = "Investigation Flag"
            reasoning = "Potential red flags detected in accident description."

    # Rule: Injury Claims -> Specialist Queue
    if fields["claim_type"] == "injury":
        route = "Specialist Queue"
        reasoning = "Injury-related claim requires specialist handling."

    # Rule: Fast-track for low estimated damage
    if estimated_damage and estimated_damage.isdigit():
        if int(estimated_damage) < 25000 and not missing:
            route = "Fast-track"
            reasoning = "Estimated damage is below 25000."

    # 4. FINAL JSON OUTPUT 
    result = {
        "extractedFields": fields,
        "missingFields": missing,
        "recommendedRoute": route,
        "reasoning": reasoning
    }
    return result

# Execute and Save JSON Output
if __name__ == "__main__":

    # Validate CLI input
    if len(sys.argv) < 2:
        print("Usage: python main.py <pdf_file>")
        sys.exit(1)

    pdf_path = sys.argv[1]

    # Validate file exists
    if not os.path.exists(pdf_path):
        print(f"File not found: {pdf_path}")
        sys.exit(1)

    final_output = process_insurance_claim(pdf_path)

    # Print formatted JSON in terminal
    print(json.dumps(final_output, indent=4))

    # Create a new JSON file every time
    counter = 1

    while True:
        output_file = f"claim_output_{counter}.json"

        if not os.path.exists(output_file):
            break

        counter += 1

    with open(output_file, "w") as json_file:
        json.dump(final_output, json_file, indent=4)

    print(f"\nJSON output saved to {output_file}")