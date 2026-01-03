# -*- coding: utf-8 -*-
"""
刑事辩护工作站 - 后端主程序
作者：王吉成律师团队
技术栈：FastAPI + Python
"""

import sys
import io

# 设置 UTF-8 编码输出（解决 Windows 控制台编码问题）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta
import json

app = FastAPI(
    title="刑事辩护工作站 API",
    description="为刑事辩护律师提供量刑计算、期限计算、文书生成等工具",
    version="1.0.0"
)

# 配置 CORS，允许本地前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== 数据模型 ====================

class TheftSentencingRequest(BaseModel):
    """盗窃罪量刑请求模型"""
    crime_amount: float  # 涉案金额（元）
    has_surrender: bool = False  # 是否自首
    has_merit: bool = False  # 是否立功
    has_returned_goods: bool = False  # 是否退赃退赔
    has_confessed: bool = False  # 是否认罪认罚
    has_forgiveness: bool = False  # 是否取得谅解书
    is_recidivist: bool = False  # 是否累犯
    province: str = "江西省"  # 省份（用于适配地方细则）


class SentencingResult(BaseModel):
    """量刑结果模型"""
    base_sentence: str  # 基准刑期
    adjusted_sentence: str  # 调整后刑期
    fine_range: str  # 罚金范围
    legal_basis: List[str]  # 法律依据
    calculation_process: str  # 计算过程说明


class DetentionDateRequest(BaseModel):
    """拘留期限计算请求模型"""
    detention_date: str  # 采取强制措施日期（格式：YYYY-MM-DD）
    case_type: str = "普通犯罪"  # 案件类型


# ==================== 量刑计算逻辑 ====================

def calculate_theft_sentencing(request: TheftSentencingRequest) -> SentencingResult:
    """
    计算盗窃罪量刑

    法律依据：
    1. 《中华人民共和国刑法》第二百六十四条
    2. 《最高人民法院、最高人民检察院关于办理盗窃刑事案件适用法律若干问题的解释》（2013）
    3. 《最高人民法院关于常见犯罪的量刑指导意见》
    4. 《江西省高级人民法院关于常见犯罪的量刑指导意见实施细则》
    """

    amount = request.crime_amount
    legal_basis = []
    calculation_steps = []

    # 第一步：确定基准刑期（根据数额）
    if amount < 1000:
        base_sentence_min = 0
        base_sentence_max = 0
        legal_basis.append("《刑法》第264条：盗窃未达到数额较大标准，不构成犯罪")
        calculation_steps.append(f"涉案金额 {amount} 元，未达到盗窃罪追诉标准（1000元）")
    elif amount < 30000:
        base_sentence_min = 6  # 六个月
        base_sentence_max = 36  # 三年
        legal_basis.append("《刑法》第264条：盗窃公私财物，数额较大的，处3年以下有期徒刑、拘役或者管制")
        legal_basis.append("《江西省高院细则》：盗窃1000元以上不满3万元，属于'数额较大'")
        calculation_steps.append(f"涉案金额 {amount} 元，构成'数额较大'，基准刑为6个月至3年")
    elif amount < 300000:
        base_sentence_min = 36  # 三年
        base_sentence_max = 120  # 十年
        legal_basis.append("《刑法》第264条：数额巨大或者有其他严重情节的，处3年以上10年以下有期徒刑")
        legal_basis.append("《江西省高院细则》：盗窃3万元以上不满30万元，属于'数额巨大'")
        calculation_steps.append(f"涉案金额 {amount} 元，构成'数额巨大'，基准刑为3年至10年")
    else:
        base_sentence_min = 120  # 十年
        base_sentence_max = 180  # 十五年（最高）
        legal_basis.append("《刑法》第264条：数额特别巨大或者有其他特别严重情节的，处10年以上有期徒刑")
        legal_basis.append("《江西省高院细则》：盗窃30万元以上，属于'数额特别巨大'")
        calculation_steps.append(f"涉案金额 {amount} 元，构成'数额特别巨大'，基准刑为10年至15年")

    # 取中间值作为基准刑
    base_sentence = (base_sentence_min + base_sentence_max) // 2

    # 第二步：计算从轻、减轻情节
    reduction_rate = 0  # 减刑比例
    reduction_details = []

    # 自首（减少20-40%）
    if request.has_surrender:
        surrender_reduction = 0.30  # 取中间值30%
        reduction_rate += surrender_reduction
        reduction_details.append("自首：减少30%（依据：《量刑指导意见》第14条，可减少40%以下）")
        legal_basis.append("《刑法》第67条：对于自首的犯罪分子，可以从轻或者减轻处罚")

    # 立功（减少20-50%）
    if request.has_merit:
        merit_reduction = 0.35  # 取中间值35%
        reduction_rate += merit_reduction
        reduction_details.append("立功：减少35%（依据：《量刑指导意见》第15条，一般立功可减少20-50%）")
        legal_basis.append("《刑法》第68条：有立功表现的，可以从轻或者减轻处罚")

    # 退赃退赔（减少10-30%）
    if request.has_returned_goods:
        return_reduction = 0.20  # 取中间值20%
        reduction_rate += return_reduction
        reduction_details.append("退赃退赔：减少20%（依据：《量刑指导意见》第10条，可减少30%以下）")

    # 认罪认罚（减少10-30%）
    if request.has_confessed:
        confess_reduction = 0.20  # 取中间值20%
        reduction_rate += confess_reduction
        reduction_details.append("认罪认罚：减少20%（依据：《刑事诉讼法》第15条及《量刑指导意见》）")
        legal_basis.append("《刑事诉讼法》第15条：犯罪嫌疑人、被告人自愿如实供述自己的罪行，承认指控的犯罪事实，愿意接受处罚的，可以依法从宽处理")

    # 取得谅解书（减少10-20%）
    if request.has_forgiveness:
        forgiveness_reduction = 0.15  # 取中间值15%
        reduction_rate += forgiveness_reduction
        reduction_details.append("取得谅解书：减少15%（依据：《量刑指导意见》第11条）")

    # 累犯（增加10-40%，以10%为例）
    if request.is_recidivist:
        recidivist_increase = 0.10  # 取最低值10%
        reduction_rate -= recidivist_increase
        reduction_details.append("累犯：增加10%（依据：《刑法》第65条，应当从重处罚）")
        legal_basis.append("《刑法》第65条：被判处有期徒刑以上刑罚的犯罪分子，刑罚执行完毕或者赦免以后，在五年以内再犯应当判处有期徒刑以上刑罚之罪的，是累犯，应当从重处罚")

    # 限制减刑比例最多80%
    reduction_rate = min(reduction_rate, 0.80)

    # 第三步：计算最终刑期
    final_sentence_months = int(base_sentence * (1 - reduction_rate))
    final_sentence_years = final_sentence_months // 12
    final_sentence_remaining_months = final_sentence_months % 12

    # 格式化刑期
    if final_sentence_months < 6:
        adjusted_sentence = f"拘役或管制"
    elif final_sentence_years == 0:
        adjusted_sentence = f"{final_sentence_months}个月有期徒刑"
    else:
        if final_sentence_remaining_months == 0:
            adjusted_sentence = f"{final_sentence_years}年有期徒刑"
        else:
            adjusted_sentence = f"{final_sentence_years}年{final_sentence_remaining_months}个月有期徒刑"

    # 基准刑期格式化
    if base_sentence_max == 0:
        base_sentence_str = "不构成犯罪"
    else:
        base_years = base_sentence // 12
        base_months = base_sentence % 12
        if base_years == 0:
            base_sentence_str = f"约{base_months}个月"
        else:
            if base_months == 0:
                base_sentence_str = f"约{base_years}年"
            else:
                base_sentence_str = f"约{base_years}年{base_months}个月"

    # 计算罚金（根据金额比例）
    if amount < 1000:
        fine_range = "无罚金"
    elif amount < 30000:
        fine_range = f"单处罚金或者并处{amount}元以上{amount * 2}元以下罚金"
    elif amount < 300000:
        fine_range = f"并处{amount * 0.5:.0f}元以上{amount:.0f}元以下罚金"
    else:
        fine_range = f"并处{amount * 0.5:.0f}元以上{amount:.0f}元以下罚金，或者没收财产"

    # 构建计算过程说明
    process = f"""
【量刑计算过程】

第一步：确定基准刑
• 涉案金额：{amount} 元
• 法定刑幅度：{base_sentence_min}个月 - {base_sentence_max}个月
• 基准刑：{base_sentence_str}

第二步：量刑情节调整
"""
    if reduction_details:
        for detail in reduction_details:
            process += f"• {detail}\n"
    else:
        process += "• 无从轻、减轻情节\n"

    process += f"""
• 总减刑比例：{reduction_rate * 100:.1f}%

第三步：确定宣告刑
• 调整后刑期：{adjusted_sentence}
• 罚金：{fine_range}

备注：以上计算结果仅供参考，实际量刑还需综合考虑犯罪动机、手段、危害后果等具体情节。
"""

    return SentencingResult(
        base_sentence=base_sentence_str,
        adjusted_sentence=adjusted_sentence,
        fine_range=fine_range,
        legal_basis=legal_basis,
        calculation_process=process.strip()
    )


# ==================== API 端点 ====================

@app.get("/")
async def root():
    """API 根路径"""
    return {
        "message": "刑事辩护工作站 API",
        "version": "1.0.0",
        "author": "王吉成律师团队",
        "endpoints": {
            "/docs": "API 文档（Swagger UI）",
            "/api/sentencing/theft": "盗窃罪量刑计算",
            "/api/detention/calculate": "拘留期限计算"
        }
    }


@app.post("/api/sentencing/theft", response_model=SentencingResult)
async def calculate_theft_sentencing_endpoint(request: TheftSentencingRequest):
    """
    盗窃罪量刑计算端点

    参数说明：
    - crime_amount: 涉案金额（元）
    - has_surrender: 是否自首
    - has_merit: 是否立功
    - has_returned_goods: 是否退赃退赔
    - has_confessed: 是否认罪认罚
    - has_forgiveness: 是否取得谅解书
    - is_recidivist: 是否累犯
    - province: 省份（默认"江西省"）
    """
    try:
        result = calculate_theft_sentencing(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"计算错误：{str(e)}")


@app.post("/api/detention/calculate")
async def calculate_detention_dates(request: DetentionDateRequest):
    """
    刑事拘留期限计算

    参数说明：
    - detention_date: 采取强制措施日期（格式：YYYY-MM-DD）
    - case_type: 案件类型（普通犯罪/流窜作案/交通肇事等）
    """
    try:
        # 解析日期
        detention_datetime = datetime.strptime(request.detention_date, "%Y-%m-%d")

        # 计算37天批捕临界点
        arrest_deadline = detention_datetime + timedelta(days=37)

        # 计算拘留最长期限（普通案件37天，流窜作案可延长至30天+7天=37天，重大复杂可更长）
        if request.case_type == "普通犯罪":
            detention_max = detention_datetime + timedelta(days=37)
            note = "普通案件：公安机关提请批捕时间≤30日，检察院批捕时间≤7日"
        elif request.case_type == "流窜作案":
            detention_max = detention_datetime + timedelta(days=37)
            note = "流窜作案、多次作案、结伙作案：提请审查批准时间可以延长至30日"
        elif request.case_type == "重大复杂":
            detention_max = detention_datetime + timedelta(days=37)
            note = "重大复杂案件：可能需要更长时间，建议关注变更强制措施"
        else:
            detention_max = detention_datetime + timedelta(days=37)
            note = "请根据具体案情确定期限"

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
            "note": note
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用 YYYY-MM-DD 格式")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"计算错误：{str(e)}")


if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("🚀 刑事辩护工作站 - 后端服务启动中...")
    print("=" * 60)
    print("📌 API 地址：http://localhost:8000")
    print("📚 API 文档：http://localhost:8000/docs")
    print("⚖️  为王吉成律师团队服务")
    print("=" * 60)

    uvicorn.run(app, host="127.0.0.1", port=8000)
