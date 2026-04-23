import json
import os
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import unquote, urlparse

from src.utils.config_loader import get_config
from src.utils.logger import get_logger


class TraeDataParser:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if TraeDataParser._initialized:
            return
        TraeDataParser._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self._lock = threading.Lock()

        self._data_dir = self._resolve_data_directory()
        self._storage_json_path = self._get_storage_json_path()
        self._workspace_storage_path = self._get_workspace_storage_path()

        self._cache: Dict[str, Any] = {}
        self._cache_timestamp: float = 0
        self._cache_ttl = 5.0

        self._print_config_summary()

    def _resolve_data_directory(self) -> str:
        configured_path = self.config.get("trae.data_directory", "${APPDATA}/Trae CN")
        
        env_vars = {
            "${APPDATA}": os.environ.get("APPDATA", ""),
            "${USERPROFILE}": os.environ.get("USERPROFILE", ""),
            "${LOCALAPPDATA}": os.environ.get("LOCALAPPDATA", ""),
        }
        
        resolved_path = configured_path
        for var, value in env_vars.items():
            resolved_path = resolved_path.replace(var, value)
        
        return os.path.abspath(resolved_path)

    def _get_storage_json_path(self) -> str:
        relative_path = self.config.get("trae.paths.storage_json", "globalStorage/storage.json")
        return os.path.join(self._data_dir, relative_path)

    def _get_workspace_storage_path(self) -> str:
        relative_path = self.config.get("trae.paths.workspace_storage", "workspaceStorage")
        return os.path.join(self._data_dir, relative_path)

    def _print_config_summary(self):
        self.logger.info("\n" + "="*70)
        self.logger.info("  Trae数据解析器初始化完成")
        self.logger.info("="*70)
        self.logger.info(f"  数据目录: {self._data_dir}")
        self.logger.info(f"  Storage JSON: {self._storage_json_path}")
        self.logger.info(f"  Workspace存储: {self._workspace_storage_path}")

    def is_storage_json_available(self) -> bool:
        return os.path.exists(self._storage_json_path)

    def is_data_directory_available(self) -> bool:
        return os.path.exists(self._data_dir)

    def get_availability_info(self) -> Dict[str, Any]:
        return {
            "data_directory_exists": self.is_data_directory_available(),
            "data_directory_path": self._data_dir,
            "storage_json_exists": self.is_storage_json_available(),
            "storage_json_path": self._storage_json_path,
            "available": self.is_storage_json_available()
        }

    def get_availability_error_message(self) -> str:
        info = self.get_availability_info()
        
        lines = []
        lines.append("="*70)
        lines.append("  错误: Trae数据文件不可用")
        lines.append("="*70)
        lines.append("")
        
        if not info["data_directory_exists"]:
            lines.append(f"  数据目录不存在:")
            lines.append(f"    {info['data_directory_path']}")
        else:
            lines.append(f"  数据目录存在:")
            lines.append(f"    {info['data_directory_path']}")
        
        lines.append("")
        
        if not info["storage_json_exists"]:
            lines.append(f"  Storage JSON不存在:")
            lines.append(f"    {info['storage_json_path']}")
        else:
            lines.append(f"  Storage JSON存在:")
            lines.append(f"    {info['storage_json_path']}")
        
        lines.append("")
        lines.append("  可能的原因:")
        lines.append("    1. Trae CN 应用程序未启动")
        lines.append("    2. Trae CN 已启动但未打开任何项目")
        lines.append("    3. 数据目录路径配置不正确")
        lines.append("")
        lines.append("  解决方案:")
        lines.append("    1. 启动 Trae CN 应用程序")
        lines.append("    2. 在 Trae CN 中打开至少一个项目")
        lines.append("    3. 检查配置文件中 trae.data_directory 设置")
        lines.append("")
        lines.append("  注意:")
        lines.append("    - 原有命令 (start, list, send, interrupt 等) 不受影响")
        lines.append("    - 这些命令使用 GUI-TOOL 方式检测和操作窗口")
        lines.append("="*70)
        
        return "\n".join(lines)

    def _is_cache_valid(self) -> bool:
        import time
        return (time.time() - self._cache_timestamp) < self._cache_ttl and self._cache

    def _update_cache(self, data: Dict[str, Any]):
        import time
        self._cache = data
        self._cache_timestamp = time.time()

    def _read_storage_json(self) -> Dict[str, Any]:
        if self._is_cache_valid():
            self.logger.debug("[TraeDataParser] 使用缓存的storage.json数据")
            return self._cache.get("storage_json", {})

        if not os.path.exists(self._storage_json_path):
            self.logger.warning(f"[TraeDataParser] Storage JSON文件不存在: {self._storage_json_path}")
            return {}

        try:
            with open(self._storage_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self._update_cache({"storage_json": data})
            self.logger.info(f"[TraeDataParser] 成功读取storage.json，数据大小: {len(str(data))} 字符")
            return data
        except json.JSONDecodeError as e:
            self.logger.error(f"[TraeDataParser] 解析storage.json失败: {e}")
            return {}
        except Exception as e:
            self.logger.exception(f"[TraeDataParser] 读取storage.json时发生错误: {e}")
            return {}

    def _decode_file_url(self, file_url: str) -> str:
        if not file_url:
            return ""
        
        if file_url.startswith("file:///"):
            path = file_url[8:]
        elif file_url.startswith("file://"):
            path = file_url[7:]
        else:
            path = file_url
        
        path = unquote(path)
        
        path = path.replace("/", os.sep)
        
        if len(path) >= 2 and path[1] == ":":
            pass
        elif path.startswith(os.sep) and len(path) > 3 and path[2] == ":":
            path = path[1:]
        
        return path

    def _parse_ui_state(self, ui_state: Dict[str, Any]) -> Dict[str, Any]:
        if not ui_state:
            return {
                "x": 0,
                "y": 0,
                "width": 0,
                "height": 0,
                "mode": 0,
                "mode_name": "unknown"
            }
        
        mode = ui_state.get("mode", 0)
        mode_names = {
            0: "normal",
            1: "minimized",
            2: "maximized",
            3: "fullscreen"
        }
        
        return {
            "x": ui_state.get("x", 0),
            "y": ui_state.get("y", 0),
            "width": ui_state.get("width", 0),
            "height": ui_state.get("height", 0),
            "mode": mode,
            "mode_name": mode_names.get(mode, "unknown")
        }

    def get_opened_windows(self) -> List[Dict[str, Any]]:
        self.logger.info("[TraeDataParser] 获取已打开窗口列表")
        
        storage_data = self._read_storage_json()
        
        if not storage_data:
            self.logger.warning("[TraeDataParser] 无法获取storage.json数据")
            return []
        
        opened_windows = storage_data.get("openedWindows", [])
        
        if not isinstance(opened_windows, list):
            self.logger.warning(f"[TraeDataParser] openedWindows格式不正确，期望列表，得到: {type(opened_windows)}")
            return []
        
        result = []
        for idx, window in enumerate(opened_windows):
            if not isinstance(window, dict):
                self.logger.warning(f"[TraeDataParser] 窗口数据格式不正确，索引: {idx}")
                continue
            
            folder_url = window.get("folder", "")
            folder_path = self._decode_file_url(folder_url)
            
            ui_state = self._parse_ui_state(window.get("uiState", {}))
            
            result.append({
                "index": idx,
                "folder_url": folder_url,
                "folder_path": folder_path,
                "backup_path": window.get("backupPath", ""),
                "ui_state": ui_state,
                "raw_data": window
            })
            
            self.logger.info(f"[TraeDataParser]   窗口 {idx}: 路径={folder_path}, 位置=({ui_state['x']}, {ui_state['y']}), 尺寸={ui_state['width']}x{ui_state['height']}")
        
        self.logger.info(f"[TraeDataParser] 共找到 {len(result)} 个已打开窗口")
        return result

    def get_window_by_path(self, folder_path: str) -> Optional[Dict[str, Any]]:
        self.logger.info(f"[TraeDataParser] 按路径查找窗口: {folder_path}")
        
        windows = self.get_opened_windows()
        
        target_path = os.path.normpath(folder_path)
        
        for window in windows:
            win_path = os.path.normpath(window.get("folder_path", ""))
            if win_path == target_path:
                self.logger.info(f"[TraeDataParser] 找到匹配窗口: {win_path}")
                return window
            
            if win_path.lower() == target_path.lower():
                self.logger.info(f"[TraeDataParser] 找到匹配窗口(大小写不敏感): {win_path}")
                return window
        
        self.logger.warning(f"[TraeDataParser] 未找到路径为 '{folder_path}' 的窗口")
        return None

    def get_window_ui_state(self, folder_path: str) -> Optional[Dict[str, Any]]:
        window = self.get_window_by_path(folder_path)
        if window:
            return window.get("ui_state")
        return None

    def list_workspace_ids(self) -> List[str]:
        self.logger.info("[TraeDataParser] 列出所有工作区ID")
        
        if not os.path.exists(self._workspace_storage_path):
            self.logger.warning(f"[TraeDataParser] Workspace存储目录不存在: {self._workspace_storage_path}")
            return []
        
        try:
            workspace_ids = [
                d for d in os.listdir(self._workspace_storage_path)
                if os.path.isdir(os.path.join(self._workspace_storage_path, d))
            ]
            
            self.logger.info(f"[TraeDataParser] 找到 {len(workspace_ids)} 个工作区")
            return workspace_ids
        except Exception as e:
            self.logger.exception(f"[TraeDataParser] 列出工作区时发生错误: {e}")
            return []

    def parse_workspace_json(self, workspace_id: str) -> Optional[Dict[str, Any]]:
        self.logger.info(f"[TraeDataParser] 解析工作区JSON: {workspace_id}")
        
        workspace_dir = os.path.join(self._workspace_storage_path, workspace_id)
        workspace_json = os.path.join(workspace_dir, "workspace.json")
        
        if not os.path.exists(workspace_json):
            self.logger.warning(f"[TraeDataParser] Workspace JSON不存在: {workspace_json}")
            return None
        
        try:
            with open(workspace_json, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self.logger.info(f"[TraeDataParser] 成功解析工作区 {workspace_id}")
            return data
        except Exception as e:
            self.logger.exception(f"[TraeDataParser] 解析workspace.json时发生错误: {e}")
            return None

    def get_all_projects_info(self) -> List[Dict[str, Any]]:
        self.logger.info("[TraeDataParser] 获取所有项目信息")
        
        opened_windows = self.get_opened_windows()
        workspace_ids = self.list_workspace_ids()
        
        projects = []
        
        for window in opened_windows:
            project_info = {
                "folder_path": window["folder_path"],
                "folder_url": window["folder_url"],
                "backup_path": window["backup_path"],
                "ui_state": window["ui_state"],
                "is_open": True,
                "workspace_id": None,
                "workspace_info": None
            }
            
            backup_path = window.get("backup_path", "")
            if backup_path:
                match = re.search(r'[\\/]([a-f0-9]{32})[\\/]?$', backup_path, re.IGNORECASE)
                if match:
                    project_info["workspace_id"] = match.group(1)
            
            projects.append(project_info)
        
        self.logger.info(f"[TraeDataParser] 共获取 {len(projects)} 个项目信息")
        return projects

    def refresh(self):
        self.logger.info("[TraeDataParser] 刷新缓存")
        self._cache = {}
        self._cache_timestamp = 0

    def get_data_directory(self) -> str:
        return self._data_dir

    def get_storage_json_path(self) -> str:
        return self._storage_json_path

    def get_workspace_storage_path(self) -> str:
        return self._workspace_storage_path


def get_trae_data_parser() -> TraeDataParser:
    return TraeDataParser()
