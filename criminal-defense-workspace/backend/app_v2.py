# -*- coding: utf-8 -*-
"""
刑事辩护工作站 - 后端主程序 v2.0
作者：王吉成律师团队
技术栈：FastAPI + Python
新增功能：支持多罪名量刑计算
"""

import sys
import io

# 设置 UTF-8 编码输出（解决 Windows 控制台编码问题）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Union
from datetime import datetime, timedelta
import json

# 导入罪名注册中心
from services.crime_registry import get_registry

app = FastAPI(
    title="刑事辩护工作站 API v2.0",
    description="为刑事辩护律师提供多罪名量刑计算、期限计算、文书生成等工具",
    version="2.0.0"
)

# 配置 CORS，允许本地前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化罪名注册中心
registry = get_registry()


# ==================== 数据模型 ====================

class SentencingRequest(BaseModel):
    """通用量刑请求模型"""
    crime_id: str = Field(..., description="罪名ID（如 theft, dangerous_driving）")
    case_data: Dict = Field(..., description="案件数据")
    province: str = "江西省"

    class Config:
        json_schema_extra = {
            "example": {
                "crime_id": "theft",
                "case_data": {
                    "crime_amount": 15000,
                    "special_circumstances": [],
                    "mitigating_factors": [
                        {"id": "surrender", "subtype": "surrender_after_detected"},
                        {"id": "plea_guilty", "subtype": "plea_guilty_early"}
                    ],
                    "aggravating_factors": []
                },
                "province": "江西省"
            }
        }


class TheftSentencingRequest(BaseModel):
    """盗窃罪量刑请求模型（兼容旧版）"""
    crime_amount: float
    has_surrender: bool = False
    has_merit: bool = False
    has_returned_goods: bool = False
    has_confessed: bool = False
    has_forgiveness: bool = False
    is_recidivist: bool = False
    province: str = "江西省"


class SentencingResult(BaseModel):
    """量刑结果模型"""
    crime_name: str  # 罪名
    base_sentence: str  # 基准刑期
    adjusted_sentence: str  # 调整后刑期
    fine_range: str  # 罚金范围
    probation_possibility: str  # 缓刑适用可能性
    legal_basis: List[str]  # 法律依据
    calculation_process: str  # 计算过程说明
    # 新增字段（v4.0两步法）
    alternative_sentences: Optional[str] = None  # 备选宣告刑方案（JSON字符串）
    sentencing_warnings: Optional[List[str]] = None  # 宣告刑确定警告信息
    legal_min_max: Optional[str] = None  # 法定刑幅度说明


class DetentionDateRequest(BaseModel):
    """拘留期限计算请求模型"""
    detention_date: str
    case_type: str = "普通犯罪"


# ==================== 量刑计算服务 ====================

def calculate_sentencing_v2(request: SentencingRequest) -> SentencingResult:
    """
    通用量刑计算 v2.0

    支持多种罪名的量刑计算
    """
    # 获取罪名配置
    crime_config = registry.get_crime_by_id(request.crime_id)
    if not crime_config:
        raise HTTPException(status_code=404, detail=f"未找到罪名: {request.crime_id}")

    crime_name = crime_config["meta"]["crime_name"]

    # 根据不同罪名调用不同的计算逻辑
    if request.crime_id == "theft":
        return calculate_theft_v2(request, crime_config)
    elif request.crime_id == "dangerous_driving":
        return calculate_dangerous_driving(request, crime_config)
    elif request.crime_id == "fraud":
        return calculate_fraud(request, crime_config)
    elif request.crime_id == "intentional_injury":
        return calculate_intentional_injury(request, crime_config)
    elif request.crime_id == "traffic_offense":
        return calculate_traffic_offense(request, crime_config)
    elif request.crime_id == "robbery":
        return calculate_robbery(request, crime_config)
    elif request.crime_id == "extortion":
        return calculate_extortion(request, crime_config)
    elif request.crime_id == "unlawful_detention":
        return calculate_unlawful_detention(request, crime_config)
    elif request.crime_id == "affray":
        return calculate_affray(request, crime_config)
    elif request.crime_id == "drug_trafficking":
        return calculate_drug_trafficking(request, crime_config)
    elif request.crime_id == "sheltering_drug_users":
        return calculate_sheltering_drug_users(request, crime_config)
    elif request.crime_id == "gathering_affray":
        return calculate_gathering_affray(request, crime_config)
    elif request.crime_id == "snatch":
        return calculate_snatch(request, crime_config)
    elif request.crime_id == "illegal_deposit":
        return calculate_illegal_deposit(request, crime_config)
    elif request.crime_id == "fundraising_fraud":
        return calculate_fundraising_fraud(request, crime_config)
    elif request.crime_id == "embezzlement":
        return calculate_embezzlement(request, crime_config)
    elif request.crime_id == "conceal_gains":
        return calculate_conceal_gains(request, crime_config)
    elif request.crime_id == "illegal_drug_possession":
        return calculate_illegal_drug_possession(request, crime_config)
    elif request.crime_id == "obstructing_public_service":
        return calculate_obstructing_public_service(request, crime_config)
    elif request.crime_id == "rape":
        return calculate_rape(request, crime_config)
    elif request.crime_id == "credit_card_fraud":
        return calculate_credit_card_fraud(request, crime_config)
    elif request.crime_id == "contract_fraud":
        return calculate_contract_fraud(request, crime_config)
    elif request.crime_id == "soliciting_prostitution":
        return calculate_soliciting_prostitution(request, crime_config)
    else:
        raise HTTPException(status_code=501, detail=f"罪名 {crime_name} 的计算逻辑尚未实现")


def calculate_theft_v2(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算盗窃罪量刑（v2版本）"""
    case_data = request.case_data
    amount = case_data.get("crime_amount", 0)

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_sentence_min, base_sentence_max = 0, 0
    base_sentence_desc = ""

    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            # 最高档次
            if amount >= min_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break
        else:
            # 中间档次
            if min_amount <= amount < max_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break

    # 取中间值作为基准刑
    base_sentence = (base_sentence_min + base_sentence_max) // 2
    calculation_steps.append(f"涉案金额 {amount} 元，{base_sentence_desc}，基准刑：{base_sentence}个月")

    # 第二步：使用两步法处理量刑情节
    factor_result = _process_factors_v2(case_data, crime_config, legal_basis)
    type1_multiplier = factor_result['type1_multiplier']
    type2_adjustment = factor_result['type2_adjustment']

    # 添加计算步骤
    if factor_result['calculation_details']:
        calculation_steps.extend(factor_result['calculation_details'])

    # 显示第一类情节调节后的刑期
    after_type1_months = int(base_sentence * type1_multiplier)
    calculation_steps.append(f"【第一类情节调节后】{after_type1_months}个月")

    # 显示第二类情节调节后的刑期
    # type2_adjustment: 从轻情节为负数，从重情节为正数
    final_sentence_months = int(base_sentence * type1_multiplier * (1 + type2_adjustment))
    calculation_steps.append(f"【第二类情节调节后】{final_sentence_months}个月")

    # 确定宣告刑（使用新的智能确定逻辑）
    type1_factors = case_data.get("type1_factors", [])
    type2_factors = case_data.get("type2_factors", [])

    sentence_determination = _determine_final_sentence_v2(
        base_months=base_sentence,
        adjusted_months=final_sentence_months,
        crime_config=crime_config,
        type1_factors=type1_factors,
        type2_factors=type2_factors,
        calculation_steps=calculation_steps
    )

    primary_sentence = sentence_determination['primary']
    alternatives = sentence_determination['alternatives']
    reasoning = sentence_determination['reasoning']
    warnings = sentence_determination['warnings']
    legal_min = sentence_determination['legal_min']
    legal_max = sentence_determination['legal_max']

    # 添加宣告刑确定理由
    calculation_steps.append("")
    calculation_steps.append("【宣告刑确定】")
    for reason in reasoning:
        calculation_steps.append(f"• {reason}")

    # 添加警告信息
    if warnings:
        calculation_steps.append("")
        calculation_steps.append("⚠️ 重要提示：")
        for warning in warnings:
            calculation_steps.append(f"  {warning}")

    # 添加备选方案
    if alternatives:
        calculation_steps.append("")
        calculation_steps.append("【备选宣告刑方案】")
        for alt in alternatives:
            calculation_steps.append(f"• {alt['name']}：{alt['description']}")
            calculation_steps.append(f"  建议刑期：{alt['months']}个月")

    # 格式化主推荐方案的刑期
    if primary_sentence < 6:
        adjusted_sentence = "拘役或管制"
    elif primary_sentence < 12:
        adjusted_sentence = f"{primary_sentence}个月有期徒刑"
    else:
        years = primary_sentence // 12
        months = primary_sentence % 12
        if months == 0:
            adjusted_sentence = f"{years}年有期徒刑"
        else:
            adjusted_sentence = f"{years}年{months}个月有期徒刑"

    calculation_steps.append(f"【最终宣告刑】{adjusted_sentence}")

    # 构建备选方案JSON
    import json
    alternative_sentences_json = json.dumps({
        'primary': {
            'months': primary_sentence,
            'sentence': adjusted_sentence,
            'description': '主推荐方案'
        },
        'alternatives': alternatives,
        'legal_range': f"{legal_min}-{legal_max}个月"
    }, ensure_ascii=False)

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    combined_fine = fine_rules.get("combined_fine", {})
    fine_ranges = combined_fine.get("ranges", [])

    fine_range = "根据刑期依法判处罚金"
    for fine_range_config in fine_ranges:
        if fine_range_config["sentence_range_min"] <= final_sentence_months <= fine_range_config["sentence_range_max"]:
            fine_min = fine_range_config["fine_min"]
            fine_max = fine_range_config["fine_max"]
            fine_range = f"并处{fine_min}元至{fine_max}元罚金"
            break

    # 判断缓刑
    probation_rules = crime_config.get("probation_rules", {})
    may_apply = probation_rules.get("may_apply", [])
    never_apply = probation_rules.get("never_apply", [])

    # 简单判断（实际逻辑更复杂）
    probation_possibility = "✅ 可以适用缓刑"
    if type2_adjustment > 0:  # 有从重情节
        probation_possibility = "⚠️ 慎重适用缓刑"
    if final_sentence_months > 36:
        probation_possibility = "❌ 不适用缓刑（刑期超过3年）"

    # 构建计算过程
    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_sentence}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process,
        alternative_sentences=alternative_sentences_json,
        sentencing_warnings=warnings if warnings else None,
        legal_min_max=f"{legal_min}-{legal_max}个月"
    )


def calculate_dangerous_driving(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算危险驾驶罪量刑"""
    case_data = request.case_data
    alcohol_content = case_data.get("alcohol_content", 0)  # 血液酒精含量

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentence_calculation = crime_config.get("sentence_calculation", {})
    alcohol_based = sentence_calculation.get("alcohol_based", [])

    base_months = 2  # 默认2个月
    for level in alcohol_based:
        level_range = level["level"].split("-")
        if len(level_range) == 2:
            min_val, max_val = int(level_range[0]), int(level_range[1])
            if min_val <= alcohol_content < max_val:
                base_months = level["base_months"]
                calculation_steps.append(f"酒精含量 {alcohol_content}mg/100ml，{level['description']}")
                break

    calculation_steps.append(f"基准刑：拘役{base_months}个月")

    # 第二步：调节基准刑
    adjustment_rate = 0.0
    reduction_details = []

    # 从重情节
    for factor in case_data.get("aggravating_factors", []):
        factor_id = factor.get("id")
        for aggravating in crime_config.get("aggravating_factors", []):
            if aggravating["id"] == factor_id:
                rate = aggravating.get("recommended", 0)
                adjustment_rate -= rate
                reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                legal_basis.append(aggravating.get("legal_basis", ""))
                break

    # 从轻情节
    for factor in case_data.get("mitigating_factors", []):
        factor_id = factor.get("id")
        for mitigating in crime_config.get("mitigating_factors", []):
            if mitigating["id"] == factor_id:
                rate = mitigating.get("recommended", 0)
                adjustment_rate += rate
                reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                legal_basis.append(mitigating.get("legal_basis", ""))
                break

    if reduction_details:
        calculation_steps.append("【量刑情节调节】")
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")

    # 第三步：确定宣告刑
    final_months = max(1, min(6, int(base_months * (1 + adjustment_rate))))
    adjusted_sentence = f"拘役{final_months}个月"
    calculation_steps.append(f"【宣告刑】{adjusted_sentence}")

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    combined_fine = fine_rules.get("combined_fine", {})
    fine_ranges = combined_fine.get("ranges", [])

    fine_range = "并处罚金"
    for fine_range_config in fine_ranges:
        if fine_range_config["sentence_range_min"] <= final_months <= fine_range_config["sentence_range_max"]:
            fine_min = fine_range_config["fine_min"]
            fine_max = fine_range_config["fine_max"]
            fine_range = f"并处{fine_min}元至{fine_max}元罚金"
            break

    # 判断缓刑
    probation_possibility = "⚠️ 根据具体情节判断"
    if alcohol_content >= 250:
        probation_possibility = "❌ 一般不适用缓刑（酒精含量≥250）"
    elif alcohol_content < 120 and not case_data.get("aggravating_factors"):
        probation_possibility = "✅ 可以适用缓刑"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"拘役{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_fraud(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算诈骗罪量刑"""
    case_data = request.case_data
    amount = case_data.get("crime_amount", 0)
    is_telecom = case_data.get("is_telecom_fraud", False)  # 是否电信诈骗

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 判断诈骗类型
    fraud_type = "电信网络诈骗" if is_telecom else "一般诈骗"
    calculation_steps.append(f"【犯罪类型】{fraud_type}")

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_sentence_min, base_sentence_max = 0, 0
    base_sentence_desc = ""

    # 根据是否电信诈骗使用不同的数额标准
    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            # 最高档次
            if amount >= min_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break
        else:
            # 中间档次
            if min_amount <= amount < max_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break

    # 取中间值作为基准刑
    base_sentence = (base_sentence_min + base_sentence_max) // 2
    calculation_steps.append(f"【第一步】确定基准刑")
    calculation_steps.append(f"涉案金额 {amount} 元，{base_sentence_desc}")
    calculation_steps.append(f"基准刑：约{base_sentence}个月")

    # 第二步：调节基准刑
    mitigation_rate = 0.0
    aggravating_rate = 0.0
    reduction_details = []

    # 处理从轻情节
    for factor in case_data.get("mitigating_factors", []):
        factor_id = factor.get("id")
        subtype = factor.get("subtype")

        # 从通用情节中查找
        common_factors = registry.get_common_factors()
        if common_factors:
            for mitigating in common_factors.get("mitigating_factors", []):
                if mitigating["id"] == factor_id:
                    if mitigating.get("has_subtypes"):
                        # 有子类型
                        for subtype_data in mitigating.get("subtypes", []):
                            if subtype_data["id"] == subtype:
                                rate = abs(subtype_data.get("recommended", 0))
                                mitigation_rate += rate
                                reduction_details.append(f"{mitigating['name']}（{subtype_data['name']}）：-{rate*100:.0f}%")
                                legal_basis.append(subtype_data.get("legal_basis", ""))
                                break
                    else:
                        # 无子类型
                        rate = abs(mitigating.get("recommended", 0))
                        mitigation_rate += rate
                        reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                        legal_basis.append(mitigating.get("legal_basis", ""))
                    break

    # 处理从重情节
    for factor in case_data.get("aggravating_factors", []):
        factor_id = factor.get("id")
        subtype = factor.get("subtype")

        # 先从罪名特定情节中查找
        crime_found = False
        for aggravating in crime_config.get("aggravating_factors", []):
            if aggravating["id"] == factor_id:
                if aggravating.get("has_subtypes"):
                    # 有子类型（如电信诈骗12种情形）
                    for subtype_data in aggravating.get("subtypes", []):
                        if subtype_data["id"] == subtype:
                            rate = subtype_data.get("recommended", 0)
                            aggravating_rate += rate
                            reduction_details.append(f"{aggravating['name']}（{subtype_data['name']}）：+{rate*100:.0f}%")
                            legal_basis.append(subtype_data.get("legal_basis", ""))
                            crime_found = True
                            break
                else:
                    rate = aggravating.get("recommended", 0)
                    aggravating_rate += rate
                    reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                    legal_basis.append(aggravating.get("legal_basis", ""))
                    crime_found = True
                break

        # 如果罪名特定没找到，从通用情节中查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for aggravating in common_factors.get("aggravating_factors", []):
                    if aggravating["id"] == factor_id:
                        rate = aggravating.get("recommended", 0)
                        aggravating_rate += rate
                        reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                        legal_basis.append(aggravating.get("legal_basis", ""))
                        break

    # 总减刑比例
    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_sentence * (1 - total_reduction))

    # 格式化刑期
    if final_sentence_months < 6:
        adjusted_sentence = "拘役或管制"
    elif final_sentence_months < 12:
        adjusted_sentence = f"{final_sentence_months}个月有期徒刑"
    else:
        years = final_sentence_months // 12
        months = final_sentence_months % 12
        if months == 0:
            adjusted_sentence = f"{years}年有期徒刑"
        else:
            adjusted_sentence = f"{years}年{months}个月有期徒刑"

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    combined_fine = fine_rules.get("combined_fine", {})
    fine_ranges = combined_fine.get("ranges", [])

    fine_range = "根据刑期依法判处罚金"
    for fine_range_config in fine_ranges:
        if fine_range_config["sentence_range_min"] <= final_sentence_months <= fine_range_config["sentence_range_max"]:
            fine_min = fine_range_config["fine_min"]
            fine_max = fine_range_config["fine_max"]
            fine_range = f"并处{fine_min}元至{fine_max}元罚金"
            break

    # 判断缓刑
    probation_rules = crime_config.get("probation_rules", {})
    never_apply = probation_rules.get("never_apply", [])

    probation_possibility = "⚠️ 根据具体情节判断"
    if total_reduction < 0:  # 有从重情节
        probation_possibility = "⚠️ 慎重适用缓刑"
    if final_sentence_months > 36:
        probation_possibility = "❌ 不适用缓刑（刑期超过3年）"
    if is_telecom:
        probation_possibility = "⚠️ 电信诈骗从严把握缓刑适用"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_sentence}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_intentional_injury(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算故意伤害罪量刑"""
    case_data = request.case_data
    injury_level = case_data.get("injury_level", "minor_injury")  # 伤情等级
    disability_level = case_data.get("disability_level", None)  # 伤残等级

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 6  # 默认轻伤6个月
    injury_desc = ""

    for range_config in sentencing_ranges:
        if range_config["level_code"] == injury_level:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            injury_desc = range_config["description"]
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"伤情：{injury_desc}")
            break

    # 根据具体计算规则调整
    sentence_calculation = crime_config.get("sentence_calculation", {})
    if injury_level == "minor_injury" and "minor_injury" in sentence_calculation:
        base_months = sentence_calculation["minor_injury"]["base_months"]
    elif injury_level == "serious_injury" and "serious_injury" in sentence_calculation:
        base_months = sentence_calculation["serious_injury"]["base_months"]

    calculation_steps.append(f"基准刑：约{base_months}个月")

    # 第二步：特殊情形增加刑期（伤残等级）
    additional_months = 0
    if disability_level:
        # 六级至三级：每级+6-12个月
        # 超过三级：每级+24-36个月
        level_num = int(disability_level.replace("level_", ""))
        if level_num >= 3 and level_num <= 6:
            additional_months = 9  # 取中间值
            calculation_steps.append(f"【特殊情形】六级至三级残疾：增加约9个月")
        elif level_num < 3:
            additional_months = 30  # 取中间值
            calculation_steps.append(f"【特殊情形】超过三级残疾：增加约30个月")

    base_months += additional_months

    # 第三步：调节基准刑
    mitigation_rate = 0.0
    aggravating_rate = 0.0
    reduction_details = []

    # 处理从轻情节
    for factor in case_data.get("mitigating_factors", []):
        factor_id = factor.get("id")
        subtype = factor.get("subtype")

        # 先从罪名特定情节查找
        crime_found = False
        for mitigating in crime_config.get("mitigating_factors", []):
            if mitigating["id"] == factor_id:
                rate = mitigating.get("recommended", 0)
                mitigation_rate += rate
                reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                legal_basis.append(mitigating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for mitigating in common_factors.get("mitigating_factors", []):
                    if mitigating["id"] == factor_id:
                        if mitigating.get("has_subtypes"):
                            for subtype_data in mitigating.get("subtypes", []):
                                if subtype_data["id"] == subtype:
                                    rate = abs(subtype_data.get("recommended", 0))
                                    mitigation_rate += rate
                                    reduction_details.append(f"{mitigating['name']}（{subtype_data['name']}）：-{rate*100:.0f}%")
                                    legal_basis.append(subtype_data.get("legal_basis", ""))
                                    break
                        else:
                            rate = abs(mitigating.get("recommended", 0))
                            mitigation_rate += rate
                            reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                            legal_basis.append(mitigating.get("legal_basis", ""))
                        break

    # 处理从重情节
    for factor in case_data.get("aggravating_factors", []):
        factor_id = factor.get("id")

        # 先从罪名特定情节查找
        crime_found = False
        for aggravating in crime_config.get("aggravating_factors", []):
            if aggravating["id"] == factor_id:
                rate = aggravating.get("recommended", 0)
                aggravating_rate += rate
                reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                legal_basis.append(aggravating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for aggravating in common_factors.get("aggravating_factors", []):
                    if aggravating["id"] == factor_id:
                        rate = aggravating.get("recommended", 0)
                        aggravating_rate += rate
                        reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                        legal_basis.append(aggravating.get("legal_basis", ""))
                        break

    # 总减刑比例
    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第四步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))

    # 格式化刑期
    if final_sentence_months < 6:
        adjusted_sentence = "拘役或管制"
    elif final_sentence_months < 12:
        adjusted_sentence = f"{final_sentence_months}个月有期徒刑"
    else:
        years = final_sentence_months // 12
        months = final_sentence_months % 12
        if months == 0:
            adjusted_sentence = f"{years}年有期徒刑"
        else:
            adjusted_sentence = f"{years}年{months}个月有期徒刑"

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    fine_range = fine_rules.get("single_fine", {}).get("description", "可以单处罚金")

    # 判断缓刑
    probation_rules = crime_config.get("probation_rules", {})
    may_apply = probation_rules.get("may_apply", [])
    never_apply = probation_rules.get("never_apply", [])

    probation_possibility = "⚠️ 根据具体情节判断"
    if total_reduction >= 0 and final_sentence_months <= 36:
        probation_possibility = "✅ 可以适用缓刑"
    elif final_sentence_months > 36:
        probation_possibility = "❌ 不适用缓刑（刑期超过3年）"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_traffic_offense(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算交通肇事罪量刑"""
    case_data = request.case_data
    has_escape = case_data.get("has_escape", False)  # 是否逃逸
    death_caused_by_escape = case_data.get("death_caused_by_escape", False)  # 是否因逃逸致人死亡

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 12  # 默认

    if death_caused_by_escape:
        # 因逃逸致人死亡：7-10年
        level_code = "death_caused_by_escape"
    elif has_escape:
        # 逃逸：3-5年
        level_code = "hit_and_run"
    else:
        # 基本刑：0-2年
        level_code = "basic"

    for range_config in sentencing_ranges:
        if range_config["level_code"] == level_code:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：特殊情形增加刑期
    additional_months = 0
    death_count = case_data.get("death_count", 0)
    serious_injury_count = case_data.get("serious_injury_count", 0)

    special_circumstances = crime_config.get("special_circumstances", [])
    for circumstance in special_circumstances:
        if circumstance["id"] == "death_count" and death_count > 1:
            # 每增加死亡一人：+12-18个月
            additional_months += (death_count - 1) * 15
            calculation_steps.append(f"【特殊情形】死亡{death_count}人，增加约{(death_count - 1) * 15}个月")
        elif circumstance["id"] == "serious_injury_count" and serious_injury_count > 3:
            # 每增加重伤一人：+6-12个月
            additional_months += (serious_injury_count - 3) * 9
            calculation_steps.append(f"【特殊情形】重伤{serious_injury_count}人，增加约{(serious_injury_count - 3) * 9}个月")

    base_months += additional_months

    # 第三步：调节基准刑
    mitigation_rate = 0.0
    aggravating_rate = 0.0
    reduction_details = []

    # 处理从轻情节
    for factor in case_data.get("mitigating_factors", []):
        factor_id = factor.get("id")

        # 先从罪名特定情节查找
        crime_found = False
        for mitigating in crime_config.get("mitigating_factors", []):
            if mitigating["id"] == factor_id:
                rate = mitigating.get("recommended", 0)
                mitigation_rate += rate
                reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                legal_basis.append(mitigating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for mitigating in common_factors.get("mitigating_factors", []):
                    if mitigating["id"] == factor_id:
                        if mitigating.get("has_subtypes"):
                            for subtype_data in mitigating.get("subtypes", []):
                                if subtype_data["id"] == factor.get("subtype"):
                                    rate = abs(subtype_data.get("recommended", 0))
                                    mitigation_rate += rate
                                    reduction_details.append(f"{mitigating['name']}（{subtype_data['name']}）：-{rate*100:.0f}%")
                                    legal_basis.append(subtype_data.get("legal_basis", ""))
                                    break
                        else:
                            rate = abs(mitigating.get("recommended", 0))
                            mitigation_rate += rate
                            reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                            legal_basis.append(mitigating.get("legal_basis", ""))
                        break

    # 处理从重情节
    for factor in case_data.get("aggravating_factors", []):
        factor_id = factor.get("id")

        # 先从罪名特定情节查找
        crime_found = False
        for aggravating in crime_config.get("aggravating_factors", []):
            if aggravating["id"] == factor_id:
                rate = aggravating.get("recommended", 0)
                aggravating_rate += rate
                reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                legal_basis.append(aggravating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for aggravating in common_factors.get("aggravating_factors", []):
                    if aggravating["id"] == factor_id:
                        rate = aggravating.get("recommended", 0)
                        aggravating_rate += rate
                        reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                        legal_basis.append(aggravating.get("legal_basis", ""))
                        break

    # 总减刑比例
    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第四步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))

    # 格式化刑期
    if final_sentence_months < 6:
        adjusted_sentence = "拘役或管制"
    elif final_sentence_months < 12:
        adjusted_sentence = f"{final_sentence_months}个月有期徒刑"
    else:
        years = final_sentence_months // 12
        months = final_sentence_months % 12
        if months == 0:
            adjusted_sentence = f"{years}年有期徒刑"
        else:
            adjusted_sentence = f"{years}年{months}个月有期徒刑"

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    fine_range = fine_rules.get("single_fine", {}).get("description", "可以单处罚金")

    # 判断缓刑
    probation_rules = crime_config.get("probation_rules", {})
    never_apply = probation_rules.get("never_apply", [])

    probation_possibility = "⚠️ 根据具体情节判断"
    if has_escape:
        probation_possibility = "❌ 不适用缓刑（肇事后逃逸）"
    elif death_caused_by_escape:
        probation_possibility = "❌ 不适用缓刑（因逃逸致人死亡）"
    elif total_reduction >= 0 and final_sentence_months <= 36:
        probation_possibility = "✅ 可以适用缓刑"
    elif final_sentence_months > 36:
        probation_possibility = "❌ 不适用缓刑（刑期超过3年）"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_robbery(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算抢劫罪量刑"""
    case_data = request.case_data
    is_aggravated = case_data.get("is_aggravated", False)  # 是否8种加重情形之一

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 48  # 默认基本刑3-6年

    if is_aggravated:
        level_code = "aggravated"
    else:
        level_code = "basic"

    for range_config in sentencing_ranges:
        if range_config["level_code"] == level_code:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：特殊情形增加刑期
    additional_months = 0
    robbery_count = case_data.get("robbery_count", 0)
    robbery_amount = case_data.get("robbery_amount", 0)

    special_circumstances = crime_config.get("special_circumstances", [])
    for circumstance in special_circumstances:
        if circumstance["id"] == "robbery_count" and robbery_count > 1:
            # 每增加一次：+12-24个月
            additional_months += (robbery_count - 1) * 18
            calculation_steps.append(f"【特殊情形】抢劫{robbery_count}次，增加约{(robbery_count - 1) * 18}个月")
        elif circumstance["id"] == "robbery_amount" and robbery_amount > 1000:
            # 每满1000元或增加1000元：+1个月
            amount_months = robbery_amount // 1000
            additional_months += amount_months
            calculation_steps.append(f"【特殊情形】抢劫金额{robbery_amount}元，增加约{amount_months}个月")

    base_months += additional_months

    # 第三步：调节基准刑
    mitigation_rate = 0.0
    aggravating_rate = 0.0
    reduction_details = []

    # 处理从轻情节
    for factor in case_data.get("mitigating_factors", []):
        factor_id = factor.get("id")

        # 先从罪名特定情节查找
        crime_found = False
        for mitigating in crime_config.get("mitigating_factors", []):
            if mitigating["id"] == factor_id:
                rate = mitigating.get("recommended", 0)
                mitigation_rate += rate
                reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                legal_basis.append(mitigating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for mitigating in common_factors.get("mitigating_factors", []):
                    if mitigating["id"] == factor_id:
                        if mitigating.get("has_subtypes"):
                            for subtype_data in mitigating.get("subtypes", []):
                                if subtype_data["id"] == factor.get("subtype"):
                                    rate = abs(subtype_data.get("recommended", 0))
                                    mitigation_rate += rate
                                    reduction_details.append(f"{mitigating['name']}（{subtype_data['name']}）：-{rate*100:.0f}%")
                                    legal_basis.append(subtype_data.get("legal_basis", ""))
                                    break
                        else:
                            rate = abs(mitigating.get("recommended", 0))
                            mitigation_rate += rate
                            reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                            legal_basis.append(mitigating.get("legal_basis", ""))
                        break

    # 处理从重情节
    for factor in case_data.get("aggravating_factors", []):
        factor_id = factor.get("id")

        # 先从罪名特定情节查找
        crime_found = False
        for aggravating in crime_config.get("aggravating_factors", []):
            if aggravating["id"] == factor_id:
                rate = aggravating.get("recommended", 0)
                aggravating_rate += rate
                reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                legal_basis.append(aggravating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for aggravating in common_factors.get("aggravating_factors", []):
                    if aggravating["id"] == factor_id:
                        rate = aggravating.get("recommended", 0)
                        aggravating_rate += rate
                        reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                        legal_basis.append(aggravating.get("legal_basis", ""))
                        break

    # 总减刑比例
    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第四步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))

    # 格式化刑期
    if final_sentence_months < 12:
        adjusted_sentence = f"{final_sentence_months}个月有期徒刑"
    else:
        years = final_sentence_months // 12
        months = final_sentence_months % 12
        if months == 0:
            adjusted_sentence = f"{years}年有期徒刑"
        else:
            adjusted_sentence = f"{years}年{months}个月有期徒刑"

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    combined_fine = fine_rules.get("combined_fine", {})
    fine_ranges = combined_fine.get("ranges", [])

    fine_range = "依法判处罚金"
    for fine_range_config in fine_ranges:
        if fine_range_config["sentence_range_min"] <= final_sentence_months <= fine_range_config["sentence_range_max"]:
            fine_min = fine_range_config["fine_min"]
            fine_max = fine_range_config["fine_max"]
            fine_range = f"并处{fine_min}元至{fine_max}元罚金"
            break

    # 判断缓刑
    probation_rules = crime_config.get("probation_rules", {})
    never_apply = probation_rules.get("never_apply", [])

    probation_possibility = "⚠️ 根据具体情节判断"
    if is_aggravated:
        probation_possibility = "❌ 不适用缓刑（8种加重情形）"
    elif final_sentence_months > 36:
        probation_possibility = "❌ 不适用缓刑（刑期超过3年）"
    elif total_reduction >= 0:
        probation_possibility = "✅ 可以适用缓刑"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_extortion(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算敲诈勒索罪量刑"""
    case_data = request.case_data
    amount = case_data.get("crime_amount", 0)

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_sentence_min, base_sentence_max = 0, 0
    base_sentence_desc = ""

    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            # 最高档次
            if amount >= min_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break
        else:
            # 中间档次
            if min_amount <= amount < max_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break

    # 取中间值作为基准刑
    base_sentence = (base_sentence_min + base_sentence_max) // 2
    calculation_steps.append(f"【第一步】确定基准刑")
    calculation_steps.append(f"涉案金额 {amount} 元，{base_sentence_desc}")
    calculation_steps.append(f"基准刑：约{base_sentence}个月")

    # 第二步：调节基准刑
    mitigation_rate = 0.0
    aggravating_rate = 0.0
    reduction_details = []

    # 处理从轻情节
    for factor in case_data.get("mitigating_factors", []):
        factor_id = factor.get("id")
        subtype = factor.get("subtype")

        # 先从罪名特定情节查找
        crime_found = False
        for mitigating in crime_config.get("mitigating_factors", []):
            if mitigating["id"] == factor_id:
                rate = mitigating.get("recommended", 0)
                mitigation_rate += rate
                reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                legal_basis.append(mitigating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for mitigating in common_factors.get("mitigating_factors", []):
                    if mitigating["id"] == factor_id:
                        if mitigating.get("has_subtypes"):
                            for subtype_data in mitigating.get("subtypes", []):
                                if subtype_data["id"] == subtype:
                                    rate = abs(subtype_data.get("recommended", 0))
                                    mitigation_rate += rate
                                    reduction_details.append(f"{mitigating['name']}（{subtype_data['name']}）：-{rate*100:.0f}%")
                                    legal_basis.append(subtype_data.get("legal_basis", ""))
                                    break
                        else:
                            rate = abs(mitigating.get("recommended", 0))
                            mitigation_rate += rate
                            reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                            legal_basis.append(mitigating.get("legal_basis", ""))
                        break

    # 处理从重情节
    for factor in case_data.get("aggravating_factors", []):
        factor_id = factor.get("id")

        # 先从罪名特定情节查找
        crime_found = False
        for aggravating in crime_config.get("aggravating_factors", []):
            if aggravating["id"] == factor_id:
                rate = aggravating.get("recommended", 0)
                aggravating_rate += rate
                reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                legal_basis.append(aggravating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for aggravating in common_factors.get("aggravating_factors", []):
                    if aggravating["id"] == factor_id:
                        rate = aggravating.get("recommended", 0)
                        aggravating_rate += rate
                        reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                        legal_basis.append(aggravating.get("legal_basis", ""))
                        break

    # 总减刑比例
    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_sentence * (1 - total_reduction))

    # 格式化刑期
    if final_sentence_months < 6:
        adjusted_sentence = "拘役或管制"
    elif final_sentence_months < 12:
        adjusted_sentence = f"{final_sentence_months}个月有期徒刑"
    else:
        years = final_sentence_months // 12
        months = final_sentence_months % 12
        if months == 0:
            adjusted_sentence = f"{years}年有期徒刑"
        else:
            adjusted_sentence = f"{years}年{months}个月有期徒刑"

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    combined_fine = fine_rules.get("combined_fine", {})
    fine_ranges = combined_fine.get("ranges", [])

    fine_range = "根据刑期依法判处罚金"
    for fine_range_config in fine_ranges:
        if fine_range_config["sentence_range_min"] <= final_sentence_months <= fine_range_config["sentence_range_max"]:
            fine_min = fine_range_config["fine_min"]
            fine_max = fine_range_config["fine_max"]
            fine_range = f"并处{fine_min}元至{fine_max}元罚金"
            break

    # 判断缓刑
    probation_rules = crime_config.get("probation_rules", {})
    may_apply = probation_rules.get("may_apply", [])
    never_apply = probation_rules.get("never_apply", [])

    probation_possibility = "⚠️ 根据具体情节判断"
    if total_reduction >= 0 and final_sentence_months <= 36:
        probation_possibility = "✅ 可以适用缓刑"
    elif final_sentence_months > 36:
        probation_possibility = "❌ 不适用缓刑（刑期超过3年）"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_sentence}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_unlawful_detention(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算非法拘禁罪量刑"""
    case_data = request.case_data
    detention_level = case_data.get("detention_level", "basic")  # 基本刑/致人重伤/致人死亡

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 6  # 默认

    for range_config in sentencing_ranges:
        if range_config["level_code"] == detention_level:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    fine_range = fine_rules.get("combined_fine", {}).get("description", "一般不并处罚金")

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_affray(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算寻衅滋事罪量刑"""
    case_data = request.case_data
    is_serious = case_data.get("is_serious_disorder", False)  # 是否严重破坏社会秩序

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 12  # 默认

    level_code = "serious_disorder" if is_serious else "basic"

    for range_config in sentencing_ranges:
        if range_config["level_code"] == level_code:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_drug_trafficking(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算贩卖毒品罪量刑"""
    case_data = request.case_data
    drug_amount = case_data.get("drug_amount", 0)  # 毒品数量（克）

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 12  # 默认

    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            if drug_amount >= min_amount:
                base_months = range_config["sentence_min"]
                calculation_steps.append(f"【第一步】确定基准刑")
                calculation_steps.append(f"毒品数量 {drug_amount} 克，{range_config['description']}")
                break
        else:
            if min_amount <= drug_amount < max_amount:
                base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
                calculation_steps.append(f"【第一步】确定基准刑")
                calculation_steps.append(f"毒品数量 {drug_amount} 克，{range_config['description']}")
                break

    calculation_steps.append(f"基准刑：约{base_months}个月")

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑（毒品犯罪从严）
    probation_possibility = "⚠️ 毒品犯罪从严把握缓刑适用"
    if drug_amount >= 50:
        probation_possibility = "❌ 不适用缓刑（毒品数量大）"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_sheltering_drug_users(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算容留他人吸毒罪量刑"""
    case_data = request.case_data
    is_serious = case_data.get("is_serious", False)  # 是否情节严重

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 6  # 默认

    level_code = "serious" if is_serious else "basic"

    for range_config in sentencing_ranges:
        if range_config["level_code"] == level_code:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_gathering_affray(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算聚众斗殴罪量刑"""
    case_data = request.case_data
    is_aggravated = case_data.get("is_aggravated", False)  # 是否4种加重情形之一

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 12  # 默认

    level_code = "aggravated" if is_aggravated else "basic"

    for range_config in sentencing_ranges:
        if range_config["level_code"] == level_code:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    fine_range = fine_rules.get("combined_fine", {}).get("description", "一般不并处罚金")

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_snatch(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算抢夺罪量刑"""
    case_data = request.case_data
    amount = case_data.get("crime_amount", 0)

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_sentence_min, base_sentence_max = 0, 0
    base_sentence_desc = ""

    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            if amount >= min_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break
        else:
            if min_amount <= amount < max_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break

    base_sentence = (base_sentence_min + base_sentence_max) // 2
    calculation_steps.append(f"【第一步】确定基准刑")
    calculation_steps.append(f"涉案金额 {amount} 元，{base_sentence_desc}")
    calculation_steps.append(f"基准刑：约{base_sentence}个月")

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_sentence * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_sentence}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_illegal_deposit(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算非法吸收公众存款罪量刑"""
    case_data = request.case_data
    amount = case_data.get("crime_amount", 0)

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_sentence_min, base_sentence_max = 0, 0
    base_sentence_desc = ""

    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            if amount >= min_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break
        else:
            if min_amount <= amount < max_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break

    base_sentence = (base_sentence_min + base_sentence_max) // 2
    calculation_steps.append(f"【第一步】确定基准刑")
    calculation_steps.append(f"涉案金额 {amount} 元，{base_sentence_desc}")
    calculation_steps.append(f"基准刑：约{base_sentence}个月")

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_sentence * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_sentence}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_fundraising_fraud(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算集资诈骗罪量刑"""
    case_data = request.case_data
    amount = case_data.get("crime_amount", 0)

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 36  # 默认

    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            if amount >= min_amount:
                base_months = range_config["sentence_min"]
                calculation_steps.append(f"【第一步】确定基准刑")
                calculation_steps.append(f"集资诈骗数额 {amount} 元，{range_config['description']}")
                break
        else:
            if min_amount <= amount < max_amount:
                base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
                calculation_steps.append(f"【第一步】确定基准刑")
                calculation_steps.append(f"集资诈骗数额 {amount} 元，{range_config['description']}")
                break

    calculation_steps.append(f"基准刑：约{base_months}个月")

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑（集资诈骗从严）
    probation_possibility = "⚠️ 集资诈骗从严把握缓刑适用"
    if amount >= 5000000:
        probation_possibility = "❌ 不适用缓刑（数额特别巨大）"
    elif total_reduction >= 0 and final_sentence_months <= 36:
        probation_possibility = "✅ 可以适用缓刑"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_embezzlement(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算职务侵占罪量刑"""
    case_data = request.case_data
    amount = case_data.get("crime_amount", 0)

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 24  # 默认

    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            if amount >= min_amount:
                base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
                calculation_steps.append(f"【第一步】确定基准刑")
                calculation_steps.append(f"职务侵占数额 {amount} 元，{range_config['description']}")
                break
        else:
            if min_amount <= amount < max_amount:
                base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
                calculation_steps.append(f"【第一步】确定基准刑")
                calculation_steps.append(f"职务侵占数额 {amount} 元，{range_config['description']}")
                break

    calculation_steps.append(f"基准刑：约{base_months}个月")

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金（职务侵占是没收财产）
    fine_rules = crime_config.get("fine_rules", {})
    fine_range = fine_rules.get("combined_fine", {}).get("description", "应当并处没收财产")

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_conceal_gains(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算掩饰、隐瞒犯罪所得罪量刑"""
    case_data = request.case_data
    is_serious = case_data.get("is_serious", False)  # 是否情节严重

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 12  # 默认

    level_code = "serious" if is_serious else "basic"

    for range_config in sentencing_ranges:
        if range_config["level_code"] == level_code:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_illegal_drug_possession(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算非法持有毒品罪量刑"""
    case_data = request.case_data
    drug_amount = case_data.get("drug_amount", 0)  # 毒品数量（克）

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 12  # 默认

    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            if drug_amount >= min_amount:
                base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
                calculation_steps.append(f"【第一步】确定基准刑")
                calculation_steps.append(f"毒品数量 {drug_amount} 克，{range_config['description']}")
                break
        else:
            if min_amount <= drug_amount < max_amount:
                base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
                calculation_steps.append(f"【第一步】确定基准刑")
                calculation_steps.append(f"毒品数量 {drug_amount} 克，{range_config['description']}")
                break

    calculation_steps.append(f"基准刑：约{base_months}个月")

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑（毒品犯罪从严）
    probation_possibility = "⚠️ 毒品犯罪从严把握缓刑适用"
    if drug_amount >= 50:
        probation_possibility = "❌ 不适用缓刑（毒品数量大）"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_obstructing_public_service(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算妨害公务罪量刑"""
    case_data = request.case_data
    is_police = case_data.get("assault_police", False)  # 是否暴力袭击警察

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 12  # 默认

    level_code = "violent_assault" if is_police else "basic"

    for range_config in sentencing_ranges:
        if range_config["level_code"] == level_code:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_rape(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算强奸罪量刑"""
    case_data = request.case_data
    is_underage = case_data.get("victim_underage", False)  # 是否幼女
    is_aggravated = case_data.get("is_aggravated", False)  # 是否情节恶劣

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 48  # 默认

    if is_aggravated:
        level_code = "aggravated"
    elif is_underage:
        level_code = "underage"
    else:
        level_code = "basic"

    for range_config in sentencing_ranges:
        if range_config["level_code"] == level_code:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_rules = crime_config.get("fine_rules", {})
    fine_range = fine_rules.get("single_fine", {}).get("description", "一般不并处罚金")

    # 判断缓刑（强奸罪从严）
    probation_possibility = "⚠️ 强奸罪从严把握缓刑适用"
    if is_aggravated or is_underage:
        probation_possibility = "❌ 不适用缓刑"
    elif final_sentence_months <= 36 and total_reduction >= 0:
        probation_possibility = "✅ 可以适用缓刑"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_credit_card_fraud(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算信用卡诈骗罪量刑"""
    case_data = request.case_data
    amount = case_data.get("crime_amount", 0)
    is_overdue = case_data.get("is_malicious_overdue", False)  # 是否恶意透支

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 24  # 默认

    # 根据是否恶意透支选择不同的档次
    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        # 判断档次类型
        is_overdue_level = "overdue" in range_config["level_code"]
        if is_overdue != is_overdue_level:
            continue

        if max_amount is None:
            if amount >= min_amount:
                base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
                calculation_steps.append(f"【第一步】确定基准刑")
                fraud_type = "恶意透支" if is_overdue else "使用伪造/冒用卡"
                calculation_steps.append(f"诈骗类型：{fraud_type}，数额 {amount} 元")
                calculation_steps.append(f"档次：{range_config['description']}")
                break
        else:
            if min_amount <= amount < max_amount:
                base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
                calculation_steps.append(f"【第一步】确定基准刑")
                fraud_type = "恶意透支" if is_overdue else "使用伪造/冒用卡"
                calculation_steps.append(f"诈骗类型：{fraud_type}，数额 {amount} 元")
                calculation_steps.append(f"档次：{range_config['description']}")
                break

    calculation_steps.append(f"基准刑：约{base_months}个月")

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


def calculate_contract_fraud(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算合同诈骗罪量刑"""
    case_data = request.case_data
    amount = case_data.get("crime_amount", 0)

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_sentence_min, base_sentence_max = 0, 0
    base_sentence_desc = ""

    for range_config in sentencing_ranges:
        min_amount = range_config["min_amount"]
        max_amount = range_config.get("max_amount")

        if max_amount is None:
            if amount >= min_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break
        else:
            if min_amount <= amount < max_amount:
                base_sentence_min = range_config["sentence_min"]
                base_sentence_max = range_config["sentence_max"]
                base_sentence_desc = range_config["description"]
                break

    base_sentence = (base_sentence_min + base_sentence_max) // 2
    calculation_steps.append(f"【第一步】确定基准刑")
    calculation_steps.append(f"涉案金额 {amount} 元，{base_sentence_desc}")
    calculation_steps.append(f"基准刑：约{base_sentence}个月")

    # 第二步：使用两步法处理量刑情节
    factor_result = _process_factors_v2(case_data, crime_config, legal_basis)
    type1_multiplier = factor_result['type1_multiplier']
    type2_adjustment = factor_result['type2_adjustment']

    # 添加计算步骤
    if factor_result['calculation_details']:
        calculation_steps.extend(factor_result['calculation_details'])

    # 显示第一类情节调节后的刑期
    after_type1_months = int(base_sentence * type1_multiplier)
    calculation_steps.append(f"【第一类情节调节后】{after_type1_months}个月")

    # 显示第二类情节调节后的刑期
    # type2_adjustment: 从轻情节为负数，从重情节为正数
    final_sentence_months = int(base_sentence * type1_multiplier * (1 + type2_adjustment))
    calculation_steps.append(f"【第二类情节调节后】{final_sentence_months}个月")

    # 确定宣告刑（使用新的智能确定逻辑）
    type1_factors = case_data.get("type1_factors", [])
    type2_factors = case_data.get("type2_factors", [])

    sentence_determination = _determine_final_sentence_v2(
        base_months=base_sentence,
        adjusted_months=final_sentence_months,
        crime_config=crime_config,
        type1_factors=type1_factors,
        type2_factors=type2_factors,
        calculation_steps=calculation_steps
    )

    primary_sentence = sentence_determination['primary']
    alternatives = sentence_determination['alternatives']
    reasoning = sentence_determination['reasoning']
    warnings = sentence_determination['warnings']
    legal_min = sentence_determination['legal_min']
    legal_max = sentence_determination['legal_max']

    # 添加宣告刑确定理由
    calculation_steps.append("")
    calculation_steps.append("【宣告刑确定】")
    for reason in reasoning:
        calculation_steps.append(f"• {reason}")

    # 添加警告信息
    if warnings:
        calculation_steps.append("")
        calculation_steps.append("⚠️ 重要提示：")
        for warning in warnings:
            calculation_steps.append(f"  {warning}")

    # 添加备选方案
    if alternatives:
        calculation_steps.append("")
        calculation_steps.append("【备选宣告刑方案】")
        for alt in alternatives:
            calculation_steps.append(f"• {alt['name']}：{alt['description']}")
            calculation_steps.append(f"  建议刑期：{alt['months']}个月")

    # 格式化主推荐方案的刑期
    if primary_sentence < 6:
        adjusted_sentence = "拘役或管制"
    elif primary_sentence < 12:
        adjusted_sentence = f"{primary_sentence}个月有期徒刑"
    else:
        years = primary_sentence // 12
        months = primary_sentence % 12
        if months == 0:
            adjusted_sentence = f"{years}年有期徒刑"
        else:
            adjusted_sentence = f"{years}年{months}个月有期徒刑"

    calculation_steps.append(f"【最终宣告刑】{adjusted_sentence}")

    # 构建备选方案JSON
    import json
    alternative_sentences_json = json.dumps({
        'primary': {
            'months': primary_sentence,
            'sentence': adjusted_sentence,
            'description': '主推荐方案'
        },
        'alternatives': alternatives,
        'legal_range': f"{legal_min}-{legal_max}个月"
    }, ensure_ascii=False)

    # 计算罚金
    fine_range = _calculate_fine(crime_config, primary_sentence)

    # 判断缓刑
    probation_possibility = "✅ 可以适用缓刑"
    if type2_adjustment > 0:  # 有从重情节
        probation_possibility = "⚠️ 慎重适用缓刑"
    if primary_sentence > 36:
        probation_possibility = "❌ 不适用缓刑（刑期超过3年）"

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_sentence}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process,
        alternative_sentences=alternative_sentences_json,
        sentencing_warnings=warnings if warnings else None,
        legal_min_max=f"{legal_min}-{legal_max}个月"
    )


def calculate_soliciting_prostitution(request: SentencingRequest, crime_config: Dict) -> SentencingResult:
    """计算引诱、容留、介绍卖淫罪量刑"""
    case_data = request.case_data
    is_serious = case_data.get("is_serious", False)  # 是否情节严重

    legal_basis = crime_config["legal_basis"].copy()
    calculation_steps = []

    # 第一步：确定基准刑
    sentencing_ranges = crime_config["sentencing_ranges"]
    base_months = 12  # 默认

    level_code = "serious" if is_serious else "basic"

    for range_config in sentencing_ranges:
        if range_config["level_code"] == level_code:
            base_months = (range_config["sentence_min"] + range_config["sentence_max"]) // 2
            calculation_steps.append(f"【第一步】确定基准刑")
            calculation_steps.append(f"情形：{range_config['description']}")
            calculation_steps.append(f"基准刑：约{base_months}个月")
            break

    # 第二步：调节基准刑
    mitigation_rate, aggravating_rate, reduction_details = _process_factors(
        case_data, crime_config, legal_basis
    )

    total_reduction = mitigation_rate - aggravating_rate
    total_reduction = max(min(total_reduction, 0.80), -0.80)

    calculation_steps.append(f"【第二步】调节基准刑")
    if reduction_details:
        for detail in reduction_details:
            calculation_steps.append(f"• {detail}")
        calculation_steps.append(f"• 总调节比例：{-total_reduction*100:.1f}%")
    else:
        calculation_steps.append("• 无从轻、减轻情节")

    # 第三步：确定宣告刑
    final_sentence_months = int(base_months * (1 - total_reduction))
    adjusted_sentence = _format_sentence(final_sentence_months)

    calculation_steps.append(f"【第三步】确定宣告刑")
    calculation_steps.append(f"调整后刑期：{adjusted_sentence}")

    # 计算罚金
    fine_range = _calculate_fine(crime_config, final_sentence_months)

    # 判断缓刑
    probation_possibility = _judge_probation(crime_config, total_reduction, final_sentence_months, case_data)

    calculation_process = "\n".join(calculation_steps)

    return SentencingResult(
        crime_name=crime_config["meta"]["crime_name"],
        base_sentence=f"约{base_months}个月",
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        probation_possibility=probation_possibility,
        legal_basis=legal_basis,
        calculation_process=calculation_process
    )


# ==================== 辅助函数 ====================

def _process_factors_v2(case_data: Dict, crime_config: Dict, legal_basis: list) -> dict:
    """
    两步法处理量刑情节（江西省实施细则2022）

    第一步：处理第一类情节（连乘法）
    - 主体因素：未成年人、老年人、精神病人、聋哑盲人
    - 犯罪形态：防卫过当、避险过当、预备、未遂、中止
    - 共同犯罪：从犯、胁从犯、教唆犯

    第二步：处理第二类情节（相加减法）
    - 认罪态度：自首、坦白、立功、当庭自愿认罪、认罪认罚
    - 悔罪表现：退赃退赔、赔偿谅解、刑事和解
    - 其他：救助被害人、羁押表现好、累犯、前科等

    返回：{
        'type1_multiplier': float,  # 第一类连乘后的系数
        'type2_adjustment': float,  # 第二类相加减后的调整比例
        'calculation_details': list, # 详细的计算步骤
        'type1_factors': list,      # 第一类情节详情
        'type2_factors': list       # 第二类情节详情
    }
    """

    # 第一类情节ID（连乘法）
    TYPE1_FACTOR_IDS = {
        # 主体因素
        'minor_12_16', 'minor_16_18', 'elderly_75plus', 'elderly_65_75',
        'mental_disorder', 'deaf_blind',
        # 犯罪形态
        'self_defense_excess', 'emergency_excess', 'preparatory', 'attempted',
        'discontinued_damage', 'discontinued_no_damage',
        # 共同犯罪
        'accessory', 'coerced', 'instigator_minor'
    }

    # 通用情节配置（第一类）
    TYPE1_COMMON_FACTORS = {
        'minor_12_16': {'name': '未成年人犯罪(12-16周岁)', 'default': 45},
        'minor_16_18': {'name': '未成年人犯罪(16-18周岁)', 'default': 30},
        'elderly_75plus': {'name': '75周岁以上老年人', 'default': 20},
        'elderly_65_75': {'name': '65-75周岁老年人', 'default': 5},
        'mental_disorder': {'name': '尚未完全丧失辨认控制能力的精神病人', 'default': 20},
        'deaf_blind': {'name': '又聋又哑的人或盲人', 'default': 25},
        'self_defense_excess': {'name': '防卫过当', 'default': 70},
        'emergency_excess': {'name': '避险过当', 'default': 60},
        'preparatory': {'name': '预备犯', 'default': 25},
        'attempted': {'name': '未遂犯', 'default': 25},
        'discontinued_damage': {'name': '中止犯(造成损害)', 'default': 35},
        'discontinued_no_damage': {'name': '中止犯(未造成损害)', 'default': 100},
        'accessory': {'name': '从犯', 'default': 35},
        'coerced': {'name': '胁从犯', 'default': 50},
        'instigator_minor': {'name': '教唆未成年人犯罪', 'default': 20, 'type': 'aggravating'}
    }

    # 通用情节配置（第二类）
    TYPE2_COMMON_FACTORS = {
        'surrender_type1': {'name': '自首(未发觉主动投案)', 'default': 30},
        'surrender_type2': {'name': '自首(已发觉但未被调查前投案)', 'default': 25},
        'surrender_type3': {'name': '自首(已被发觉后主动投案)', 'default': 20},
        'confess_heavier': {'name': '坦白(供述未掌握同种较重罪行)', 'default': 20},
        'confess_avoid': {'name': '坦白(避免特别严重后果)', 'default': 40},
        'voluntary_confession': {'name': '当庭自愿认罪', 'default': 5},
        'plea_guilty': {'name': '认罪认罚', 'default': 20},
        'merit_general': {'name': '立功(一般)', 'default': 15},
        'merit_major': {'name': '立功(重大)', 'default': 35},
        'return_stolen_full': {'name': '退赃退赔(未造成损失)', 'default': 20},
        'return_stolen_partial': {'name': '退赃退赔(造成损失较小)', 'default': 15},
        'compensation_forgiveness': {'name': '积极赔偿+取得谅解', 'default': 30},
        'compensation_only': {'name': '积极赔偿但未取得谅解', 'default': 20},
        'forgiveness_only': {'name': '未赔偿但取得谅解', 'default': 15},
        'criminal_reconciliation': {'name': '刑事和解', 'default': 35},
        'good_detention': {'name': '羁押期间表现好', 'default': 5},
        'rescue_victim': {'name': '犯罪后积极救助被害人', 'default': 15},
        'recidivist': {'name': '累犯', 'default': 25, 'type': 'aggravating'},
        'criminal_record': {'name': '有前科', 'default': 5, 'type': 'aggravating'},
        'weak_victim': {'name': '针对弱势人员犯罪', 'default': 10, 'type': 'aggravating'},
        'disaster_crime': {'name': '重大灾害期间故意犯罪', 'default': 10, 'type': 'aggravating'}
    }

    type1_multiplier = 1.0  # 第一类连乘系数
    type2_adjustment = 0.0   # 第二类相加减比例
    calculation_details = []
    type1_factors_list = []
    type2_factors_list = []

    # 处理第一类情节（连乘法）
    type1_factors = case_data.get("type1_factors", [])
    for factor in type1_factors:
        factor_id = factor.get("id")
        percent = factor.get("percent", 0) / 100.0  # 转换为小数

        # 获取情节名称
        factor_info = TYPE1_COMMON_FACTORS.get(factor_id, {})
        factor_name = factor_info.get("name", factor_id)
        is_aggravating = factor_info.get("type") == "aggravating"

        if is_aggravating:
            # 从重情节：增加刑期，系数增大
            multiplier = 1 + percent
            type1_multiplier *= multiplier
            type1_factors_list.append(f"• {factor_name}：+{percent*100:.0f}% (系数×{multiplier:.3f})")
        else:
            # 从轻情节：减少刑期，系数减小
            multiplier = 1 - percent
            type1_multiplier *= multiplier
            type1_factors_list.append(f"• {factor_name}：-{percent*100:.0f}% (系数×{multiplier:.3f})")

    # 处理第二类情节（相加减法）
    type2_factors = case_data.get("type2_factors", [])
    for factor in type2_factors:
        factor_id = factor.get("id")
        percent = factor.get("percent", 0) / 100.0  # 转换为小数

        # 获取情节名称
        factor_info = TYPE2_COMMON_FACTORS.get(factor_id, {})
        factor_name = factor_info.get("name", factor_id)
        is_aggravating = factor_info.get("type") == "aggravating"

        if is_aggravating:
            # 从重情节：增加比例
            type2_adjustment += percent
            type2_factors_list.append(f"• {factor_name}：+{percent*100:.0f}%")
        else:
            # 从轻情节：减少比例
            type2_adjustment -= percent
            type2_factors_list.append(f"• {factor_name}：-{percent*100:.0f}%")

    # 限制总调节范围
    type2_adjustment = max(min(type2_adjustment, 0.80), -0.80)

    # 构建计算详情
    if type1_factors_list:
        calculation_details.append("【第一类情节调节（连乘法）】")
        calculation_details.extend(type1_factors_list)
        calculation_details.append(f"第一类连乘后系数：{type1_multiplier:.3f}")
        calculation_details.append("")

    if type2_factors_list:
        calculation_details.append("【第二类情节调节（相加减法）】")
        calculation_details.extend(type2_factors_list)
        calculation_details.append(f"第二类总调整比例：{-type2_adjustment*100:.1f}%")
        calculation_details.append("")

    return {
        'type1_multiplier': type1_multiplier,
        'type2_adjustment': type2_adjustment,
        'calculation_details': calculation_details,
        'type1_factors': type1_factors_list,
        'type2_factors': type2_factors_list
    }


def _process_factors(case_data: Dict, crime_config: Dict, legal_basis: list) -> tuple:
    """处理从轻、从重情节，返回（从轻比例，从重比例，详情列表）- 旧版兼容"""
    mitigation_rate = 0.0
    aggravating_rate = 0.0
    reduction_details = []

    # 处理从轻情节
    for factor in case_data.get("mitigating_factors", []):
        factor_id = factor.get("id")
        subtype = factor.get("subtype")
        percent = factor.get("percent", None)  # 获取手动输入的百分比

        # 先从罪名特定情节查找
        crime_found = False
        for mitigating in crime_config.get("mitigating_factors", []):
            if mitigating["id"] == factor_id:
                # 优先使用手动输入的百分比
                if percent is not None:
                    rate = percent / 100.0
                else:
                    rate = mitigating.get("recommended", 0)
                mitigation_rate += rate
                reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                legal_basis.append(mitigating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for mitigating in common_factors.get("mitigating_factors", []):
                    if mitigating["id"] == factor_id:
                        if mitigating.get("has_subtypes"):
                            for subtype_data in mitigating.get("subtypes", []):
                                if subtype_data["id"] == subtype:
                                    if percent is not None:
                                        rate = percent / 100.0
                                    else:
                                        rate = abs(subtype_data.get("recommended", 0))
                                    mitigation_rate += rate
                                    reduction_details.append(f"{mitigating['name']}（{subtype_data['name']}）：-{rate*100:.0f}%")
                                    legal_basis.append(subtype_data.get("legal_basis", ""))
                                    break
                        else:
                            if percent is not None:
                                rate = percent / 100.0
                            else:
                                rate = abs(mitigating.get("recommended", 0))
                            mitigation_rate += rate
                            reduction_details.append(f"{mitigating['name']}：-{rate*100:.0f}%")
                            legal_basis.append(mitigating.get("legal_basis", ""))
                        break

    # 处理从重情节
    for factor in case_data.get("aggravating_factors", []):
        factor_id = factor.get("id")
        percent = factor.get("percent", None)  # 获取手动输入的百分比

        # 先从罪名特定情节查找
        crime_found = False
        for aggravating in crime_config.get("aggravating_factors", []):
            if aggravating["id"] == factor_id:
                # 优先使用手动输入的百分比
                if percent is not None:
                    rate = percent / 100.0
                else:
                    rate = aggravating.get("recommended", 0)
                aggravating_rate += rate
                reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                legal_basis.append(aggravating.get("legal_basis", ""))
                crime_found = True
                break

        # 如果罪名特定没找到，从通用情节查找
        if not crime_found:
            common_factors = registry.get_common_factors()
            if common_factors:
                for aggravating in common_factors.get("aggravating_factors", []):
                    if aggravating["id"] == factor_id:
                        if percent is not None:
                            rate = percent / 100.0
                        else:
                            rate = aggravating.get("recommended", 0)
                        aggravating_rate += rate
                        reduction_details.append(f"{aggravating['name']}：+{rate*100:.0f}%")
                        legal_basis.append(aggravating.get("legal_basis", ""))
                        break

    return mitigation_rate, aggravating_rate, reduction_details


def _determine_final_sentence_v2(
    base_months: int,
    adjusted_months: int,
    crime_config: Dict,
    type1_factors: list,
    type2_factors: list,
    calculation_steps: list
) -> dict:
    """
    确定宣告刑（江西省实施细则2022）

    根据调节结果，提供多种可能的宣告刑方案：
    1. 标准方案：严格按照两步法计算的结果
    2. 法定最低方案：如果调节结果低于法定最低刑
    3. 法定最高方案：如果调节结果高于法定最高刑
    4. 从宽方案：在标准基础上减少20%（自由裁量权）
    5. 严厉方案：在标准基础上增加20%（自由裁量权）

    返回：{
        'primary': 主推荐的宣告刑（月）,
        'alternatives': 备选方案列表,
        'reasoning': 确定理由,
        'warnings': 警告信息
    }
    """
    sentencing_ranges = crime_config.get("sentencing_ranges", [])

    # 找到当前适用的量刑档次
    current_range = None
    for range_config in sentencing_ranges:
        if range_config["sentence_min"] <= base_months <= range_config["sentence_max"]:
            current_range = range_config
            break

    if not current_range:
        # 如果基准刑不在任何档次，使用第一个档次
        current_range = sentencing_ranges[0]

    legal_min = current_range["sentence_min"]
    legal_max = current_range["sentence_max"]

    alternatives = []
    warnings = []
    reasoning = []

    # 方案1：标准方案（两步法计算结果）
    standard_sentence = adjusted_months

    # 方案2：法定最低方案
    if adjusted_months < legal_min:
        # 检查是否有法定减轻情节
        has_mitigating_statutory = any(
            f.get("id") in ['minor_12_16', 'minor_16_18', 'self_defense_excess',
                           'emergency_excess', 'discontinued_damage', 'discontinued_no_damage']
            for f in type1_factors
        )

        if has_mitigating_statutory:
            # 有法定减轻情节，可以在法定最低刑以下
            min_sentence = adjusted_months
            reasoning.append(f"调节结果{adjusted_months}个月低于法定最低刑{legal_min}个月，但具有法定减轻情节，可在法定最低刑以下确定宣告刑")
        else:
            # 只有从轻情节，确定法定最低刑为宣告刑
            min_sentence = legal_min
            warnings.append(f"调节结果{adjusted_months}个月低于法定最低刑{legal_min}个月，无法定减轻情节，以法定最低刑{legal_min}个月为宣告刑")
    else:
        min_sentence = adjusted_months

    # 方案3：法定最高方案
    if adjusted_months > legal_max:
        max_sentence = legal_max
        warnings.append(f"调节结果{adjusted_months}个月超过法定最高刑{legal_max}个月，以法定最高刑{legal_max}个月为宣告刑")
    else:
        max_sentence = adjusted_months

    # 方案4：从宽方案（-20%自由裁量）
    lenient_sentence = int(adjusted_months * 0.8)
    if lenient_sentence < legal_min:
        lenient_sentence = legal_min

    # 方案5：严厉方案（+20%自由裁量）
    strict_sentence = int(adjusted_months * 1.2)
    if strict_sentence > legal_max:
        strict_sentence = legal_max

    # 确定主推荐方案
    # 优先级：法定边界 > 标准方案 > 从宽方案
    if adjusted_months < legal_min or adjusted_months > legal_max:
        primary = min_sentence if adjusted_months < legal_min else max_sentence
    else:
        primary = adjusted_months

    # 构建备选方案
    if lenient_sentence not in [primary, min_sentence, max_sentence]:
        alternatives.append({
            'name': '从宽方案',
            'months': lenient_sentence,
            'description': f"在标准方案基础上减少20%（法官自由裁量权）"
        })

    if strict_sentence not in [primary, min_sentence, max_sentence] and strict_sentence != primary:
        alternatives.append({
            'name': '严厉方案',
            'months': strict_sentence,
            'description': f"在标准方案基础上增加20%（法官自由裁量权）"
        })

    # 添加标准方案说明
    reasoning.append(f"根据两步法计算：基准刑{base_months}个月 → 调节后{adjusted_months}个月")
    reasoning.append(f"法定刑幅度：{legal_min}-{legal_max}个月")

    if primary == adjusted_months:
        reasoning.append(f"调节结果在法定刑幅度内，可直接确定为宣告刑")
    else:
        reasoning.append(f"综合考虑全案情况，确定{primary}个月为宣告刑")

    return {
        'primary': primary,
        'alternatives': alternatives,
        'reasoning': reasoning,
        'warnings': warnings,
        'legal_min': legal_min,
        'legal_max': legal_max
    }


def _format_sentence(months: int) -> str:
    """格式化刑期"""
    if months < 6:
        return "拘役或管制"
    elif months < 12:
        return f"{months}个月有期徒刑"
    else:
        years = months // 12
        months_remain = months % 12
        if months_remain == 0:
            return f"{years}年有期徒刑"
        else:
            return f"{years}年{months_remain}个月有期徒刑"


def _calculate_fine(crime_config: Dict, sentence_months: int) -> str:
    """计算罚金"""
    fine_rules = crime_config.get("fine_rules", {})
    combined_fine = fine_rules.get("combined_fine", {})
    fine_ranges = combined_fine.get("ranges", [])

    for fine_range_config in fine_ranges:
        if fine_range_config["sentence_range_min"] <= sentence_months <= fine_range_config["sentence_range_max"]:
            fine_min = fine_range_config["fine_min"]
            fine_max = fine_range_config["fine_max"]
            return f"并处{fine_min}元至{fine_max}元罚金"

    return fine_rules.get("single_fine", {}).get("description", "依法判处罚金")


def _judge_probation(crime_config: Dict, total_reduction: float, sentence_months: int, case_data: Dict) -> str:
    """判断缓刑适用"""
    probation_rules = crime_config.get("probation_rules", {})
    never_apply = probation_rules.get("never_apply", [])

    # 简单判断
    if sentence_months > 36:
        return "❌ 不适用缓刑（刑期超过3年）"
    elif total_reduction < 0:
        return "⚠️ 慎重适用缓刑"
    else:
        return "✅ 可以适用缓刑"


# ==================== API 端点 ====================

@app.get("/")
async def root():
    """API 根路径"""
    return {
        "message": "刑事辩护工作站 API v2.0",
        "version": "2.0.0",
        "author": "王吉成律师团队",
        "features": {
            "total_crimes": len(registry.get_all_crimes()),
            "supported_crimes": registry.get_all_crimes()
        },
        "endpoints": {
            "/docs": "API 文档（Swagger UI）",
            "/api/crimes": "获取所有支持罪名",
            "/api/sentencing/calculate": "通用量刑计算（v2.0）",
            "/api/sentencing/theft": "盗窃罪量刑计算（兼容旧版）",
            "/api/detention/calculate": "拘留期限计算"
        }
    }


@app.get("/api/crimes")
async def get_all_crimes():
    """获取所有支持的罪名列表"""
    crimes = registry.get_all_crimes()
    categories = registry.get_all_categories()

    return {
        "total": len(crimes),
        "categories": categories,
        "crimes": crimes
    }


@app.get("/api/crimes/{crime_id}")
async def get_crime_info(crime_id: str):
    """获取特定罪名的详细信息"""
    crime = registry.get_crime_by_id(crime_id)
    if not crime:
        raise HTTPException(status_code=404, detail=f"未找到罪名: {crime_id}")

    return {
        "meta": crime["meta"],
        "legal_basis": crime["legal_basis"],
        "sentencing_ranges": crime["sentencing_ranges"]
    }


@app.post("/api/sentencing/calculate", response_model=SentencingResult)
async def calculate_sentencing(request: SentencingRequest):
    """
    通用量刑计算端点（v2.0）

    支持多罪名量刑计算，当前支持：
    - theft: 盗窃罪
    - dangerous_driving: 危险驾驶罪
    """
    try:
        result = calculate_sentencing_v2(request)
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"计算错误：{str(e)}")


@app.post("/api/sentencing/theft", response_model=SentencingResult)
async def calculate_theft_compatibility(request: TheftSentencingRequest):
    """
    盗窃罪量刑计算端点（兼容旧版）

    自动转换旧版请求格式到新版格式
    """
    # 转换为新版格式
    mitigating_factors = []
    aggravating_factors = []

    if request.has_surrender:
        mitigating_factors.append({"id": "surrender", "subtype": "surrender_after_detected"})
    if request.has_merit:
        mitigating_factors.append({"id": "meritorious_service", "subtype": "merit_general"})
    if request.has_returned_goods:
        mitigating_factors.append({"id": "return_stolen", "subtype": "return_full_no_loss"})
    if request.has_confessed:
        mitigating_factors.append({"id": "plea_guilty", "subtype": "plea_guilty_middle"})
    if request.has_forgiveness:
        mitigating_factors.append({"id": "compensation", "subtype": "compensation_with_forgiveness"})
    if request.is_recidivist:
        aggravating_factors.append({"id": "recidivist"})

    new_request = SentencingRequest(
        crime_id="theft",
        case_data={
            "crime_amount": request.crime_amount,
            "mitigating_factors": mitigating_factors,
            "aggravating_factors": aggravating_factors
        },
        province=request.province
    )

    try:
        result = calculate_theft_v2(new_request, registry.get_crime_by_id("theft"))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"计算错误：{str(e)}")


@app.post("/api/detention/calculate")
async def calculate_detention_dates(request: DetentionDateRequest):
    """刑事拘留期限计算"""
    try:
        # 解析日期
        detention_datetime = datetime.strptime(request.detention_date, "%Y-%m-%d")

        # 计算37天批捕临界点
        arrest_deadline = detention_datetime + timedelta(days=37)

        # 计算拘留最长期限
        detention_max = detention_datetime + timedelta(days=37)

        return {
            "detention_date": request.detention_date,
            "arrest_deadline_37_days": arrest_deadline.strftime("%Y-%m-%d"),
            "detention_max_date": detention_max.strftime("%Y-%m-%d"),
            "days_until_deadline": (arrest_deadline - datetime.now()).days,
            "legal_basis": [
                "《刑事诉讼法》第91条：公安机关对被拘留的人，认为需要逮捕的，应当在拘留后的3日以内，提请人民检察院审查批准。在特殊情况下，提请审查批准的时间可以延长1日至4日。",
                "《刑事诉讼法》第91条第2款：对于流窜作案、多次作案、结伙作案的重大嫌疑分子，提请审查批准的时间可以延长至30日。",
                "《刑事诉讼法》第91条第3款：人民检察院应当自接到公安机关提请批准逮捕书后的7日以内，作出批准逮捕或者不批准逮捕的决定。"
            ],
            "note": "普通案件：公安机关提请批捕时间≤30日，检察院批捕时间≤7日，总计≤37日"
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD 格式")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"计算错误：{str(e)}")


if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("🚀 刑事辩护工作站 - 后端服务启动中...")
    print("🆕 v2.0 - 支持多罪名量刑计算")
    print("=" * 60)
    print("📌 API 地址：http://localhost:8001")
    print("📚 API 文档：http://localhost:8001/docs")
    print("⚖️  为王吉成律师团队服务")
    print(f"✅ 已加载 {len(registry.get_all_crimes())} 个罪名")
    print("=" * 60)

    uvicorn.run(app, host="127.0.0.1", port=8001)
