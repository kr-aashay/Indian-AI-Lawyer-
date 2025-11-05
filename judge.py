import json

# --- FINAL Loader Function ---
# This function is now robust and handles all 3 of your JSON formats
def load_and_prefix_dbs(files_map):
    """
    Loads multiple JSON files (structured as LISTS) and merges them 
    into one dictionary.
    
    It adds a prefix to each key (e.g., "ipc_") and uses the
    'section' or 'article' number from *within* the JSON object as the key.
    
    Args:
        files_map (dict): A dictionary mapping {prefix: filename}
                          e.g., {"ipc_": "ipc.json"}
    
    Returns:
        dict: A single merged dictionary.
    """
    master_db = {}
    print("--- Loading all legal databases... ---")
    
    for prefix, filename in files_map.items():
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f) 
                print(f"[SUCCESS] Loaded {filename}. Processing keys...")
                
                data_list = []
                # --- THIS IS THE FIX ---
                # COI.json has a different structure: [ [articles...], [parts...] ]
                # We need the first list: data[0]
                if filename == "COI.json":
                    try:
                        data_list = data[0] # Get the first list (of articles)
                    except TypeError:
                        print(f"[ERROR] COI.json has an unexpected format. Expecting [ [articles...], ... ]")
                        continue
                else:
                    # ipc.json and crpc.json are flat lists
                    data_list = data 

                count = 0
                for entry in data_list:
                    number_part = None
                    
                    # Check for all possible key names for the section/article number
                    if "section" in entry:
                        number_part = str(entry["section"]) # for crpc.json
                    elif "Section" in entry:
                        number_part = str(entry["Section"]) # for ipc.json
                    elif "ArtNo" in entry:
                        number_part = str(entry["ArtNo"])   # for COI.json
                    
                    if number_part:
                        # Creates a new, unique key: "ipc_302", "crpc_154", "art_21"
                        new_key = f"{prefix}{number_part}".lower()
                        master_db[new_key] = entry # Store the entire object
                        count += 1
                    else:
                        # Silently skip chapter headings or Preamble
                        pass
                    
                print(f"  > Processed {count} entries from {filename} with prefix '{prefix}'")

        except FileNotFoundError:
            print(f"[WARNING] {filename} not found. Please check the file name and location. Skipping this file.")
        except json.JSONDecodeError:
            print(f"[WARNING] Could not decode {filename}. File might be corrupt. Skipping.")
        except Exception as e:
            print(f"[ERROR] An unexpected error occurred with {filename}: {e}")
            
    print(f"--- Total entries loaded into LEGAL_DB: {len(master_db)} ---")
    return master_db

# --- UNCHANGED STRUCTURE: Your original databases ---
CASES_DB = {"cases": {}, "next_case_id": 1}

FILES_TO_LOAD = {
    "ipc_": "ipc.json",
    "crpc_": "crpc.json",
    "art_": "COI.json"  # For Constitution Articles
}
LEGAL_DB = load_and_prefix_dbs(FILES_TO_LOAD)


# --- UNCHANGED STRUCTURE: Your original functions ---

def get_legal_info(statute_id):
    """Get legal statute information from the merged DB."""
    statute = LEGAL_DB.get(statute_id.lower())
    if statute:
        # Find title: Check for "Name" (COI), then "title", then "section_title"
        title = statute.get("Name", statute.get("title", statute.get("section_title", "No title available")))
        
        # Find description: Check for "ArtDesc" (COI), "description", or "section_desc"
        description = statute.get("ArtDesc", statute.get("description", statute.get("section_desc")))

        # If simple description is missing (like in Art 19), build it from Clauses
        if description is None and "Clauses" in statute:
            description = ""
            for clause in statute.get("Clauses", []):
                description += f"({clause.get('ClauseNo')}) {clause.get('ClauseDesc')}\n"
                # Add sub-clauses if they exist
                for sub_clause in clause.get("SubClauses", []):
                    description += f"  ({sub_clause.get('SubClauseNo')}) {sub_clause.get('SubClauseDesc')}\n"
        
        # Final fallback
        if description is None:
            description = "No description available"

        return {
            "statute_id_found": statute_id.lower(),
            "title": title,
            "description": description.strip(), # Clean up any extra newlines
        }
    return {"error": f"Statute '{statute_id}' not found"}


def file_case(plaintiff_name, statute_id):
    """File a new case based on a legal statute."""
    # This function now uses get_legal_info to get the correct details
    statute_info = get_legal_info(statute_id.lower())
    if "error" in statute_info:
        return statute_info # Pass the "not found" error back

    case_id = CASES_DB["next_case_id"]
    CASES_DB["next_case_id"] += 1

    case = {
        "id": case_id,
        "plaintiff": plaintiff_name,
        "statute_id_filed": statute_id.lower(),
        "statute_title": statute_info.get("title"), # Get title from helper
        "statute_description": statute_info.get("description"), # Get desc from helper
        "status": "filed"
    }
    CASES_DB["cases"][case_id] = case

    return {
        "case_id": case_id,
        "message": f"Case {case_id} filed: {case['statute_title']} on behalf of {plaintiff_name}.",
        "statute_title": case['statute_title'],
        "plaintiff": case['plaintiff']
    }


def lookup_case(case_id):
    """Look up a filed case."""
    try:
        case = CASES_DB["cases"].get(int(case_id))
        if case:
            return {
                "case_id": case_id,
                "plaintiff": case["plaintiff"],
                "statute_id_filed": case["statute_id_filed"],
                "statute_title": case["statute_title"],
                "statute_description": case["statute_description"],
                "status": case["status"]
            }
        return {"error": f"Case {case_id} not found"}
    except ValueError:
        return {"error": f"Invalid case ID: '{case_id}'. Must be a number."}


# --- UNCHANGED STRUCTURE: Your original function map ---
FUNCTION_MAP = {
    'get_legal_info': get_legal_info,
    'file_case': file_case,
    'lookup_case': lookup_case
}

# --- EXAMPLE USAGE (For testing) ---
if __name__ == "__main__":
    
    if len(LEGAL_DB) > 0:
        print("\n--- 1. Testing 'get_legal_info' (IPC) ---")
        info_ipc = get_legal_info("ipc_302")
        print(json.dumps(info_ipc, indent=2))
        
        print("\n--- 2. Testing 'get_legal_info' (CrPC) ---")
        info_crpc = get_legal_info("crpc_154") # F.I.R.
        print(json.dumps(info_crpc, indent=2))
        
        print("\n--- 3. Testing 'get_legal_info' (Constitution Article 21) ---")
        info_art = get_legal_info("art_21") # Right to Life
        print(json.dumps(info_art, indent=2))
        
        print("\n--- 4. Testing 'get_legal_info' (Constitution Article 19) ---")
        info_art_19 = get_legal_info("art_19") # Complex article with clauses
        print(json.dumps(info_art_19, indent=2))

        print("\n--- 5. Testing 'file_case' ---")
        new_case = file_case("Aashay Kumar", "art_19")
        print(json.dumps(new_case, indent=2))
        
        print("\n--- 6. Testing 'lookup_case' ---")
        if new_case.get("case_id"):
            case_details = lookup_case(new_case.get("case_id"))
            print(json.dumps(case_details, indent=2))
    else:
        print("\n--- TESTING FAILED ---")
        print("LEGAL_DB is empty. Please ensure your JSON files (ipc.json, crpc.json, COI.json) are in the same folder as the script.")