import os
import json
import time
import cv2
import traceback
import bot.base.log as logger

log = logger.get_logger(__name__)

AUDIT_DIR = r"C:\Users\fortr\umamusume-sweepy\userdata\audit"

def _ensure_dir():
    try:
        if not os.path.exists(AUDIT_DIR):
            os.makedirs(AUDIT_DIR, exist_ok=True)
    except Exception as e:
        log.error(f"Failed to create AUDIT_DIR absolute path: {e}")

def _safe_serialize(obj):
    try:
        from enum import Enum
        if isinstance(obj, Enum):
            return obj.value
        if hasattr(obj, '__dict__'):
            return {k: _safe_serialize(v) for k, v in obj.__dict__.items() if not k.startswith('_') and k not in ('cached_available_races', 'turn_info_history', 'scenario')}
        if isinstance(obj, (list, tuple, set)):
            return [_safe_serialize(v) for v in obj]
        if isinstance(obj, dict):
            return {k: _safe_serialize(v) for k, v in obj.items() if not str(k).startswith('_')}
        return obj if type(obj) in (int, float, str, bool, type(None)) else str(obj)
    except Exception:
        return str(obj)

def _get_dump_dir(ctx, prefix):
    _ensure_dir()
    
    run_folder = time.strftime("%Y%m%d_%H%M%S_run")
    if hasattr(ctx, 'cultivate_detail') and ctx.cultivate_detail is not None:
        if not hasattr(ctx.cultivate_detail, 'audit_run_id') or ctx.cultivate_detail.audit_run_id is None:
            ctx.cultivate_detail.audit_run_id = time.strftime("%Y%m%d_%H%M%S_run")
        run_folder = ctx.cultivate_detail.audit_run_id

    turn_str = "unknown_turn"
    if hasattr(ctx, 'cultivate_detail') and ctx.cultivate_detail and getattr(ctx.cultivate_detail, 'turn_info', None):
        turn_str = f"turn_{getattr(ctx.cultivate_detail.turn_info, 'date', 'unknown')}"

    ts = time.strftime("%Y%m%d_%H%M%S")
    ms = int((time.time() * 1000) % 1000)
    folder_name = f"{ts}_{ms:03d}_{prefix}"
    path = os.path.join(AUDIT_DIR, run_folder, turn_str, folder_name)
    os.makedirs(path, exist_ok=True)
    return path

def _save_data(path, img, data):
    try:
        if img is not None:
            cv2.imwrite(os.path.join(path, "screenshot.png"), img)
        with open(os.path.join(path, "state.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        log.error(f"Failed to save audit data: {e}")
        traceback.print_exc()

def log_turn_decision(ctx, img, turn_operation, extra_data=None):
    try:
        ti = getattr(ctx.cultivate_detail, 'turn_info', None)
        if ti and getattr(ti, 'turn_logged', False):
            return
            
        path = _get_dump_dir(ctx, "turn")
        state = {
            "type": "turn_decision",
            "turn_operation": _safe_serialize(turn_operation),
            "turn_info": _safe_serialize(getattr(ctx.cultivate_detail, 'turn_info', None)),
            "mant_coins": getattr(ctx.cultivate_detail, 'mant_coins', 0),
            "mant_afflictions": getattr(ctx.cultivate_detail, 'mant_afflictions', []),
            "mant_owned_items": getattr(ctx.cultivate_detail, 'mant_owned_items', []),
            "mant_shop_items": getattr(ctx.cultivate_detail, 'mant_shop_items', []),
        }
        if extra_data:
            state["extra"] = extra_data
        _save_data(path, img, state)
        if ti:
            ti.turn_logged = True
        log.info(f"Audit log saved to {path}")
    except Exception as e:
        log.error(f"Audit log error: {e}")

def log_shop_decision(ctx, available_items, targets_bought):
    try:
        path = _get_dump_dir(ctx, "shop")
        state = {
            "type": "shop_decision",
            "decision": targets_bought,
            "turn_info": _safe_serialize(getattr(ctx.cultivate_detail, 'turn_info', None)),
            "available_items": _safe_serialize(available_items),
            "targets_bought": targets_bought,
            "mant_coins": getattr(ctx.cultivate_detail, 'mant_coins', 0),
            "mant_afflictions": getattr(ctx.cultivate_detail, 'mant_afflictions', []),
            "mant_owned_items": getattr(ctx.cultivate_detail, 'mant_owned_items', []),
        }
        img = None
        if hasattr(ctx, 'current_screen') and ctx.current_screen is not None:
            img = ctx.current_screen
        elif hasattr(ctx, 'ctrl'):
            img = ctx.ctrl.get_screen()
            
        _save_data(path, img, state)
        log.info(f"Audit shop log saved to {path}")
    except Exception as e:
        log.error(f"Audit log error: {e}")

def log_skill_decision(ctx, img, skill_list, targets_bought):
    try:
        path = _get_dump_dir(ctx, "skill")
        sp = 0
        try:
            sp = getattr(ctx.cultivate_detail.turn_info.uma_attribute, 'skill_point', 0)
        except Exception:
            pass
            
        state = {
            "type": "skill_decision",
            "decision": targets_bought,
            "turn_info": _safe_serialize(getattr(ctx.cultivate_detail, 'turn_info', None)),
            "skill_list": _safe_serialize(skill_list),
            "targets_bought": targets_bought,
            "skill_points": sp,
            "mant_coins": getattr(ctx.cultivate_detail, 'mant_coins', 0),
            "mant_afflictions": getattr(ctx.cultivate_detail, 'mant_afflictions', []),
            "mant_owned_items": getattr(ctx.cultivate_detail, 'mant_owned_items', []),
        }
        _save_data(path, img, state)
        log.info(f"Audit skill log saved to {path}")
    except Exception as e:
        log.error(f"Audit log error: {e}")

def log_item_use(ctx, item_name, extra_data=None):
    try:
        path = _get_dump_dir(ctx, "item_use")
        state = {
            "type": "item_use",
            "item_name": item_name,
            "turn_info": _safe_serialize(getattr(ctx.cultivate_detail, 'turn_info', None)),
            "mant_coins": getattr(ctx.cultivate_detail, 'mant_coins', 0),
            "mant_afflictions": getattr(ctx.cultivate_detail, 'mant_afflictions', []),
            "mant_owned_items": getattr(ctx.cultivate_detail, 'mant_owned_items', []),
        }
        if extra_data:
            state["extra"] = extra_data
        img = None
        if hasattr(ctx, 'current_screen') and ctx.current_screen is not None:
            img = ctx.current_screen
        elif hasattr(ctx, 'ctrl'):
            img = ctx.ctrl.get_screen()
        _save_data(path, img, state)
        log.info(f"Audit item log saved to {path}")
    except Exception as e:
        log.error(f"Audit item log error: {e}")
