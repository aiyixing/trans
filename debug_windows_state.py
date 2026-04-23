"""
调试脚本：详细检查 windowsState 的结构
"""

import json
import os

def debug_windows_state():
    storage_json_path = os.path.join(
        os.environ.get("APPDATA", ""),
        "Trae CN",
        "User",
        "globalStorage",
        "storage.json"
    )
    
    with open(storage_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    print("="*80)
    print("windowsState 详细结构:")
    print("="*80)
    
    windows_state = data.get("windowsState", {})
    print(f"windowsState 类型: {type(windows_state)}")
    print(f"windowsState 键: {list(windows_state.keys())}")
    
    print("\n" + "-"*80)
    print("1. lastActiveWindow:")
    print("-"*80)
    last_active = windows_state.get("lastActiveWindow", {})
    print(f"  类型: {type(last_active)}")
    if isinstance(last_active, dict):
        for key, value in last_active.items():
            print(f"  {key}: {value}")
    
    print("\n" + "-"*80)
    print("2. 检查是否有其他窗口列表键:")
    print("-"*80)
    
    for key in windows_state.keys():
        value = windows_state[key]
        if isinstance(value, list):
            print(f"\n  {key} (列表，长度: {len(value)}):")
            for i, item in enumerate(value):
                print(f"    项目 {i}: {type(item)}")
                if isinstance(item, dict):
                    print(f"      键: {list(item.keys())}")
                    for k, v in item.items():
                        if k in ["folder", "backupPath", "uiState", "folderUri", "backupFolder"]:
                            print(f"      {k}: {v}")
        elif isinstance(value, dict):
            print(f"\n  {key} (字典，键: {list(value.keys())}):")
    
    print("\n" + "="*80)
    print("3. 搜索所有可能包含窗口信息的键:")
    print("="*80)
    
    def search_for_window_info(obj, path="root", depth=0):
        if depth > 5:
            return
        
        if isinstance(obj, dict):
            for key, value in obj.items():
                key_lower = key.lower()
                if any(term in key_lower for term in ["window", "opened", "active", "folder", "backup", "uistate"]):
                    print(f"  找到相关键: {path}.{key}")
                    print(f"    类型: {type(value)}")
                    if isinstance(value, (str, int, float, bool)):
                        print(f"    值: {value}")
                    elif isinstance(value, dict):
                        print(f"    子键: {list(value.keys())}")
                    elif isinstance(value, list):
                        print(f"    列表长度: {len(value)}")
                
                search_for_window_info(value, f"{path}.{key}", depth + 1)
        
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                search_for_window_info(item, f"{path}[{i}]", depth + 1)
    
    search_for_window_info(data)
    
    print("\n" + "="*80)
    print("4. 完整打印 windowsState:")
    print("="*80)
    
    import pprint
    pprint.pprint(windows_state, width=120)


if __name__ == "__main__":
    debug_windows_state()
