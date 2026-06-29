# clean_data.py
import csv
import glob
import os

def clean_file(filepath):
    rows = []
    seen = set()
    header = None
    
    with open(filepath, "r") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames
        for row in reader:
            # Skip duplicate headers embedded in file
            if list(row.values())[0] == 'trial':
                continue
            # Create unique key to deduplicate
            key = (row['trial'], row.get('detected_x', row.get('target_x', '')), row['success'])
            if key not in seen:
                seen.add(key)
                rows.append(row)
    
    return header, rows

def get_last_run(rows):
    """Extract only the last complete run from a file."""
    # Find where trial numbers reset to 1
    runs = []
    current_run = []
    prev_trial = None
    
    for row in rows:
        trial = int(row['trial'])
        if prev_trial is not None and trial <= prev_trial:
            runs.append(current_run)
            current_run = []
        current_run.append(row)
        prev_trial = trial
    
    if current_run:
        runs.append(current_run)
    
    return runs

# Process vision files
print("=== VISION FILES ===")
vision_files = sorted(glob.glob(
    "/home/u2824917/dobot_vision/Vision_results/*.csv"
))

for filepath in vision_files:
    header, rows = clean_file(filepath)
    runs = get_last_run(rows)
    fname = os.path.basename(filepath)
    print(f"\n{fname}: {len(rows)} unique rows, {len(runs)} run(s)")
    for i, run in enumerate(runs):
        successes = sum(1 for r in run if r['success'].lower() == 'true')
        print(f"  Run {i+1}: {len(run)} trials, {successes} successes")

# Process coordinate files
print("\n=== COORDINATE FILES ===")
coord_files = sorted(glob.glob(
    "/home/u2824917/dobot_vision/Final_coordinate_results/*.csv"
))

for filepath in coord_files:
    header, rows = clean_file(filepath)
    runs = get_last_run(rows)
    fname = os.path.basename(filepath)
    print(f"\n{fname}: {len(rows)} unique rows, {len(runs)} run(s)")
    for i, run in enumerate(runs):
        successes = sum(1 for r in run if r['success'].lower() == 'true')
        print(f"  Run {i+1}: {len(run)} trials, {successes} successes")
