"""
罪名注册中心
负责加载和管理所有罪名配置
"""

import json
from pathlib import Path
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class CrimeRegistry:
    """罪名注册中心"""

    def __init__(self, data_dir: str = None):
        """
        初始化罪名注册中心

        Args:
            data_dir: 罪名配置文件目录路径
        """
        if data_dir is None:
            # 默认路径：backend/data/crimes/
            current_dir = Path(__file__).parent.parent
            data_dir = current_dir / "data" / "crimes"

        self.data_dir = Path(data_dir)
        self.crimes = {}
        self.common_factors = None

        # 加载所有罪名
        self._load_all_crimes()
        self._load_common_factors()

    def _load_all_crimes(self):
        """加载所有罪名配置"""
        if not self.data_dir.exists():
            logger.warning(f"罪名配置目录不存在: {self.data_dir}")
            return

        # 遍历目录中的所有JSON文件
        for config_file in self.data_dir.glob("*.json"):
            try:
                with open(config_file, "r", encoding="utf-8") as f:
                    crime_config = json.load(f)
                    crime_id = crime_config["meta"]["crime_id"]
                    self.crimes[crime_id] = crime_config
                    logger.info(f"已加载罪名: {crime_config['meta']['crime_name']} ({crime_id})")
            except Exception as e:
                logger.error(f"加载罪名配置失败 {config_file}: {e}")

        logger.info(f"共加载 {len(self.crimes)} 个罪名")

    def _load_common_factors(self):
        """加载通用量刑情节配置"""
        common_factors_file = Path(__file__).parent.parent / "data" / "common_factors.json"

        if common_factors_file.exists():
            try:
                with open(common_factors_file, "r", encoding="utf-8") as f:
                    self.common_factors = json.load(f)
                    logger.info("已加载通用量刑情节配置")
            except Exception as e:
                logger.error(f"加载通用量刑情节配置失败: {e}")
        else:
            logger.warning(f"通用量刑情节配置文件不存在: {common_factors_file}")

    def get_all_crimes(self) -> List[Dict]:
        """
        获取所有罪名列表

        Returns:
            罪名列表，每个元素包含 meta 信息
        """
        return [
            {
                "id": crime_id,
                "name": crime["meta"]["crime_name"],
                "category": crime["meta"]["category"],
                "description": crime["meta"].get("description", "")
            }
            for crime_id, crime in self.crimes.items()
        ]

    def get_crime_by_id(self, crime_id: str) -> Optional[Dict]:
        """
        根据ID获取罪名配置

        Args:
            crime_id: 罪名ID（如 theft, dangerous_driving）

        Returns:
            罪名配置字典，如果不存在返回 None
        """
        return self.crimes.get(crime_id)

    def get_crime_by_name(self, crime_name: str) -> Optional[Dict]:
        """
        根据名称获取罪名配置

        Args:
            crime_name: 罪名名称（如 盗窃罪）

        Returns:
            罪名配置字典，如果不存在返回 None
        """
        for crime_id, crime in self.crimes.items():
            if crime["meta"]["crime_name"] == crime_name:
                return crime
        return None

    def get_crimes_by_category(self, category: str) -> List[Dict]:
        """
        根据分类获取罪名列表

        Args:
            category: 分类名称（如 财产犯罪, 交通犯罪）

        Returns:
            该分类下的所有罪名
        """
        return [
            {
                "id": crime_id,
                "name": crime["meta"]["crime_name"],
                "description": crime["meta"].get("description", "")
            }
            for crime_id, crime in self.crimes.items()
            if crime["meta"].get("category") == category
        ]

    def get_all_categories(self) -> List[str]:
        """
        获取所有罪名分类

        Returns:
            分类列表
        """
        categories = set()
        for crime in self.crimes.values():
            category = crime["meta"].get("category")
            if category:
                categories.add(category)
        return sorted(list(categories))

    def get_common_factors(self) -> Optional[Dict]:
        """
        获取通用量刑情节配置

        Returns:
            通用量刑情节配置字典
        """
        return self.common_factors

    def get_mitigating_factors(self, crime_id: str = None) -> List[Dict]:
        """
        获取从轻情节列表

        Args:
            crime_id: 罪名ID，如果提供则返回该罪名的特定从轻情节+通用情节
                     如果不提供则只返回通用从轻情节

        Returns:
            从轻情节列表
        """
        factors = []

        # 通用从轻情节
        if self.common_factors:
            factors.extend(self.common_factors.get("mitigating_factors", []))

        # 罪名特定从轻情节
        if crime_id and crime_id in self.crimes:
            crime = self.crimes[crime_id]
            crime_factors = crime.get("mitigating_factors", [])
            factors.extend(crime_factors)

        return factors

    def get_aggravating_factors(self, crime_id: str = None) -> List[Dict]:
        """
        获取从重情节列表

        Args:
            crime_id: 罪名ID，如果提供则返回该罪名的特定从重情节+通用情节
                     如果不提供则只返回通用从重情节

        Returns:
            从重情节列表
        """
        factors = []

        # 通用从重情节
        if self.common_factors:
            factors.extend(self.common_factors.get("aggravating_factors", []))

        # 罪名特定从重情节
        if crime_id and crime_id in self.crimes:
            crime = self.crimes[crime_id]
            crime_factors = crime.get("aggravating_factors", [])
            factors.extend(crime_factors)

        return factors

    def check_exclusivity(self, selected_factors: List[str]) -> List[Dict]:
        """
        检查所选量刑情节是否有互斥

        Args:
            selected_factors: 已选择的情节ID列表

        Returns:
            互斥提示列表
        """
        warnings = []

        if self.common_factors:
            exclusive_groups = self.common_factors.get("exclusive_groups", [])

            for group in exclusive_groups:
                group_id = group["group_id"]
                factors_in_group = group["factors"]

                # 找出已选择且属于该互斥组的情节
                selected_in_group = [
                    f for f in selected_factors if f in factors_in_group
                ]

                # 如果互斥组中选择了多个，发出警告
                if len(selected_in_group) > 1:
                    warnings.append({
                        "group_id": group_id,
                        "description": group["description"],
                        "conflicts": selected_in_group,
                        "message": f"{','.join(selected_in_group)}不能同时适用，请选择其中一个"
                    })

        return warnings

    def get_probation_rules(self, crime_id: str) -> Optional[Dict]:
        """
        获取缓刑适用规则

        Args:
            crime_id: 罪名ID

        Returns:
            缓刑规则字典
        """
        if crime_id in self.crimes:
            return self.crimes[crime_id].get("probation_rules")
        return None

    def get_fine_rules(self, crime_id: str) -> Optional[Dict]:
        """
        获取罚金规则

        Args:
            crime_id: 罪名ID

        Returns:
            罚金规则字典
        """
        if crime_id in self.crimes:
            return self.crimes[crime_id].get("fine_rules")
        return None

    def search_crimes(self, keyword: str) -> List[Dict]:
        """
        搜索罪名

        Args:
            keyword: 搜索关键词（罪名名称或ID）

        Returns:
            匹配的罪名列表
        """
        keyword = keyword.lower()
        results = []

        for crime_id, crime in self.crimes.items():
            # 搜索罪名ID
            if keyword in crime_id.lower():
                results.append({
                    "id": crime_id,
                    "name": crime["meta"]["crime_name"],
                    "category": crime["meta"]["category"]
                })
                continue

            # 搜索罪名名称
            crime_name = crime["meta"]["crime_name"]
            if keyword in crime_name.lower():
                results.append({
                    "id": crime_id,
                    "name": crime_name,
                    "category": crime["meta"]["category"]
                })

        return results


# 全局单例
_registry_instance = None


def get_registry() -> CrimeRegistry:
    """获取罪名注册中心单例"""
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = CrimeRegistry()
    return _registry_instance
