import os
import threading
from typing import Any, Dict, List, Optional, Tuple

from src.core.trae_data_parser import TraeDataParser, get_trae_data_parser
from src.services.input_region_service import InputRegionService, get_input_region_service
from src.utils.config_loader import get_config
from src.utils.coordinate_calculator import CoordinateCalculator, get_coordinate_calculator
from src.utils.gui_tool_wrapper import get_gui_tool
from src.utils.logger import get_logger


class TraeWindowService:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if TraeWindowService._initialized:
            return
        TraeWindowService._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self.data_parser = get_trae_data_parser()
        self.input_region_service = get_input_region_service()
        self.coord_calc = get_coordinate_calculator()
        self.gui_tool = get_gui_tool()
        self._lock = threading.Lock()

        self._window_cache: Dict[str, Dict[str, Any]] = {}
        self._actual_windows_cache: List[Dict[str, Any]] = []

        self._print_init_summary()

    def _print_init_summary(self):
        self.logger.info("\n" + "="*70)
        self.logger.info("  Trae窗口服务初始化完成")
        self.logger.info("="*70 + "\n")

    def list_opened_projects(self) -> List[Dict[str, Any]]:
        self.logger.info("[TraeWindowService] 列出已打开的项目")

        opened_windows = self.data_parser.get_opened_windows()
        
        projects = []
        for window in opened_windows:
            project_info = {
                "index": window["index"],
                "folder_path": window["folder_path"],
                "folder_url": window["folder_url"],
                "backup_path": window["backup_path"],
                "ui_state": window["ui_state"],
                "position": (
                    window["ui_state"]["x"],
                    window["ui_state"]["y"]
                ),
                "size": (
                    window["ui_state"]["width"],
                    window["ui_state"]["height"]
                ),
                "mode": window["ui_state"]["mode_name"]
            }
            projects.append(project_info)

        self.logger.info(f"[TraeWindowService] 共找到 {len(projects)} 个已打开项目")
        return projects

    def get_project_coordinates(self, folder_path: str) -> Optional[Dict[str, Any]]:
        self.logger.info(f"[TraeWindowService] 获取项目坐标: {folder_path}")

        window = self.data_parser.get_window_by_path(folder_path)
        if not window:
            self.logger.warning(f"[TraeWindowService] 未找到项目: {folder_path}")
            return None

        ui_state = window["ui_state"]
        
        coordinates = {
            "folder_path": window["folder_path"],
            "backup_path": window["backup_path"],
            "absolute_coordinates": {
                "x": ui_state["x"],
                "y": ui_state["y"],
                "width": ui_state["width"],
                "height": ui_state["height"]
            },
            "position": (ui_state["x"], ui_state["y"]),
            "size": (ui_state["width"], ui_state["height"]),
            "mode": ui_state["mode"],
            "mode_name": ui_state["mode_name"],
            "center_point": (
                ui_state["x"] + ui_state["width"] // 2,
                ui_state["y"] + ui_state["height"] // 2
            )
        }

        self.logger.info(
            f"[TraeWindowService] 项目坐标: 位置=({coordinates['position'][0]}, {coordinates['position'][1]}), "
            f"尺寸={coordinates['size'][0]}x{coordinates['size'][1]}"
        )

        return coordinates

    def get_project_input_region(self, folder_path: str) -> Optional[Dict[str, Any]]:
        self.logger.info(f"[TraeWindowService] 获取项目输入区域: {folder_path}")

        coordinates = self.get_project_coordinates(folder_path)
        if not coordinates:
            return None

        window_info = {
            "ui_state": coordinates["absolute_coordinates"]
        }

        input_region = self.input_region_service.calculate_input_region(window_info)
        
        result = {
            **coordinates,
            "input_region": input_region
        }

        self.logger.info(
            f"[TraeWindowService] 输入区域: 点击坐标={input_region['click_point']}"
        )

        return result

    def get_all_projects_with_input_regions(self) -> List[Dict[str, Any]]:
        self.logger.info("[TraeWindowService] 获取所有项目及其输入区域")

        projects = self.list_opened_projects()
        results = []

        for project in projects:
            input_region = self.get_project_input_region(project["folder_path"])
            if input_region:
                results.append(input_region)

        self.logger.info(f"[TraeWindowService] 共获取 {len(results)} 个项目的输入区域信息")
        return results

    def sync_with_actual_windows(self) -> Dict[str, Any]:
        self.logger.info("[TraeWindowService] 与实际Windows窗口同步")

        try:
            actual_windows = self.gui_tool.list_windows()
            self._actual_windows_cache = actual_windows
            
            target_process = self.config.get("process_monitor.target_process", "Trae CN.exe").lower()
            
            trae_windows = []
            for win in actual_windows:
                process_name = win.get("process", "").lower()
                if target_process in process_name:
                    trae_windows.append(win)

            opened_projects = self.list_opened_projects()
            
            matched = []
            unmatched_storage = []
            unmatched_actual = []

            for project in opened_projects:
                folder_path = project["folder_path"]
                project_name = os.path.basename(folder_path) if folder_path else "Unknown"
                
                matched_window = None
                for win in trae_windows:
                    title = win.get("title", "")
                    if project_name in title or (folder_path and folder_path.replace("\\", "/") in title):
                        matched_window = win
                        break
                
                if matched_window:
                    matched.append({
                        "project": project,
                        "actual_window": matched_window
                    })
                else:
                    unmatched_storage.append(project)

            for win in trae_windows:
                is_matched = any(
                    m["actual_window"].get("id") == win.get("id")
                    for m in matched
                )
                if not is_matched:
                    unmatched_actual.append(win)

            result = {
                "total_storage_windows": len(opened_projects),
                "total_actual_windows": len(trae_windows),
                "matched": matched,
                "unmatched_storage": unmatched_storage,
                "unmatched_actual": unmatched_actual,
                "sync_time": __import__("time").time()
            }

            self.logger.info(
                f"[TraeWindowService] 同步完成: 存储={result['total_storage_windows']}, "
                f"实际={result['total_actual_windows']}, 匹配={len(matched)}"
            )

            return result

        except Exception as e:
            self.logger.exception(f"[TraeWindowService] 同步窗口时发生错误: {e}")
            return {
                "error": str(e),
                "total_storage_windows": 0,
                "total_actual_windows": 0,
                "matched": [],
                "unmatched_storage": [],
                "unmatched_actual": []
            }

    def refresh_all(self):
        self.logger.info("[TraeWindowService] 刷新所有数据")
        self.data_parser.refresh()
        self._window_cache = {}
        self.sync_with_actual_windows()

    def format_project_list(self, projects: List[Dict[str, Any]]) -> str:
        lines = []
        lines.append("="*70)
        lines.append("  已打开的Trae项目")
        lines.append("="*70)
        lines.append("")

        if not projects:
            lines.append("  未找到已打开的项目")
        else:
            for i, project in enumerate(projects, 1):
                lines.append(f"{i}. 项目路径: {project['folder_path']}")
                lines.append(f"   窗口位置: ({project['position'][0]}, {project['position'][1]})")
                lines.append(f"   窗口尺寸: {project['size'][0]} x {project['size'][1]}")
                lines.append(f"   窗口模式: {project['mode']}")
                if project.get("backup_path"):
                    lines.append(f"   工作区ID: {os.path.basename(os.path.dirname(project['backup_path']))}")
                lines.append("")

        lines.append("="*70)
        return "\n".join(lines)

    def format_project_info(self, project_info: Dict[str, Any]) -> str:
        lines = []
        lines.append("="*70)
        lines.append("  项目信息")
        lines.append("="*70)
        lines.append("")
        lines.append(f"  路径: {project_info['folder_path']}")
        lines.append(f"  备份路径: {project_info.get('backup_path', 'N/A')}")
        lines.append("")
        lines.append("窗口UI状态:")
        abs_coord = project_info["absolute_coordinates"]
        lines.append(f"  位置: X={abs_coord['x']}, Y={abs_coord['y']}")
        lines.append(f"  尺寸: 宽度={abs_coord['width']}, 高度={abs_coord['height']}")
        lines.append(f"  模式: {project_info['mode_name']}")
        lines.append("")

        if "input_region" in project_info:
            ir = project_info["input_region"]
            cp = ir["click_point"]
            ib = ir["input_bounds"]
            rp = ir["relative_position"]

            lines.append("输入框估算位置:")
            lines.append(f"  点击坐标: ({cp[0]}, {cp[1]})")
            lines.append(f"  区域边界: 左={ib['x']}, 上={ib['y']}, 右={ib['x'] + ib['width']}, 下={ib['y'] + ib['height']}")
            lines.append(f"  相对位置: 水平居中，距底部约 {(1 - rp['y_ratio'] - rp['height_ratio']) * 100:.1f}%窗口高度")
            lines.append("")

        lines.append("="*70)
        return "\n".join(lines)

    def get_click_coordinates_for_project(self, folder_path: str) -> Optional[Tuple[int, int]]:
        input_region = self.get_project_input_region(folder_path)
        if input_region and "input_region" in input_region:
            return input_region["input_region"]["click_point"]
        return None

    def get_screenshot_region_for_project(self, folder_path: str) -> Optional[Tuple[int, int, int, int]]:
        input_region = self.get_project_input_region(folder_path)
        if input_region and "input_region" in input_region:
            return input_region["input_region"]["screenshot_region"]
        return None


def get_trae_window_service() -> TraeWindowService:
    return TraeWindowService()
