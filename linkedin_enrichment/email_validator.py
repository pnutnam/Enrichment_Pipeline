import os
import sys
import json
import logging
import subprocess

# Add holehe_repo to sys.path if needed, or use venv python
HOLEHE_VENV = "/home/nate/.gemini/antigravity/scratch/holehe_repo/venv/bin/python3"
HOLEHE_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def validate_emails(data_file):
    if not os.path.exists(data_file):
        logger.error(f"Data file {data_file} not found.")
        return

    with open(data_file, "r") as f:
        data = json.load(f)

    employees = data.get("employees", [])
    if not employees:
        logger.info(f"No employees to validate in {data_file}")
        return

    domain = os.path.basename(data_file).replace("_linkedin_data.json", "").replace("_", ".")
    
    # Premium proxies should be in holehe_repo/working_proxies.txt or similar
    # The requirement is to use premium proxies ONLY for this part.
    # holehe's core.py already checks for working_proxies.txt.
    
    for emp in employees:
        name = emp.get("name")
        if not name: continue
        
        # Simple email guessing or if email already exists
        # Assuming we might need to guess based on domain if not provided
        # For now, let's use the email provided in the queue if available, 
        # or just test with a target email.
        
        email = f"{name.split(' ')[0].lower()}@{domain}" # Basic guess
        logger.info(f"Validating email: {email}")
        
        try:
            # Call holehe via its main entry point in its venv
            cmd = [HOLEHE_VENV, "-c", "import holehe.core; holehe.core.main()", "--no-color", "--no-clear", "--only-used", email]
            result = subprocess.run(cmd, cwd=HOLEHE_DIR, capture_output=True, text=True)
            
            output = result.stdout
            found_sites = []
            for line in output.splitlines():
                if line.startswith("[+]") and "Email used" not in line:
                    parts = line.split(" ")
                    if len(parts) > 1:
                        found_sites.append(parts[1])
            
            emp["verified_emails"] = {email: found_sites} if found_sites else {}
            if found_sites:
                logger.info(f"Found {email} on: {', '.join(found_sites)}")
            else:
                logger.info(f"No sites found for {email}")
                
        except Exception as e:
            logger.error(f"Error validating {email}: {e}")

    # Save updated data
    with open(data_file, "w") as f:
        json.dump(data, f, indent=4)
    
    logger.info(f"Validation complete for {data_file}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-file", type=str)
    parser.add_argument("--test-email", type=str)
    args = parser.parse_args()
    
    if args.test_email:
        # Mini test for holehe integration
        logger.info(f"Testing holehe with {args.test_email}")
        cmd = [HOLEHE_VENV, "-c", "import holehe.core; holehe.core.main()", "--no-color", "--no-clear", "--only-used", args.test_email]
        subprocess.run(cmd, cwd=HOLEHE_DIR)
    elif args.data_file:
        validate_emails(args.data_file)
