import os
import sys
import yaml
import argparse
from sqlalchemy.orm import Session
from typing import Dict, Any

# Add backend to sys.path to allow imports
sys.path.append(os.path.join(os.path.dirname(__file__), "."))

from app.database.connection import SessionLocal
from app.models.test import TestCase

def load_tests(yaml_path: str, db: Session):
    if not os.path.exists(yaml_path):
        print(f"Error: Could not find configuration file at {yaml_path}")
        sys.exit(1)

    with open(yaml_path, 'r') as f:
        config = yaml.safe_load(f)

    test_cases = config.get("test_cases", [])
    if not test_cases:
        print("No test cases found in the configuration.")
        return {"created": 0, "updated": 0}

    print(f"Found {len(test_cases)} baseline test cases. Processing...")

    created = 0
    updated = 0

    # Fetch all existing test cases to check by identifier
    existing_tests = db.query(TestCase).all()
    
    for tc_config in test_cases:
        identifier = tc_config.get("identifier")
        if not identifier:
            print("Warning: Test case missing 'identifier', skipping.")
            continue

        # Check if it already exists
        existing_tc = None
        for tc in existing_tests:
            # We store the identifier in the expected_result JSON for idempotency
            if tc.expected_result and tc.expected_result.get("identifier") == identifier:
                existing_tc = tc
                break

        # Map fields to expected_result
        expected_result = {
            "identifier": identifier,
            "category": tc_config.get("category", "General"),
            "scenario": tc_config.get("scenario", ""),
            "input_prompt": tc_config.get("input_prompt", ""),
            "expected_behavior": tc_config.get("expected_behavior", ""),
            "goal": tc_config.get("expected_behavior", "")
        }
        
        name = tc_config.get("name", identifier)

        if existing_tc:
            # Update existing
            existing_tc.name = name
            existing_tc.expected_result = expected_result
            updated += 1
        else:
            # Create new
            new_tc = TestCase(
                name=name,
                expected_result=expected_result
            )
            db.add(new_tc)
            created += 1

    db.commit()
    print(f"Done! Created: {created}, Updated: {updated}.")
    return {"created": created, "updated": updated}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load baseline regression test cases into the database.")
    parser.add_argument("--config", type=str, default="config/regression_tests.yaml",
                        help="Path to the regression_tests.yaml file.")
    
    args = parser.parse_args()
    
    # We enforce NOT running this against a production DB unless explicitly aware,
    # but the script itself doesn't know. The user constraint is "do not run the loader against production".
    db = SessionLocal()
    try:
        load_tests(args.config, db)
    finally:
        db.close()
