# analyse_final.py
import csv
import glob
import os
import numpy as np

def clean_file(filepath):
    rows = []
    seen = set()
    with open(filepath, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if list(row.values())[0] == 'trial':
                continue
            key = (row['trial'], row.get('detected_x', row.get('target_x', '')), row['success'])
            if key not in seen:
                seen.add(key)
                rows.append(row)
    return rows

def get_last_run(rows):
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

def analyse_dataset(files, label, exclude=None):
    exclude = exclude or []
    all_trials = []
    run_success_rates = []

    print(f"\n{'='*50}")
    print(f"{label}")
    print(f"{'='*50}")

    for filepath in sorted(files):
        fname = os.path.basename(filepath)
        if fname in exclude:
            print(f"  EXCLUDED: {fname}")
            continue

        rows = clean_file(filepath)
        runs = get_last_run(rows)
        run = runs[-1]  # always take last complete run

        successes = sum(1 for r in run if r['success'].lower() == 'true')
        rate = (successes / len(run)) * 100
        run_success_rates.append(rate)
        all_trials.extend(run)

        print(f"  {fname}: {len(run)} trials, "
              f"{successes} successes, {rate:.0f}%")

    total = len(all_trials)
    total_success = sum(1 for r in all_trials if r['success'].lower() == 'true')
    overall_rate = (total_success / total) * 100

    rates = np.array(run_success_rates)

    print(f"\n  Total trials:      {total}")
    print(f"  Total successes:   {total_success}")
    print(f"  Overall rate:      {overall_rate:.1f}%")
    print(f"  Mean run rate:     {rates.mean():.1f}%")
    print(f"  Std dev:           {rates.std():.1f}%")
    print(f"  Min run:           {rates.min():.0f}%")
    print(f"  Max run:           {rates.max():.0f}%")

    return overall_rate, rates

vision_files = glob.glob(
    "/home/u2824917/dobot_vision/Vision_results/*.csv"
)
coord_files = glob.glob(
    "/home/u2824917/dobot_vision/Final_coordinate_results/*.csv"
)

vision_rate, vision_rates = analyse_dataset(
    vision_files,
    "VISION-BASED CONTROL",
    exclude=[]
)

coord_rate, coord_rates = analyse_dataset(
    coord_files,
    "COORDINATE-BASED CONTROL",
    exclude=["final_coordinate_results2.csv"]
)

print(f"\n{'='*50}")
print(f"COMPARISON SUMMARY")
print(f"{'='*50}")
print(f"  Vision success rate:      {vision_rate:.1f}%")
print(f"  Coordinate success rate:  {coord_rate:.1f}%")
print(f"  Difference:               {abs(vision_rate - coord_rate):.1f}%")
better = "Vision" if vision_rate > coord_rate else "Coordinate"
print(f"  Better method:            {better}-based control")
