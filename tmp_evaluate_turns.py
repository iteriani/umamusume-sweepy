import os
import json
import glob

audit_dir = r"C:\Users\fortr\umamusume-sweepy\userdata\audit"
files = glob.glob(os.path.join(audit_dir, "*", "state.json"))
files.sort()

turn_count = 0
for f in files:
    try:
        with open(f, 'r', encoding='utf-8') as file:
            data = json.load(file)
            dtype = data.get("type")
            
            if dtype == "shop_decision":
                bought = data.get("targets_bought") or data.get("decision", [])
                turn_info = data.get("turn_info", {})
                date = turn_info.get("date", 0) if isinstance(turn_info, dict) else 0
                print(f"Shop [Date {date}]: Bought -> {bought}")
            
            elif dtype == "turn_decision":
                turn_count += 1
                op = data.get("turn_operation", {}) or {}
                op_type = str(op.get("turn_operation_type", "UNKNOWN"))
                
                turn_info = data.get("turn_info", {})
                if isinstance(turn_info, dict):
                    date = turn_info.get("date", 0)
                    energy = turn_info.get("cached_energy", -1)
                else:
                    date = "?"
                    energy = -1
                
                if '5' in op_type or 'RACE' in op_type:
                    action = f"RACE ({op.get('race_id', '')})"
                elif '1' in op_type or 'TRAIN' in op_type:
                    action = f"TRAINING (Type: {op.get('training_type', '')})"
                elif '2' in op_type or 'REST' in op_type:
                    action = "REST"
                else:
                    action = op_type
                    
                print(f"Turn {turn_count:02d} [Date {date}]: Energy={energy} -> Action: {action}")
                
            elif dtype == "skill_decision":
                # We can skip skills or log it based on detail
                bought = data.get("targets_bought") or data.get("decision", [])
                print(f"Skill: Bought -> {bought}")
                
    except Exception as e:
        print(f"Error reading {f}: {e}")
