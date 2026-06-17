import os
import json
import glob
from collections import Counter

import time
audit_dir = r"C:\Users\fortr\umamusume-sweepy\userdata\audit"
files = glob.glob(os.path.join(audit_dir, "*", "state.json"))
files.sort()
current_time = time.time()
files = [f for f in files if current_time - os.path.getmtime(f) <= 3600]


total_turns = 0
shop_purchases = []
races_run = 0
trainings_done = 0
rests_done = 0
items_used_list = []
failed_chains = 0
zero_energy_races = 0

for f in files:
    with open(f, 'r', encoding='utf-8') as file:
        try:
            data = json.load(file)
            dtype = data.get("type")
            if dtype == "turn_decision":
                total_turns += 1
                op = data.get("turn_operation", {})
                if op is None: op = {}
                
                op_type = str(op.get("turn_operation_type"))
                if '5' in op_type or 'RACE' in op_type:
                    races_run += 1
                    energy = data.get('turn_info', {}).get('cached_energy', 100)
                    if energy < 20: 
                        zero_energy_races += 1
                elif '1' in op_type or 'TRAIN' in op_type:
                    trainings_done += 1
                elif '2' in op_type or 'REST' in op_type:
                    rests_done += 1
                    
                ti = data.get("turn_info", {})
                if isinstance(ti, dict) and ti.get("items_used"):
                    items_used_list.extend(ti.get("items_used", []))

            elif dtype == "shop_decision":
                bought = data.get("targets_bought") or data.get("decision", [])
                shop_purchases.extend(bought)
        except Exception as e:
            pass

with open("scripts/audit_results.txt", "w", encoding="utf-8") as out:
    out.write(f"Total Turn Decisions Logged: {total_turns}\n")
    out.write(f"Races Run: {races_run} (Races at <20 energy: {zero_energy_races})\n")
    out.write(f"Trainings: {trainings_done}\n")
    out.write(f"Rests Taken: {rests_done}\n")
    out.write("-" * 30 + "\n")
    out.write("Top 10 Shop Items Bought:\n")
    for k, v in Counter(shop_purchases).most_common(10):
        out.write(f"  {k}: {v}\n")
    out.write("-" * 30 + "\n")
    out.write("Top Items Used during turns:\n")
    for k, v in Counter(items_used_list).most_common(10):
        out.write(f"  {k}: {v}\n")
