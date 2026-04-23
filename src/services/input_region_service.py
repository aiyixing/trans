import threading
from typing import Dict, Optional, Tuple

from src.utils.config_loader import get_config
from src.utils.coordinate_calculator import CoordinateCalculator, get_coordinate_calculator
from src.utils.logger import get_logger


class InputRegionService:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if InputRegionService._initialized:
            return
        InputRegionService._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self.coord_calc = get_coordinate_calculator()
        self._lock = threading.Lock()

        self._load_input_box_config()
        self._print_config_summary()

    def _load_input_box_config(self):
        self.bottom_margin_ratio = self.config.get(
            "trae.window.input_box.bottom_margin_ratio", 0.15
        )
        self.height_ratio = self.config.get(
            "trae.window.input_box.height_ratio", 0.08
        )
        self.width_ratio = self.config.get(
            "trae.window.input_box.width_ratio", 0.7
        )
        self.horizontal_offset = self.config.get(
            "trae.window.input_box.horizontal_offset", 0.0
        )

    def _print_config_summary(self):
        self.logger.info("\n" + "="*70)
        self.logger.info("  输入区域服务初始化完成")
        self.logger.info("="*70)
        self.logger.info(f"  底部边距比例: {self.bottom_margin_ratio}")
        self.logger.info(f"  高度比例: {self.height_ratio}")
        self.logger.info(f"  宽度比例: {self.width_ratio}")
        self.logger.info(f"  水平偏移: {self.horizontal_offset}")
        self.logger.info("="*70 + "\n")

    def _normalize_window_bounds(self, window_info: Dict) -> Dict[str, int]:
        if "ui_state" in window_info:
            ui_state = window_info["ui_state"]
            return {
                "x": ui_state.get("x", 0),
                "y": ui_state.get("y", 0),
                "width": ui_state.get("width", 0),
                "height": ui_state.get("height", 0)
            }
        
        if "bounds" in window_info:
            bounds = window_info["bounds"]
            if isinstance(bounds, dict):
                return {
                    "x": bounds.get("x", 0),
                    "y": bounds.get("y", 0),
                    "width": bounds.get("width", 0),
                    "height": bounds.get("height", 0)
                }
            elif isinstance(bounds, (list, tuple)) and len(bounds) >= 4:
                return {
                    "x": bounds[0],
                    "y": bounds[1],
                    "width": bounds[2],
                    "height": bounds[3]
                }
        
        return {
            "x": window_info.get("x", 0),
            "y": window_info.get("y", 0),
            "width": window_info.get("width", 0),
            "height": window_info.get("height", 0)
        }

    def estimate_input_box_bounds(
        self,
        window_bounds: Dict[str, int],
        bottom_margin_ratio: Optional[float] = None,
        height_ratio: Optional[float] = None,
        width_ratio: Optional[float] = None,
        horizontal_offset: Optional[float] = None
    ) -> Dict[str, int]:
        bm_ratio = bottom_margin_ratio if bottom_margin_ratio is not None else self.bottom_margin_ratio
        h_ratio = height_ratio if height_ratio is not None else self.height_ratio
        w_ratio = width_ratio if width_ratio is not None else self.width_ratio
        h_offset = horizontal_offset if horizontal_offset is not None else self.horizontal_offset

        win_x = window_bounds.get("x", 0)
        win_y = window_bounds.get("y", 0)
        win_width = window_bounds.get("width", 0)
        win_height = window_bounds.get("height", 0)

        if win_width <= 0 or win_height <= 0:
            self.logger.warning("[InputRegionService] 窗口尺寸无效，无法估算输入框位置")
            return {"x": 0, "y": 0, "width": 0, "height": 0}

        input_height = int(win_height * h_ratio)
        input_width = int(win_width * w_ratio)
        
        input_x = win_x + int((win_width - input_width) / 2) + int(win_width * h_offset)
        
        input_y = win_y + win_height - int(win_height * bm_ratio) - input_height

        bounds = {
            "x": input_x,
            "y": input_y,
            "width": input_width,
            "height": input_height
        }

        self.logger.info(
            f"[InputRegionService] 估算输入框边界: 窗口=({win_x},{win_y},{win_width}x{win_height}) "
            f"-> 输入框=({bounds['x']},{bounds['y']},{bounds['width']}x{bounds['height']})"
        )

        return bounds

    def calculate_input_region(
        self,
        window_info: Dict,
        **kwargs
    ) -> Dict:
        self.logger.info("[InputRegionService] 计算输入区域")

        window_bounds = self._normalize_window_bounds(window_info)
        
        input_bounds = self.estimate_input_box_bounds(window_bounds, **kwargs)
        
        click_point = self.coord_calc.get_center_point(input_bounds)
        
        relative_position = self.coord_calc.calculate_relative_position(
            input_bounds, window_bounds
        )

        result = {
            "window_bounds": window_bounds,
            "input_bounds": input_bounds,
            "click_point": click_point,
            "relative_position": relative_position,
            "screenshot_region": (
                input_bounds["x"],
                input_bounds["y"],
                input_bounds["width"],
                input_bounds["height"]
            )
        }

        self.logger.info(
            f"[InputRegionService] 输入区域计算完成: "
            f"点击坐标=({click_point[0]}, {click_point[1]}), "
            f"区域=({input_bounds['x']},{input_bounds['y']},{input_bounds['width']}x{input_bounds['height']})"
        )

        return result

    def get_input_click_coordinates(
        self,
        window_info: Dict,
        **kwargs
    ) -> Tuple[int, int]:
        region = self.calculate_input_region(window_info, **kwargs)
        return region["click_point"]

    def get_input_box_bounds_for_screenshot(
        self,
        window_info: Dict,
        expand_pixels: int = 10,
        **kwargs
    ) -> Tuple[int, int, int, int]:
        region = self.calculate_input_region(window_info, **kwargs)
        bounds = region["input_bounds"]
        
        x = max(0, bounds["x"] - expand_pixels)
        y = max(0, bounds["y"] - expand_pixels)
        width = bounds["width"] + expand_pixels * 2
        height = bounds["height"] + expand_pixels * 2
        
        return (x, y, width, height)

    def calculate_relative_click_position(
        self,
        window_info: Dict,
        **kwargs
    ) -> Dict[str, float]:
        region = self.calculate_input_region(window_info, **kwargs)
        return region["relative_position"]

    def format_region_info(
        self,
        region: Dict
    ) -> str:
        window_bounds = region["window_bounds"]
        input_bounds = region["input_bounds"]
        click_point = region["click_point"]
        rel_pos = region["relative_position"]

        lines = []
        lines.append("="*70)
        lines.append("  输入框位置信息")
        lines.append("="*70)
        lines.append("")
        lines.append("窗口坐标系统:")
        lines.append(f"  绝对点击位置: ({click_point[0]}, {click_point[1]})")
        lines.append(f"  区域边界: ({input_bounds['x']}, {input_bounds['y']}, "
                     f"{input_bounds['x'] + input_bounds['width']}, "
                     f"{input_bounds['y'] + input_bounds['height']})")
        lines.append("")
        lines.append("相对窗口比例:")
        lines.append(f"  水平位置: {rel_pos['x_ratio'] * 100:.1f}% (居中)")
        lines.append(f"  垂直位置: {(rel_pos['y_ratio'] + rel_pos['height_ratio'] / 2) * 100:.1f}% "
                     f"(距底部约 {(1 - rel_pos['y_ratio'] - rel_pos['height_ratio']) * 100:.1f}%)")
        lines.append("")
        lines.append("推荐操作:")
        lines.append(f"  点击坐标: ({click_point[0]}, {click_point[1]})")
        lines.append(f"  截图区域: ({region['screenshot_region'][0]}, "
                     f"{region['screenshot_region'][1]}, "
                     f"{region['screenshot_region'][2]}, "
                     f"{region['screenshot_region'][3]})  # x, y, width, height")
        lines.append("")
        lines.append("="*70)

        return "\n".join(lines)

    def update_config(
        self,
        bottom_margin_ratio: Optional[float] = None,
        height_ratio: Optional[float] = None,
        width_ratio: Optional[float] = None,
        horizontal_offset: Optional[float] = None
    ):
        with self._lock:
            if bottom_margin_ratio is not None:
                self.bottom_margin_ratio = bottom_margin_ratio
            if height_ratio is not None:
                self.height_ratio = height_ratio
            if width_ratio is not None:
                self.width_ratio = width_ratio
            if horizontal_offset is not None:
                self.horizontal_offset = horizontal_offset

        self.logger.info(
            f"[InputRegionService] 配置已更新: "
            f"bottom_margin={self.bottom_margin_ratio}, "
            f"height={self.height_ratio}, "
            f"width={self.width_ratio}, "
            f"offset={self.horizontal_offset}"
        )

    def get_current_config(self) -> Dict[str, float]:
        return {
            "bottom_margin_ratio": self.bottom_margin_ratio,
            "height_ratio": self.height_ratio,
            "width_ratio": self.width_ratio,
            "horizontal_offset": self.horizontal_offset
        }


def get_input_region_service() -> InputRegionService:
    return InputRegionService()
