import json
import time
import os
import sys
from pydantic import BaseModel
from typing import List, Optional

# Add the project root to sys.path so we can import internal modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import start_career_from_request, RunCareerRequest, refresh_auth_before_serving, attach_turn_delay
from uma_api.client import UmaClient, get_ticket
from career_bot.runner import CareerRunner

def load_config(path="headless_config.json"):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: Could not find config file at {path}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in {path}: {e}")
        sys.exit(1)

def build_account_data(login_data, chara_map, support_map):
    umas = []
    parents = []
    parent_map = {}
    
    if login_data.get('card_list'):
        for c in login_data['card_list']:
            cid = str(c.get('card_id'))
            name = chara_map.get(cid, "Unknown")
            if "maruzensky" in name.lower() and c.get('star') == 3:
                pass
            umas.append({"id": cid, "name": name, "star": c.get('star')})
    
    if login_data.get('trained_chara'):
        for t in login_data['trained_chara']:
            tid = str(t.get('trained_chara_id'))
            cid = str(t.get('card_id'))
            name = chara_map.get(cid, "Unknown")
            p = {"instance_id": tid, "card_id": cid, "name": name, "rank": t.get('rank', 0)}
            parents.append(p)
            parent_map[tid] = p
            
    decks = []
    if login_data.get('support_card_deck_array'):
        for d in login_data['support_card_deck_array']:
            deck_cards = []
            for cid in d.get('support_card_id_array', []):
                sid = str(cid)
                if sid and sid != '0':
                    deck_cards.append({
                        "id": sid, 
                        "name": support_map.get(sid, {}).get("name", "Unknown"),
                        "rarity": support_map.get(sid, {}).get("rarity", ""),
                        "type": support_map.get(sid, {}).get("type", "")
                    })
            deck_id = d.get('deck_id', d.get('support_card_deck_id'))
            decks.append({
                "id": deck_id,
                "name": d.get('name', d.get('deck_name', f"Deck {deck_id}")),
                "cards": deck_cards
            })

    return {
        "umas": umas,
        "parents": parents,
        "parent_map": parent_map,
        "decks": decks
    }

def resolve_friend(client, support_card_id, support_card_name):
    print("Fetching available friends...")
    res = client.pre_single_mode()
    data = res.get('data', {})
    
    # Parse friend list using same logic as main.py's normalize_friend_cards
    friend_data = data.get('friend_support_card_data')
    if friend_data:
        summaries = friend_data.get('summary_user_info_array', [])
        support_cards = friend_data.get('support_card_data_array', [])
    else:
        summaries = data.get('summary_user_info_array', [])
        support_cards = data.get('support_card_data_array', [])
    
    # Build support card lookup
    support_by_key = {}
    for sc in support_cards or []:
        key = (sc.get('viewer_id'), sc.get('support_card_id'))
        support_by_key[key] = sc
    
    best_friend = None
    best_alt = None
    
    for info in summaries or []:
        viewer_id = info.get('viewer_id')
        card_id = info.get('support_card_id')
        if not viewer_id or not card_id:
            continue
        
        key = (viewer_id, card_id)
        card_data = support_by_key.get(key) or info.get('user_support_card') or {}
        lb = card_data.get('limit_break_count', 0)
        
        entry = {
            'viewer_id': viewer_id,
            'support_card_id': card_id,
            'limit_break_count': lb
        }
        
        # Check if this matches our preferred friend card
        if str(card_id) == str(support_card_id):
            if best_friend is None or lb > best_friend.get('limit_break_count', 0):
                best_friend = entry
        
        # Track best overall
        if best_alt is None or lb > best_alt.get('limit_break_count', 0):
            best_alt = entry
                
    if best_friend:
        print(f"Found preferred friend: {support_card_name} (LB{best_friend.get('limit_break_count', 0)})")
        return best_friend
        
    if best_alt:
        print(f"Preferred friend ({support_card_name}) not found. Using best available (card {best_alt.get('support_card_id')}, LB{best_alt.get('limit_break_count', 0)})")
        return best_alt
    
    print("Warning: No friend cards available!")
    return None

def poll_runner(runner, poll_interval=1.5):
    """Polls the career runner and prints progression information to the console."""
    last_action_count = 0
    print("\n--- Career Run Started ---")
    
    while runner and runner.status.get("running"):
        log = runner.status.get("action_history", [])
        
        if len(log) > last_action_count:
            # Print new actions
            for i in range(last_action_count, len(log)):
                action_data = log[i]
                action = action_data.get('action')
                turn = action_data.get('turn', '?')
                
                if action in ['command', 'race', 'race_progress', 'finish']:
                    detail = action_data.get('detail', '')
                    stats = action_data.get('stats', {})
                    
                    stats_str = ""
                    if stats:
                        stats_str = f" | HP {stats.get('hp', 0)}/{stats.get('max_hp', 100)} | MOOD {stats.get('motivation', 0)} | "
                        stats_str += f"SPD {stats.get('speed', 0)} STA {stats.get('stamina', 0)} PWR {stats.get('power', 0)} "
                        stats_str += f"GUT {stats.get('guts', 0)} WIT {stats.get('wit', 0)} SP {stats.get('skill_point', 0)}"
                    
                    print(f"[Turn {turn}] {action.upper()}: {detail}{stats_str}")
            
            last_action_count = len(log)
            
        time.sleep(poll_interval)
        
    print("--- Career Run Ended ---")
    last_error = runner.status.get("last_error", "") if runner else ""
    if last_error:
        print(f"ERROR: {last_error}")

def main():
    print("=== Starting Headless Career Bot ===")
    
    # 1. Load config
    cfg = load_config()
    print("Config loaded.")
    
    # Load game data maps
    try:
        with open("data/chara_list.json", "r", encoding="utf-8") as f:
            chara_map = json.load(f)
        with open("data/support_list.json", "r", encoding="utf-8") as f:
            support_map = json.load(f)
    except Exception as e:
        print(f"Error loading game data maps: {e}")
        sys.exit(1)
        
    # 2. Capture Auth (Requires game to be running)
    print("Capturing game auth via Frida...")
    import main as _main_mod
    auth_ok = refresh_auth_before_serving(timeout_sec=30)
    if not auth_ok:
        print("Failed to capture game auth. Is the game running and logged into the correct account?")
        sys.exit(1)
    print("Game auth captured successfully.")
    
    # Auth is stored in main.pending_game_auth_config by refresh_auth_before_serving
    auth_data = dict(_main_mod.pending_game_auth_config)
    if not auth_data:
        print("Error: Auth capture succeeded but pending_game_auth_config is empty.")
        sys.exit(1)
    
    # 3. Generate Steam Ticket
    steam_user = cfg.get("steam_username")
    steam_pass = cfg.get("steam_password")
    if not steam_user or not steam_pass:
        print("Steam credentials missing in headless_config.json")
        sys.exit(1)
        
    print(f"Generating Steam ticket for {steam_user}...")
    try:
        sid, tkt = get_ticket(steam_user, steam_pass)
        print("Steam ticket generated.")
    except Exception as e:
        print(f"Failed to generate Steam ticket: {e}")
        sys.exit(1)
        
    # Build client config
    client_cfg = dict(auth_data)
    client_cfg.update({
        'steam_id': sid,
        'steam_session_ticket': tkt,
        'steam_password_seed': steam_pass
    })
    
    # 4. Login
    print("Logging into Uma Musume servers...")
    client = attach_turn_delay(UmaClient(client_cfg, trace_enabled=False))
    
    try:
        res = client.login()
        if not res:
            print("Login failed: empty response")
            sys.exit(1)
        login_data = res.get('data', {})
        print("Login successful.")
    except Exception as e:
        print(f"Login failed: {e}")
        sys.exit(1)

    # 5. Resolve Defaults
    print("\nResolving defaults...")
    defaults = cfg.get("defaults", {})
    account_data = build_account_data(login_data, chara_map, support_map)
    
    # Resolve Deck
    target_deck_id = defaults.get("deck_id", 1)
    deck = next((d for d in account_data['decks'] if d['id'] == target_deck_id), None)
    if not deck:
        print(f"Error: Deck slot {target_deck_id} not found or invalid.")
        sys.exit(1)
    support_card_ids = [int(c['id']) for c in deck['cards']]
    print(f"Selected Deck: Slot {target_deck_id} ({deck['name']})")
    
    # Resolve Trainee
    target_trainee_id = str(defaults.get("trainee_card_id"))
    trainee = next((u for u in account_data['umas'] if str(u['id']) == target_trainee_id), None)
    if not trainee:
        print(f"Error: Trainee ID {target_trainee_id} not found in account.")
        sys.exit(1)
    print(f"Selected Trainee: {trainee['name']} (ID: {trainee['id']})")
    
    # Resolve Parents
    p1_id = str(defaults.get("parent_id_1"))
    p2_id = str(defaults.get("parent_id_2"))
    p1 = account_data['parent_map'].get(p1_id)
    p2 = account_data['parent_map'].get(p2_id)
    
    if not p1 or not p2:
        print(f"Error: Could not find one or both parents ({p1_id}, {p2_id}).")
        sys.exit(1)
    print(f"Selected Parents: {p1['name']} (ID: {p1['instance_id']}) and {p2['name']} (ID: {p2['instance_id']})")
    
    # Infinite Runner Loop
    run_count = 0
    while True:
        run_count += 1
        print(f"\n{'='*40}")
        print(f"Starting Career Run #{run_count}")
        print(f"{'='*40}")
        
        # We need to resolve the friend for EACH run because the available friend list changes
        friend = resolve_friend(client, defaults.get("friend_support_card_id"), defaults.get("friend_support_name"))
        if not friend:
            print("Error: Could not resolve a friend card.")
            sys.exit(1)
            
        friend_viewer_id = int(friend.get('viewer_id', 0))
        friend_card_id = int(friend.get('support_card_id', 0))
        
        req = RunCareerRequest(
            card_id=int(trainee['id']),
            support_card_ids=support_card_ids,
            friend_viewer_id=friend_viewer_id,
            friend_card_id=friend_card_id,
            parent_id_1=int(p1['instance_id']),
            parent_id_2=int(p2['instance_id']),
            deck_id=target_deck_id,
            scenario_id=cfg.get("scenario_id", 4),
            use_tp=cfg.get("use_tp", 30),
            difficulty_id=0,
            difficulty=0,
            is_boost=0,
            boost_story_event_id=0,
            preset_name=cfg.get("preset_name", "xguri parent"),
            max_steps=cfg.get("max_steps", 2500),
            auto_restart=False # We handle auto-restart in this python loop
        )
        
        try:
            print("Initiating career run via API...")
            
            # Setup main.py globals for start_career_from_request
            run_client = attach_turn_delay(UmaClient(client_cfg, trace_enabled=False))
            login_res = run_client.login()
            _main_mod.active_client = run_client
            _main_mod.update_start_state(login_res.get('data', {}))
            
            # Start the career
            started = _main_mod.start_career_from_request(req)
            if not started.get("success"):
                print(f"Failed to start career: {started.get('detail')}")
                if not cfg.get("auto_restart", True):
                    break
                time.sleep(10)
                continue
                
            # Run the career using the CareerRunner
            preset = _main_mod.preset_store.read_one(req.preset_name)
            _main_mod.career_runner.start(run_client, preset, started["result"], req.max_steps, restart_fn=None)
            
            # Since we are headless, we want to poll the runner and print status
            poll_runner(_main_mod.career_runner)
            
        except Exception as e:
            print(f"Failed to start/run career: {e}")
            
        if not cfg.get("auto_restart", True):
            print("Auto-restart disabled. Exiting.")
            break
            
        print("Waiting 10 seconds before starting the next run...")
        time.sleep(10)

if __name__ == "__main__":
    main()
