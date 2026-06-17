import csv
import json
import os

targets = [
("Niigata Junior Stakes", "Junior"),
("Sapporo Junior Stakes", "Junior"),
("Saudi Arabia Royal Cup", "Junior"),
("Artemis Stakes", "Junior"),
("Tokyo Sports Hai Junior Stakes", "Junior"),
("Hanshin Juvenile Fillies", "Junior"),
("Hopeful Stakes", "Junior"),
("Kyodo News Hai", "Classic"),
("Spring Stakes", "Classic"),
("Oka Sho", "Classic"),
("NHK Mile Cup", "Classic"),
("Japanese Oaks", "Classic"),
("Takarazuka Kinen", "Classic"),
("Niigata Kinen", "Classic"),
("All Comers", "Classic"),
("Shuka Sho", "Classic"),
("Queen Elizabeth II Cup", "Classic"),
("Mile Championship", "Classic"),
("Nikkei Shinshun Hai", "Senior"),
("American JCC", "Senior"),
("Kyoto Kinen", "Senior"),
("Nakayama Umamusume Stakes", "Senior"),
("Osaka Hai", "Senior"),
("Fukushima Umamusume Stakes", "Senior"),
("Victoria Mile", "Senior"),
("Yasuda Kinen", "Senior"),
("Takarazuka Kinen", "Senior"),
("Niigata Kinen", "Senior"),
("Fuchu Umamusume Stakes", "Senior"),
("Tenno Sho (Autumn)", "Senior"),
("Queen Elizabeth II Cup", "Senior"),
("Japan Cup", "Senior")
]

race_ids = []
found_targets = set()
with open('resource/umamusume/data/race.csv', 'r', encoding="utf-8") as file:
    reader = csv.reader(file)
    for row in reader:
        if len(row) >= 4 and row[0].isdigit():
            period = int(row[0])
            race_id = int(row[1])
            name = row[3].strip()
            
            p_str = ""
            if 1 <= period <= 24: p_str = "Junior"
            elif 25 <= period <= 48: p_str = "Classic"
            elif 49 <= period <= 78: p_str = "Senior"
            
            for t_name, t_period in targets:
                if t_name == name and t_period == p_str:
                    if (t_name, t_period) not in found_targets:
                        found_targets.add((t_name, t_period))
                        race_ids.append((period, race_id, name))

# Sort chronologically
race_ids.sort(key=lambda x: x[0])
final_list = [rid for p, rid, n in race_ids]

print(f"Found races: {len(final_list)} / {len(targets)}")
if len(final_list) != len(targets):
    missing = set(targets) - found_targets
    print("Missing combinations:", missing)

# Update fuiji.json
preset_path = r'userdata\umamusume\presets\fuiji.json'
with open(preset_path, 'r', encoding='utf-8') as f:
    data = json.load(f)
    
data['race_list'] = final_list

with open(preset_path, 'w', encoding='utf-8') as f:
    json.dump(data, f, separators=(',', ':'))

print("Successfully updated fuiji.json with the new chronological race_list!")
