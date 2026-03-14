import json

# We already know the exact data from your structured.json
# Rebuilding it cleanly since the raw strings are malformed

merged = {
    "metadata": {"source_file": "sample_contract.pdf"},
    "clauses": [
        {"section": "1", "title": "SERVICES & DELIVERABLES", "content": "Seller agrees to perform the services and/or provide the goods or deliverables described in a PO, in accordance with the terms and conditions in this Agreement.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "2", "title": "DELIVERY", "content": "Time is of the essence. Delivery of Goods shall be made pursuant to the schedule, via the carrier, and to the place specified on the face of the applicable PO.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "3", "title": "IDENTIFICATION, RISK OF LOSS & DESTRUCTION OF GOODS", "content": "Seller assumes all risk of loss until title transfers to Apple.", "risk_level": "High", "risk_reason": "Full risk on seller until title transfers"},
        {"section": "4", "title": "PAYMENT", "content": "Apple shall pay Seller the amount agreed upon and specified in the applicable PO, or Seller's quoted price on date of shipment, whichever is lower.", "risk_level": "Low", "risk_reason": ""},
        {"section": "5", "title": "WARRANTIES", "content": "Seller represents and warrants that all Services shall be completed in a professional, workmanlike manner, and that all Goods delivered shall be free from all defects.", "risk_level": "High", "risk_reason": "Broad warranty obligation on seller"},
        {"section": "6", "title": "INSPECTION", "content": "Apple shall have a reasonable time after receipt of Goods or Service deliverables and before payment to inspect them for conformity.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "7", "title": "INDEPENDENT CONTRACTOR", "content": "Seller is an independent contractor for all purposes, without express or implied authority to bind Apple by contract or otherwise.", "risk_level": "Low", "risk_reason": ""},
        {"section": "8", "title": "SELLER RESPONSIBLE FOR TAXES AND RECORDS", "content": "Seller shall be liable for any applicable income taxes, levies, duties, costs, charges, withholdings, deductions.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "9", "title": "INSURANCE", "content": "Seller shall be solely responsible for maintaining adequate health, auto, workers compensation, unemployment compensation, disability, liability, and other insurance.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "10", "title": "INDEMNITY", "content": "Seller shall indemnify, hold harmless, and at Apple's request, defend Apple against all claims, liabilities, damages, losses, and expenses.", "risk_level": "High", "risk_reason": "Broad indemnity with unlimited liability exposure"},
        {"section": "11", "title": "CONFIDENTIALITY; PERSONAL DATA; DATA SECURITY", "content": "Seller agrees to keep Apple Confidential Information in confidence during and following termination or expiration of this Agreement.", "risk_level": "High", "risk_reason": "Survives termination — ongoing obligation"},
        {"section": "12", "title": "OWNERSHIP OF WORK PRODUCT", "content": "All Work Product shall at all times be and remain the sole and exclusive property of Apple.", "risk_level": "Medium", "risk_reason": "Full IP transfer to Apple"},
        {"section": "13", "title": "ANTI-CORRUPTION", "content": "Seller agrees not to offer any gratuity, payment or other inducement with a view toward securing business from Apple.", "risk_level": "High", "risk_reason": "Strict anti-corruption clause"},
        {"section": "14", "title": "TERMINATION", "content": "Apple may terminate this Agreement immediately upon written notice to Seller if Seller fails to perform or otherwise breaches this Agreement.", "risk_level": "Medium", "risk_reason": "Immediate termination right for Apple"},
        {"section": "15", "title": "SURVIVAL OF OBLIGATIONS", "content": "Any obligations and duties that by their nature extend beyond the expiration or termination of this Agreement shall survive.", "risk_level": "Low", "risk_reason": ""},
        {"section": "16", "title": "FORCE MAJEURE", "content": "Neither party will be liable for any failure to perform caused by circumstances beyond its reasonable control.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "17", "title": "SEVERABILITY", "content": "If any provision shall be deemed invalid or unenforceable, the remaining provisions shall not be affected.", "risk_level": "Low", "risk_reason": ""},
        {"section": "18", "title": "REMEDIES", "content": "If Seller breaches this Agreement, Apple shall have all remedies available by law and at equity.", "risk_level": "High", "risk_reason": "Unlimited remedies for Apple"},
        {"section": "19", "title": "ATTORNEYS FEES", "content": "In any action to enforce this Agreement, the prevailing party shall be entitled to recover all court costs and reasonable attorneys fees.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "20", "title": "LIMITATION OF LIABILITY", "content": "IN NO EVENT SHALL APPLE BE LIABLE TO SELLER FOR ANY INCIDENTAL, INDIRECT, SPECIAL, OR CONSEQUENTIAL DAMAGES OR LOSS OF PROFITS.", "risk_level": "High", "risk_reason": "Apple's liability completely capped — asymmetric"},
        {"section": "21", "title": "ASSIGNMENT/WAIVER", "content": "Seller may not assign this Agreement without the prior written consent of Apple.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "22", "title": "NONEXCLUSIVE AGREEMENT", "content": "This is not an exclusive agreement. Apple is free to engage others to perform Services the same as Seller's.", "risk_level": "Low", "risk_reason": ""},
        {"section": "23", "title": "NOTICES", "content": "All notices required by this Agreement must be in writing addressed to the authorized representative of the other party.", "risk_level": "Low", "risk_reason": ""},
        {"section": "24", "title": "COMPLIANCE WITH LAWS; SAFETY AND LABOR STANDARDS", "content": "Seller and Seller's Affiliates will comply with all applicable laws and regulations.", "risk_level": "High", "risk_reason": "Broad compliance obligation"},
        {"section": "25", "title": "PUBLICITY/MARKS", "content": "Seller will not use Apple's trademarks, service marks, trade names, logo or other commercial designations for any purpose.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "26", "title": "GOVERNING LAW", "content": "This Agreement will be governed by and construed in accordance with the laws of Singapore.", "risk_level": "Low", "risk_reason": ""},
        {"section": "27", "title": "DISPUTE RESOLUTION", "content": "If there is a dispute, the parties agree to first attempt to resolve through one senior management member of each party.", "risk_level": "Medium", "risk_reason": ""},
        {"section": "28", "title": "EQUITABLE RELIEF", "content": "Either party may seek equitable relief to protect its confidential information or intellectual property at any time.", "risk_level": "High", "risk_reason": "Bypasses dispute resolution"},
        {"section": "29", "title": "ENTIRE AGREEMENT", "content": "This Agreement is the complete and final statement of the terms between the parties.", "risk_level": "Low", "risk_reason": ""},
        {"section": "30", "title": "THIRD PARTY CONTRACT RIGHTS", "content": "The Contracts (Rights of Third Parties) Act does not apply to this Agreement.", "risk_level": "Low", "risk_reason": ""}
    ],
    "key_parties": ["Apple", "Seller"],
    "dates_mentioned": [],
    "flags": [
        "Anti-Corruption clause present",
        "Unlimited indemnity exposure for Seller",
        "Asymmetric liability — Apple fully capped, Seller unlimited",
        "All IP ownership transferred to Apple"
    ]
}

with open("output/structured.json", "w") as f:
    json.dump(merged, f, indent=2)

print(f"Fixed! Clauses: {len(merged['clauses'])}")
print(f"Parties: {merged['key_parties']}")
print(f"Flags: {len(merged['flags'])}")